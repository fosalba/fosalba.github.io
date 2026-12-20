"""Data for the interactive 3D viewer (view3d/index.html): a SIDE cMpc/h sub-cube at the centre of the deep-halo
cubes (deep_z{z}.parquet, all centrals >= 2e10 Msun/h) with the production P = 2.5 filaments that cross it,
clipped at the faces. Writes view3d/z{z}.json: haloes as [x, y, z, 100 log10 M] in 0.01 cMpc/h units from the
sub-cube corner (now: halo_pos = base64 uint16 x,y,z in side/65535 steps, halo_m = base64 uint8 (log10 M - 10)/0.02), filaments as [100 log10 Lambda_h, L, x0, y0, z0, x1, ...] (one record per clipped run).

Usage: python make_view3d.py [--side 100] [--z 0.2 0.5 1.1 1.4 2.0 2.5]   |   python make_view3d.py --page-only
"""
import argparse, base64, glob, json, os, numpy as np, pandas as pd
import flagship_filaments as ff

HERE = os.path.dirname(os.path.abspath(__file__))
CUBES = {0.2: 329.2, 0.5: 758.3, 1.1: 1414.0, 1.4: 1664.4, 2.0: 2060.3, 2.5: 2314.8}


def runs_inside(p, lo, hi):
    ins = ((p >= lo) & (p <= hi)).all(1)
    out, cur = [], []
    for k in range(len(p)):
        if ins[k]:
            cur.append(p[k])
        elif cur:
            out.append(np.array(cur)); cur = []
    if cur:
        out.append(np.array(cur))
    return [r for r in out if len(r) >= 2]


def standalone(od, zs):
    """view3d/flagship_web3d.html: index.html with the data embedded, opens from disk without a server."""
    page = open(os.path.join(od, "index.html")).read()
    emb = "".join(f'<script type="application/json" id="data-{k}">' + open(os.path.join(od, f"z{z:.1f}.json")).read()
                  + "</script>\n" for k, z in enumerate(zs, start=1))
    i = page.rindex("<script>")
    fn = os.path.join(od, "flagship_web3d.html")
    open(fn, "w").write(page[:i] + emb + page[i:])
    print(f"{fn}: {os.path.getsize(fn) / 1e6:.1f} MB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--side", type=float, default=100.0)
    ap.add_argument("--z", type=float, nargs="+", default=sorted(CUBES))
    ap.add_argument("--P", type=float, default=2.5)
    ap.add_argument("--page-only", action="store_true", help="only rebuild flagship_web3d.html")
    a = ap.parse_args()
    if a.page_only:
        return standalone(os.path.join(HERE, "view3d"), sorted(CUBES))
    od = os.path.join(HERE, "view3d"); os.makedirs(od, exist_ok=True)
    for zc in a.z:
        c = CUBES[zc]; lo, hi = c - a.side / 2, c + a.side / 2
        d = pd.read_parquet(os.path.join(HERE, f"deep_z{zc:.1f}.parquet"), columns=["x", "y", "z", "mvir"])
        d = d[((d[["x", "y", "z"]] >= lo) & (d[["x", "y", "z"]] < hi)).all(axis=1)].sort_values("mvir")
        # haloes, binary: uint16 positions (side/65535 steps), uint8 log10 M in 0.02 dex steps from 10
        hpos = np.round((d[["x", "y", "z"]].values - lo) / a.side * 65535).clip(0, 65535).astype("<u2")
        hm = np.round((np.log10(d.mvir.values) - 10) / 0.02).clip(0, 255).astype("u1")
        fils = []
        for fn in sorted(glob.glob(os.path.join(ff.RUNS, "chunk*", "b*_*", f"filaments_s{a.P:g}.parquet"))):
            f = pd.read_parquet(fn, columns=["x_sad", "y_sad", "z_sad", "L", "Lambda_h"])
            near = ((f[["x_sad", "y_sad", "z_sad"]] > lo - 150) & (f[["x_sad", "y_sad", "z_sad"]] < hi + 150)).all(axis=1).values
            if not near.any():
                continue
            pts = pd.read_parquet(fn.replace("filaments_", "filament_points_"))
            st = np.searchsorted(pts.fil.values, np.arange(len(f) + 1))
            P3 = pts[["x", "y", "z"]].values
            for j in np.flatnonzero(near):
                for r in runs_inside(P3[st[j]:st[j + 1]], lo, hi):
                    lam = f.Lambda_h.iat[j]
                    fils.append([int(round(100 * np.log10(lam))) if lam > 0 else 0, round(float(f.L.iat[j]), 1)]
                                + np.round((r - lo) * 100).astype(int).ravel().tolist())
        out = dict(z=zc, side=a.side, centre=c, P=a.P, n_halo=len(hm), n_fil=len(fils),
                   redshift_range=[float(v) for v in ff.z_of_r(np.sqrt(3) * np.array([lo, hi]))],
                   z_centre=float(ff.z_of_r(np.sqrt(3) * c)))     # scale factor of the cube for physical units
        fn = os.path.join(od, f"z{zc:.1f}.json")
        with open(fn, "w") as fh:
            fh.write('{"meta":' + json.dumps(out) + ',\n')
            fh.write('"halo_pos":"' + base64.b64encode(hpos.tobytes()).decode() + '",\n')
            fh.write('"halo_m":"' + base64.b64encode(hm.tobytes()).decode() + '",\n"fils":[\n')
            fh.write(",\n".join(json.dumps(x, separators=(",", ":")) for x in fils))
            fh.write("\n]}\n")
        print(f"z={zc}: {len(hm):,} haloes, {len(fils):,} filament runs, {os.path.getsize(fn) / 1e6:.1f} MB", flush=True)

    if sorted(a.z) == sorted(CUBES):
        standalone(od, sorted(CUBES))


if __name__ == "__main__":
    main()
