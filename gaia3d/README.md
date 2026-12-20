# Milky Way in 3D from Gaia DR4

Interactive 3D map of a random sample of Gaia DR4 stars (`index.html`, three.js 0.147 from jsDelivr).

## Data

CosmoHub catalogue 493, Gaia DR4 Main Source Catalogue (`gaiadr4.gaia_source`), request 28532:

```sql
SELECT l, b, parallax, parallax_over_error, distance_gspphot, bp_rp, phot_g_mean_mag, teff
FROM gaia_dr4_source
TABLESAMPLE (BUCKET 1 OUT OF 256)
WHERE (parallax_over_error > 5 AND ruwe < 1.4)
   OR distance_gspphot IS NOT NULL
```

3,905,172 rows (164 MB Parquet, not kept here). `prep.py` turns it into `stars.b64.txt`
(600,000 stars, 8 bytes each, base64) and `meta.json`:

- distance = 1/parallax where parallax_over_error > 5, else GSP-Phot distance;
- GSP-Phot distances kept only below 10 kpc, and dropped within 9 deg of the LMC and 4 deg of the SMC
  (Cloud stars get spurious 2-8 kpc distances);
- Galactocentric frame, Sun at X = -8.122 kpc, Z = +20.8 pc;
- subsampled with weight n(log d)^-1/2 so distant stars are not swamped.

```bash
python prep.py 28532.parquet . 600000
```

## Credit

This work has made use of data from the European Space Agency (ESA) mission Gaia
(https://www.cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis Consortium (DPAC,
https://www.cosmos.esa.int/web/gaia/dpac/consortium). Funding for the DPAC has been provided by national
institutions, in particular the institutions participating in the Gaia Multilateral Agreement.
Data distributed under CC BY-NC 3.0 IGO; credit ESA/Gaia/DPAC.

This work has made use of CosmoHub (Tallada et al. 2020; Carretero et al. 2018), developed by PIC (maintained by
IFAE and CIEMAT) in collaboration with ICE-CSIC. It received funding from the Spanish government (grant
EQC2021-007479-P funded by MCIN/AEI/10.13039/501100011033), the EU NextGeneration/PRTR (PRTR-C17.I1), and the
Generalitat de Catalunya.
