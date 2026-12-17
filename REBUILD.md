# Ships Before Steam · Independent reconstruction

The 2026 map uses historical observations reconstructed directly from [CLIWOC 2.1 at DANS](https://doi.org/10.17026/dans-2bx-dutg), listed as CC0 1.0. Credit García-Herrera and colleagues, Universidad Complutense de Madrid and KNMI. Retain the credits for the original paper and earlier files, which used a GeoPackage conversion and Francisco Correoso’s GeoJSON. This reconstruction does not license those files or change the historical Zenodo releases.

## Reproduce the map in a working copy

1. Download CLIWOC21.zip from DANS. Its SHA-1 is dea695b8432f4d7c485dba0e0c7d556adf9bdb3d. The field definitions are in CLIWOC 2_1.htm in that deposit. Use Python 3 with NumPy.
2. Set SBS_CLIWOC to the directory containing that ZIP. Set SBS_WORK to a separate writable directory outside the public tree. Keep data/wind_grid.csv for the published modern comparison.
3. From the repository root run **python code/01_voyages.py** followed by **python code/rebuild_map.py**. This writes the map data, passages and logbook table. It needs no intermediate GeoPackage or track GeoJSON.
4. For The Inked World, use Shapely and run **python code/rebuild_sea.py** in that project with the absolute paths to the rebuilt Ships Before Steam data directory and a new output directory. The 90 selected passage numbers preserve the original editorial selection. The script simplifies their positions and rounds the historical winds. The separate land mask and selection method are documented in 02m_sea.py.

## Results and limits

The reconstruction groups records by the numeric CLIWOC ship and voyage ID. The same logbook can have several IDs. It sorts by time, keeps the first observation per day, filters isolated position errors and splits long gaps and jumps. The 1,973 series produced 259,522 retained observations and 6,524 passages. Of those observations, 963 fall outside 1750–1854.

The reconstructed passages.csv, passages.geojson, voyages.json and wind_arrows.json matched the previous release byte for byte. The logbooks.csv comparison differed by one leading space before Rochefort. Empty values are retained where metadata conflict. For compatibility the display withholds the ship, operator code, type and endpoints for ID 35 and preserves Batavia as the departure of study record 1821 where two origins occur. These are study decisions. The historical coordinates and winds are independent of these label choices.

All 537 annual, 328 December–February and 356 June–August cells matched on location, count, direction, steadiness, force and calm or variable share. The earlier position-only test in check_dans.py could not resolve 26 comparisons. Grouping by numeric ID and full observation time resolved all 26. The final angle column is copied from the study’s NCEP comparison by season and location. The modern weather model, ship traffic and the rest of the article were outside this reconstruction.

The Inked World retained all 90 lanes, 2,923 simplified positions and all seasonal wind values. The source labels changed. No original route or wind result was removed.
