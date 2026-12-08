# Nationwide road network build

## Executable baseline

Run locally:

```bash
python -m pip install -r requirements-road.txt
python scripts/build_nationwide_roads.py --output-dir data/roads/osm
```

The script downloads Geofabrik's India OpenStreetMap PBF, extracts drivable road geometries, and writes compressed GeoJSONL plus a source/coverage report. It does not commit multi-gigabyte GIS extracts into Git. The GitHub Actions workflow runs monthly and on demand, validates the output, and publishes it as a 30-day workflow artifact.

## Classification safety

OSM `ref` values beginning NH/NE/SH are candidates only, not official confirmation. OSM road-function tags are not legal classifications: MDR/ODR/VR/SH cannot reliably be inferred from road hierarchy alone. Uncertain features remain `OTHER` with explicit verification status. Official authority data must supersede inferred class after reconciliation.

## Sources and scope

- OSM/Geofabrik India extract: https://download.geofabrik.de/asia/india-latest.osm.pbf (ODbL 1.0; attribution required).
- MoRTH / PM GatiShakti NH and SH layers: authority source; access may require portal/API authorization.
- NIC Bharatmaps roads: national road geometry reference; verify access and reuse terms before production use.
- PMGSY GeoSadak: rural-road inventory under Government Open Data Licence; retain attribution and licence metadata.
- Urban, border, port, coastal and industrial roads require relevant local/sector authority sources.

This baseline is useful for map coverage and route graph construction, but it is not an authoritative, legally complete road register. LGD codes, official class verification, district/state completeness, and station-to-road network-access validation are separate acceptance gates.

## Functional categories

The primary class and functional tags are deliberately separate. A National Highway may also be a bypass, coastal road, industrial connector, or expressway. Count physical geometries once; count tags only as facets.
