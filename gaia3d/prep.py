"""Turn the CosmoHub Gaia DR4 sample (request 28532, catalogue 493, gaia_dr4_source TABLESAMPLE 1/256)
into a compact binary star file for the 3D viewer.

Distance: 1/parallax where parallax_over_error > 5 (query also required ruwe < 1.4 for these), else
distance_gspphot if below 10 kpc and not towards the LMC (9 deg) or SMC (4 deg). Galactocentric Cartesian frame, Sun at X = -8.122 kpc, Z = +20.8 pc (GRAVITY 2018,
Bennett & Bovy 2019); X points from the Sun towards the Galactic centre, Y towards l = 90 deg.

Output stars.bin, little endian, per star 8 bytes:
  int16 X, Y, Z in parsecs (Galactocentric, |coord| < 32.7 kpc)
  uint8 colour: effective temperature code, 0 = 2500 K ... 255 = 12000 K (log-spaced)
  uint8 flag:   bit 0 = distance from parallax (else GSP-Phot)
and stars.b64.txt (the same bytes, base64) and meta.json with counts and ranges.

Usage: python prep.py <parquet file or directory> <out dir> [n_keep]
"""
import base64
import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.dataset as ds

R0, Z0 = 8122.0, 20.8  # pc
GSP_MAX = 10000.0  # pc, cap on GSP-Phot distances
COLS = ["l", "b", "parallax", "parallax_over_error", "distance_gspphot", "bp_rp", "phot_g_mean_mag", "teff"]


def teff_from_bprp(c):
    # Mucciarelli & Bellazzini (2020)-style dwarf relation, simplified; only a fallback for colour.
    c = np.clip(c, -0.2, 3.5)
    theta = 0.4929 + 0.5092 * c - 0.0353 * c ** 2
    return 5040.0 / theta


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    n_keep = int(sys.argv[3]) if len(sys.argv) > 3 else 600_000
    out.mkdir(parents=True, exist_ok=True)

    t = ds.dataset(str(src), format="parquet").to_table(columns=COLS)
    d = {k: t[k].to_numpy(zero_copy_only=False).astype(float) for k in COLS}
    n_all = len(d["l"])

    use_plx = np.nan_to_num(d["parallax_over_error"], nan=0) > 5
    with np.errstate(divide="ignore"):
        dist = np.where(use_plx, 1000.0 / d["parallax"], d["distance_gspphot"])
    ok = np.isfinite(dist) & (dist > 0) & (dist < 30000)
    ok &= use_plx | (dist < GSP_MAX)  # GSP-Phot tail runs to its 100 kpc prior edge: not trusted
    # Magellanic Cloud stars (~50-60 kpc) get GSP-Phot distances of 2-8 kpc and draw a false streak: drop them
    def near(l0, b0, r):
        dl = ((d["l"] - l0 + 180) % 360 - 180) * np.cos(np.radians(d["b"]))
        return np.hypot(dl, d["b"] - b0) < r
    mc = near(280.5, -32.9, 9.0) | near(302.8, -44.3, 4.0)
    ok &= use_plx | ~mc
    l, b = np.radians(d["l"]), np.radians(d["b"])
    x = dist * np.cos(b) * np.cos(l) - R0
    y = dist * np.cos(b) * np.sin(l)
    z = dist * np.sin(b) + Z0
    ok &= (np.abs(x) < 32000) & (np.abs(y) < 32000) & (np.abs(z) < 32000)

    teff = d["teff"].copy()
    bad = ~np.isfinite(teff)
    teff[bad] = teff_from_bprp(d["bp_rp"][bad])
    ok &= np.isfinite(teff)

    idx = np.flatnonzero(ok)
    dsel = dist[idx]
    # Keep distant stars: weight each star by 1/(number density of its log-distance bin), flattened
    # so the nearest 2 kpc stay dense but the far disc is not starved.
    edges = np.linspace(np.log10(10), np.log10(30000), 60)
    bins = np.clip(np.digitize(np.log10(dsel), edges), 0, len(edges))
    counts = np.bincount(bins, minlength=len(edges) + 1).astype(float)
    w = counts[bins] ** -0.5
    rng = np.random.default_rng(42)
    if len(idx) > n_keep:
        keep = rng.choice(len(idx), size=n_keep, replace=False, p=w / w.sum())
        idx = idx[np.sort(keep)]

    tcode = np.clip((np.log(teff[idx]) - np.log(2500)) / (np.log(12000) - np.log(2500)) * 255, 0, 255)
    rec = np.zeros(len(idx), dtype=[("x", "<i2"), ("y", "<i2"), ("z", "<i2"), ("c", "u1"), ("f", "u1")])
    rec["x"], rec["y"], rec["z"] = np.round(x[idx]), np.round(y[idx]), np.round(z[idx])
    rec["c"] = np.round(tcode)
    rec["f"] = use_plx[idx].astype(np.uint8)
    rec = rec[rng.permutation(len(rec))]  # shuffled so any prefix is a fair subsample
    (out / "stars.bin").write_bytes(rec.tobytes())
    (out / "stars.b64.txt").write_bytes(base64.b64encode(rec.tobytes()))  # artifact host serves text, not .bin

    dk = dist[idx] / 1000
    meta = {
        "source": "Gaia DR4 Main Source Catalogue (gaiadr4.gaia_source) via CosmoHub catalogue 493, request 28532",
        "n_rows_query": int(n_all),
        "n_valid": int(ok.sum()),
        "n_plot": int(len(rec)),
        "n_parallax": int(rec["f"].sum()),
        "dist_kpc_p50": round(float(np.median(dk)), 2),
        "dist_kpc_p99": round(float(np.percentile(dk, 99)), 2),
        "frac_valid_parallax": round(float(use_plx[ok].mean()), 3),
        "R0_pc": R0, "Z0_pc": Z0, "gspphot_max_pc": GSP_MAX,
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
