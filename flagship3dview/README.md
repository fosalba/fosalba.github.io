# Flagship 3D viewer: haloes and filaments

Interactive 3D view (`index.html`) of a 100 cMpc/h cube of the Euclid Flagship 2 halo lightcone at six redshifts
(z = 0.2, 0.5, 1.1, 1.4, 2.0, 2.5): every central halo above 2×10¹⁰ M⊙/h, and the DisPerSE filaments (persistence 2.5)
that cross the cube, clipped at its faces.

## Data

`z{z}.json`, one per redshift, written by `make_view3d.py`:

- `meta`: redshift, cube side and centre (cMpc/h), number of haloes and filaments, redshift range covered;
- `halo_pos`: base64 uint16 x, y, z, in steps of side/65535 from the cube corner;
- `halo_m`: base64 uint8, (log10 M − 10) / 0.02;
- `fils`: one record per clipped filament run, [100 log10 Λ_h, length, x0, y0, z0, x1, …] in 0.01 cMpc/h.

`make_view3d.py` needs the halo cubes and the filament catalogues of the cosmicweb project, which are not kept here.
