# Nationwide road-network coverage

This implementation establishes the normalized road taxonomy and ingestion contract for FuelRoute India. It does **not** claim that nationwide road geometries have already been imported or verified.

## Scope

Primary road classes: NH, NE, SH, MDR, ODR, VR, UR, OTHER.

Functional tags: EXPRESSWAY, BYPASS, RING_ROAD, FEEDER, LINK, BORDER, HILL_GHAT, COASTAL, INDUSTRIAL, PORT.

A road must have one primary class. Functional tags are multi-valued. This prevents double-counting (for example, an NH segment that also serves as a bypass).

## Source strategy

1. **MoRTH / PM GatiShakti**: preferred source for NH network and its attributes. The MoRTH July 2025 SOP describes the National Highways Network layer and State Highways layer, including road number/type and jurisdiction attributes. Access and reuse terms must be checked before automated extraction.
2. **NIC Bharatmaps**: national GIS base platform with transport/road layers and administrative boundaries. Confirm service access, resolution, and reuse terms before production ingestion.
3. **NRIDA / PMGSY**: rural road master-planning references explicitly cover NH, SH, MDR, ODR, VR and cart-tracks. Use the appropriate state/rural road authority datasets for authoritative updates.
4. **Survey of India**: road map and vector products can provide supplementary geometry; check product terms and scale limitations.
5. **State PWD / urban local bodies / BRO / port authorities**: authoritative supplements for SH, district, urban, border, hill, coastal, industrial and port roads.

Do not scrape or redistribute restricted GIS services. Store source URL, licence, attribution, retrieval date and source version for every imported dataset.

## Data model

- `road_segments`: canonical physical line segments with one primary class and geometry.
- `road_segment_tags`: functional tags (many-to-many).
- `road_segment_admin`: state, district, sub-district and local administrative links using stable LGD codes.
- `road_corridors`: curated origin/destination journeys composed of ordered road segments.
- `road_segment_station`: many-to-many association to CNG, EV, petrol and diesel stations, with snap distance, network detour and access evidence.

Do not treat a corridor card as a road segment. One NH can support many corridor journeys, and a corridor can traverse multiple road classes.

## Required ingestion workflow

1. Acquire source datasets with permitted access and preserve originals in a versioned raw area.
2. Convert to GeoPackage/GeoParquet or GeoJSON for interchange; standardize geometry to EPSG:4326.
3. Normalize primary class and functional tags using `config/road_taxonomy.json`.
4. Match administrative geography using official LGD codes, not names alone.
5. Validate geometry, bounds, length, missing attributes and source licence.
6. Flag duplicate candidates for review; never automatically delete roads.
7. Link stations by road-network routing/access, not straight-line proximity alone.
8. Publish only records meeting the declared verification threshold; show source and last-verified date.

## Validation

Run:

```bash
python scripts/validate_road_network.py --input data/roads/road_segments.geojson
```

The validator checks required properties, primary class, tags, geometry type and India coordinate bounds. It does not prove authority ownership, road existence, operational status, or legal station access.

## Acceptance criteria

- All 36 States/UTs represented in the administrative coverage report, including explicit zero-coverage rows.
- Every imported segment has source attribution, licence, stable source ID and update date.
- NH/NE/SH/MDR/ODR/VR/UR coverage reported separately by state and district.
- Functional tags do not inflate physical road counts.
- District/sub-district/locality matching uses LGD identifiers where available.
- Every geometry passes validation; unresolved geometry and admin matches remain flagged.
- Station associations include route access/detour evidence; proximity alone is not called "on highway".
- Existing fuel station records are retained; no destructive deduplication.

## Current status

This branch adds the taxonomy and validator contract only. Nationwide GIS acquisition, transformation, reconciliation and station-to-road linking remain pending until source datasets and permitted access are configured.
