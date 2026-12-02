# Two Gallants: tourist walking map of Dublin

Project context for Claude Code. Read this first; details are in `docs/`.

## Goal
Build a map of Dublin that lets tourists walk the paths of Joyce's "Two Gallants" (*Dubliners*, 1914; set on an August Sunday evening, c. 1904). It should show two things together:
- **precision:** the named corners, railings, clocks and buildings, as sharp points;
- **ambiguity:** the stretches Joyce doesn't narrate, as a *fan of plausible routes* rather than one invented line.

End product: a mobile-friendly web map (likely MapLibre) with text excerpts at each stop, three walking chapters ("The Two Gallants", "Lenehan Alone", "The Coin"), ghost markers for places only mentioned, highlighted story buildings, and later a printable A3 companion with QR codes.

## Conventions
- **Character colours:** Lenehan **red**, Corley **brown**, the young woman ("slavey") **sky blue** (her innocence). Old scripts still use other colours; update them when touched.
- **Primary text:** `two_gallants_joyce_1914.txt` (public domain). Cite passages as paragraph numbers `[P1]`–`[P92]`. `two-gallants.pdf` is the same text from another edition.
- **Never overwrite source data:** `Mapping_Dubliners_Project_ by_Jasmine_Mulliken_PhD.kml`, `Mapping_Dubliners_Project_Grouped.kml` and `locations_two_gal_categorized.csv` stay untouched. Write corrected data as new files.
- **Don't delete files.** Move superseded ones to `archive/`.
- **Separate what Joyce states from what's inferred.** Descriptions must not claim more than the text: record `certainty` = stated | inferred | conjectural.
- **CRS:** store in WGS84 (EPSG:4326); measure and route in Irish Transverse Mercator (EPSG:2157).
- Python with geopandas, osmnx, shapely, contextily, matplotlib, folium. Use a project virtual environment and `requirements.txt`.

## Files
Run scripts from the project root (paths are root-relative).

**Use:**
- `data/raw/`: source data, read-only. `locations_two_gal_categorized.csv` (current master, 31 stops; has known errors, see `docs/stops_review_summary.md`); the two Mapping Dubliners KMLs (the Grouped one has a Two Gallants folder of 24 points + a route line); `two_gallants_joyce_1914.txt` and `two-gallants.pdf`.
- `data/processed/stops_review.csv`: row-by-row review against the text, with fixes and 9 missing stops (no coordinates; join it to the master by `sequence`).
- `src/timeline_map.py`: **main map.** Folium map of each character's walk, routed on the OSM street graph and coloured by story time (Lenehan red, Corley brown, young woman sky blue; light → dark from P2 to P92). Solid = narrated, dashed = unnarrated route fan, dotted = unseen/off-map, grey circles = mentioned only. The itinerary is the explicit `LEGS` list (taken from the text, not from the Person column). Writes `outputs/two_gallants_timeline.html` and `data/processed/timeline_stops.csv`.
  - `src/stops.py`: master CSV + the review fixes → stop table (status, certainty, precision, position source). Interim step towards the GeoJSON.
  - `src/osm_utils.py`: OSM street graph (cached in `data/cache/`, git-ignored; network_type "all", undirected), named junctions, routing, route fans (iterative penalty).
- `web/`: **tourist map (MapLibre).** `index.html` + `app.js` + `style.css`; data in `web/data.js`, written by `src/export_web.py` (reuses `LEGS` and routing from `timeline_map.py`). Story-time slider with evening wash, motifs v1 (lamps, moon, harp rings, gold coin), stop cards with critics' readings collapsed (`data/processed/readings.csv`). Narrated legs follow today's pavements and crossings and come with turn-by-turn directions (`src/walking.py`: walking graph `data/cache/dublin_ped.graphml` and park outlines `data/cache/dublin_parks.geojson`, both re-downloadable; stop pavement sides in `PAVEMENT` and story crossings in `Leg.story`, `timeline_map.py`); unnarrated legs are drawn as violins of plausible routes. Open via a local server: `python3 -m http.server -d web`. Design decisions: `docs/visualisation_plan.md`.
- `src/experiment_lenehan_fans.py`: experiment, Lenehan only. Hue + opacity follow his progress through the stops (`--axis paragraph` for story paragraphs; that axis is too dark after stop 12). Each leg is labelled "given" (the text names the street) or "fan" (endpoints only, 8 of 25 legs), and each fan is computed separately on named streets only (`street_graph`: no park interiors or modern plazas). Output: `outputs/experiment_lenehan_fans*.html`.
- `src/latest_paths.R`: the older R/Leaflet timeline map (OSRM routing). Superseded by `timeline_map.py` and broken: it assigns 8 column names to a 9-column CSV.
- `src/visualize_two_gallants.py`: static PNG map (straight lines, category colours) → `outputs/two_gallants_map.png`
- `src/group_placemarks.py` / `src/mapping_dubliners.py`: KML parsing (near-duplicates; merge them). group_placemarks now writes to `data/processed/`.
- `references/` (git-ignored PDFs): `JJD2_Small.pdf` (Gunn & Hart, *James Joyce's Dublin*, 1904 street names and buildings); `liu_vast11.pdf` ("Visual Analysis of Route Diversity", method for the route fans)

**Superseded:** `archive/` (old CSVs, `.numbers`, `update_locations.py`, `*dublinerstwogallants.R`, old `two_gallants_*.html` outputs and `_files/`, empty `locations_two_gal.csv` and `v`).

**Not this project (ignore, don't read):** `other_projects/` (git-ignored).

## Status (2026-11-17)
- Done: project brief; plain text downloaded; all stops checked against the text (`stops_review.csv`); folder tidied and put under git; first timeline map (`src/timeline_map.py`) with the review fixes applied.
- **Next:**
  1. Build the corrected master as `data/processed/two_gallants.geojson` from the review. Fields: `id, seq, status, characters, quote, para, place_name_1904, place_name_today, geometry, precision, certainty, story_time, category, notes, source`.
  2. Fix positions with OpenStreetMap/Overpass (corners, building footprints), checked against Gunn & Hart. Still unresolved: Waterhouse's clock, Egan's, the canal.
  3. Route fans for the unnarrated stretches with OSMnx. A first version exists (`route_fan`), but parallel carriageways (e.g. O'Connell St) count as separate routes: measure diversity by Hausdorff distance or merge parallel ways.
- Full plan: `docs/project_brief.md` (roadmap steps 0–8).
