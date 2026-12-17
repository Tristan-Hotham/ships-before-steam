# Ships Before Steam · Data sources and reuse

The original CLIWOC 2.1 IMMA release is CC BY 3.0. This map uses converted voyage tracks. The study licence excludes those conversions. Check the conversion rights before redistributing tracks.

Credit Ricardo García-Herrera (2007), CLIWOC Database 2.1, PANGAEA, and García-Herrera and colleagues (2005). The voyage and passage geometry came via a GeoPackage conversion and Francisco Correoso’s GeoJSON. The original release has an attribution licence. We have not established a separate grant for all conversions. Use PANGAEA for an independent reconstruction.

## Sources

- [García-Herrera, CLIWOC 2.1, PANGAEA](https://doi.pangaea.de/10.1594/PANGAEA.743343)
- [GeoPackage conversion](https://stvno.github.io/page/cliwoc/)
- [Francisco Correoso, cliwoc_vis](https://github.com/kikocorreoso/cliwoc_vis)

The author’s code is MIT licensed. Third-party software and data keep their original terms. See LICENSE and the study documentation for other credits.

## Independent coordinate check · 2026

The [CLIWOC 2.1 archive at DANS](https://doi.org/10.17026/dans-2bx-dutg) lists CC0 1.0. The file checked was CLIWOC21.zip, SHA-1 dea695b8432f4d7c485dba0e0c7d556adf9bdb3d. The original analysis used converted files. The DANS licence applies to the DANS release. It does not establish the terms for the converters’ code, formatting, selection or metadata.

[Verification script](https://github.com/Tristan-Hotham/ships-before-steam/blob/main/code/check_dans.py). Run **python code/check_dans.py CLIWOC21.zip** in Ships Before Steam. Optionally supply the path to The Inked World’s data/sea/lanes.json as the next argument.

- Ships Before Steam. All 259,522 route positions across 6,524 passages matched the source logbook and a date within the passage. Coordinates were compared in hundredths of a degree after wrapping longitudes. For 3,799 positions there was more than one candidate observation.
- The Inked World. All 2,923 points on 90 lanes occur in the source. This is a location check only. It does not verify the identity of a ship or voyage.
- Winds. Matching candidates in date order reproduced the observation count, direction and steadiness together for 522/537 annual cells, 324/328 December to February cells and 349/356 June to August cells. The other 26 comparisons remain unresolved. This is a sensitivity check, not a reconstruction of all fields.

For a new analysis, start from the DANS data and document any new sorting, selection and conversions. Preserve the source credits for the historical analysis.
