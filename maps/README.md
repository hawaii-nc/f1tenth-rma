# Maps

`aut`, `esp`, `gbr`, `mco` (+ `*_centerline.csv`: x, y, w_right, w_left, no header) come from
[BDEvan5/f1tenth_benchmarks](https://github.com/BDEvan5/f1tenth_benchmarks) (Apache-2.0).

The policies train on the `<name>_tight` tracks: each circuit scaled down to between 35% and 70%, the smallest scale at which the Pure Pursuit expert completes a lap (`TIGHT_SCALE` in `tools/prepare_tracks.py`). Zandvoort is built but left out of the training configs because of a map defect. Build them with:

    python tools/prepare_tracks.py

That rescales these four maps and downloads ten more circuits from
[f1tenth/f1tenth_racetracks](https://github.com/f1tenth/f1tenth_racetracks) (GPL-3.0, Betz et al. 2022).
Generated files are git-ignored rather than redistributed.
