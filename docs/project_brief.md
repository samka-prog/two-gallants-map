# Two Gallants — Walking the Ambiguity

## Goal

Recreate the walk of Joyce's "Two Gallants" (*Dubliners*, 1914; set on a Sunday evening in August, c. 1904) as a path that a non-Dubliner can follow and understand. It should keep two qualities of the text visible together:

- **Precision.** Joyce names street corners, railings, clocks and buildings with near-cartographic exactness.
- **Ambiguity.** He almost never says *how* the characters got from one named point to the next, and some places are left open on purpose: the house in Baggot Street, the "field" in Donnybrook, what really happened.

**Deliverables**
1. A walkpath visualisation: anchored points are drawn as precise marks, and the unnarrated stretches between them are drawn as a *fan of plausible routes* rather than one invented line.
2. A map that gives the story's important buildings a careful, attractive treatment (footprints or 3D, historical names, short notes).
3. **End product (decided 2026-11-16): a map of Dublin city that lets tourists walk the paths themselves.** Most likely a mobile-friendly web map with the text excerpts at each stop, possibly with a printable companion. Format details are still open.

## Characters & colour convention
| Character | Role | Colour (current plan) |
|---|---|---|
| Lenehan | follower, wanders alone in the middle section | red |
| Corley | leads the scheme, walks with the young woman | brown |
| The young woman ("slavey") | servant in a house in Baggot Street | sky blue (her innocence) |

Thematic category colours already used in the data: Men's Leisure/Social `#e67e22`, Women's Labor `#8e44ad`, Neutral/Transit `#7f8c8d`.

## Route skeleton (from the text)
*Visited* = the characters are physically there in the narration. *Mentioned* = the place comes up in dialogue or memory.

1. Rutland Square (now Parnell Square): "Two young men came down the hill of Rutland Square." *(mentioned: Dorset Street pub; Dame St / Waterhouse's clock; the canal; Baggot St; Donnybrook; Pim's; South Circular; Earl Street)*
2. Railings of Trinity College → Nassau Street → Kildare Street (harpist, *Silent, O Moyle*) → Stephen's Green, where they cross
3. Corner of Hume Street: the young woman is waiting. Corley names the meeting point, "Corner of Merrion Street"
4. Lenehan goes to the Shelbourne Hotel and waits, then follows the couple down one side of Merrion Square
5. **Lenehan alone:** Duke's Lawn railings → round Stephen's Green → down Grafton Street → *(crosses the river; route not narrated)* → **turns left at the corner of Rutland Square**, back at the story's starting point, which closes a circle → dark quiet street (Great Britain Street, now Parnell Street) → **Refreshment Bar**, where he eats peas and ginger beer
6. Capel Street → towards City Hall → Dame Street → corner of George's Street, meets two friends *(mentioned: Mac in Westmoreland St; Egan's)* → up George's Street → left at the City Markets → Grafton Street → clock of the College of Surgeons ("on the stroke of ten") → along the north side of the Green → corner of Merrion Street, waiting under a lamp
7. Corley and the young woman come back via Baggot Street (the house, the area steps) → Lenehan follows → corner of Ely Place, where the gold coin is revealed

Story-time cues to keep: an August Sunday evening, the College of Surgeons clock at ten, the trams at the corner of the square.

## Data inventory (local folder `~/Documents/study/project/mapvis`)
**Use these (Two Gallants):**
| File | What it is | Status |
|---|---|---|
| `locations_two_gal_categorized.csv` | **Current master**: 31 rows with sequence, visited/mentioned IDs, person, quote, comment, coordinates (lon,lat string), place type, literary analysis, category, colour | Needs the fixes listed below |
| `locations_two_gal_ordered.csv` | Earlier 29-row version (Baggot merged into one row), no category | Superseded |
| `locations_two_gal_add.csv` | Earlier version without the sequence column | Superseded |
| `Mapping_Dubliners_Project_ by_Jasmine_Mulliken_PhD.kml` | Original source dataset: all *Dubliners* stories, 207 placemarks | Reference, keep untouched |
| `Mapping_Dubliners_Project_Grouped.kml` | Same data grouped into story folders. The Two Gallants folder has 24 points + a **"Two Gallants" Route LineString** | Reference; the route line is useful for comparison |
| `visualize_two_gallants.py` | Static matplotlib/contextily map: KML points + CSV, coloured by category, a line per character → `two_gallants_map.png` | Latest static script |
| `group_placemarks.py`, `mapping_dubliners.py` | KML-by-story grouping utilities (near-duplicates of each other) | Merge into one |
| `update_locations.py` | One-off ID renumbering for the CSV (hard-coded absolute path) | Archive |
| `1dublinerstwogallants.R`, `dublinerstwogallants.R` | R/Leaflet + OSRM routing; an older 14-point route with approximate coordinates and stops that aren't in the text (e.g. O'Connell Bridge) | Superseded, but the OSRM approach can be reused |
| `two_gallants_map.html`, `two_gallants_precise_route.html`, `two_gallants_route.html`, `two_gallants_dynamic_timeline.html` | Earlier interactive outputs | Archive / compare |
| `JJD2_Small.pdf` | Gunn & Hart, *James Joyce's Dublin: A Topographical Guide to the Dublin of Ulysses* (rev. ed. 2022) | Key reference for 1904 street names, buildings and maps |
| `liu_vast11.pdf` | Liu et al., "Visual Analysis of Route Diversity", IEEE VAST 2011 | Method inspiration for the fan of alternative routes |

**Not part of this project (ignore):** `statt stadt 2026/`, interest-rate material, `grace.R`, `reading.R`, `leipzig visit.R`, `iceland.kml`, `outputs/gra_frames`, `outputs/zurich_gra_*` (GRA artwork), `test_basemap.png`, `scratch/test_osrm.py` (Zurich coordinates). Empty files: `locations_two_gal.csv` (0 bytes) and `v`.

## Known data issues in the master CSV
1. **The Refreshment Bar is misplaced.** Row 21 sits at `-6.2654, 53.3423`, south of the river near George's Street. The text puts it in the "dark quiet street" after Lenehan turns left at the corner of Rutland Square, i.e. Great Britain (Parnell) Street, and the row's own analysis note says so.
2. **Lenehan's northern loop is missing.** Grafton Street → Rutland Square corner → Great Britain Street is skipped, so the current map loses the strongest *circle* in the story: Lenehan returns alone to the place where the story began.
3. **Shared coordinates.** These points overlap on the map:
   - Dame St, Waterhouse's clock and "the canal" all use one point. The canal is not on Dame Street.
   - Westmoreland St and Egan's share one point.
   - Merrion Street corner and Merrion Square share one point.
   - The Shelbourne is almost on top of the Stephen's Green point.
4. **Missing KML point.** The grouped KML has a separate "George's Street" point (`-6.26446, 53.343199`, Lenehan walking up George's St) that isn't in the CSV.
5. **No measure of how precise a location is.** A building, a corner, a whole street ("down Grafton Street") and a suburb (Donnybrook) are all stored as one point each. That matters for the ambiguity idea, so it should be recorded explicitly.
6. **Coordinates are stored as a single "lon,lat" string.** Split them into two numeric columns or convert to GeoJSON.

## Proposed data model (next version of the master)
`id, seq, status (visited|mentioned), characters, quote, place_name_1904, place_name_today, geometry, precision (building|corner|street_segment|street|district), certainty (stated|inferred|conjectural), story_time, category, notes, source`

- Streets mentioned as walked ("down Grafton Street") become **line geometries** along the street, not points.
- Buildings (Shelbourne, College of Surgeons, City Hall, Trinity, Rotunda, Pim's, City Markets, Waterhouse's) get **footprint polygons**: start from OSM, then check them against Gunn & Hart / historical OS maps.

## Visual concept
- **Precision layer:** anchored corners and buildings drawn sharply (solid marks, footprints highlighted, 1904 names).
- **Ambiguity layer:** for each pair of consecutive anchors with no narrated route between them, compute *k* plausible pedestrian routes (OSMnx k-shortest paths, possibly weighted by 1904 street prominence or class) and draw them as a translucent bundle in the character's colour. Where the routes agree, the bundle is dense; where they diverge, it is wide.
- **Mentioned places** (memories, boasts, lies like "Pim's") are drawn in a different, ghostlier style, linked to the point where they were spoken.
- **Basemap:** muted modern basemap, with a historical OS map of Dublin as an option (check availability and licence).
- **Reader aid:** a timeline or text panel synced to the map, plus a 1904 → today street-name glossary (Rutland Sq → Parnell Sq, Great Britain St → Parnell St, Sackville St → O'Connell St).

## Roadmap (proposed 2026-11-16, towards the tourist walking map)
0. **Tidy the folder:** `data/raw`, `data/processed`, `src`, `outputs`, `references`, `archive`. Unrelated projects move out.
1. **Lock the story route (content):** go through the text and build the master list: anchor stops (visited, precise), streets walked, and mentioned places. Decide which stops go into the tourist version and which mentioned places stay as ghost markers only (e.g. Donnybrook, South Circular, which are far off route).
2. **Fix the geodata:** correct the coordinates (refreshment bar → Great Britain/Parnell St; split the shared points). Place each stop where a walker would actually stand. Record 1904 and today's names, precision and certainty. Take building footprints from OSM and check them against Gunn & Hart. → `two_gallants.geojson`
3. **Routes:** today's pedestrian network (OSMnx). For each unnarrated gap: the shortest route plus *k* plausible alternatives, filtered to streets that existed in 1904. Distance and time per chapter (Chapters: "The Two Gallants", "Lenehan Alone", "The Coin").
4. **Stop content for tourists:** quote, 1904/today name, one thing to look for, and a short note (the literary-analysis column rewritten shorter and less academic). Images: own photos or out-of-copyright historical images (check licences). Decide which language(s).
5. **Design:** visual identity (character colours, typography, muted basemap). Mock up three screens: chapter overview, stop card, and the between-stops route fan.
6. **Build:** mobile web map (MapLibre): GPS "you are here", chapter switching, ghost markers, highlighted buildings, the route fan. Test on a phone.
7. **Test the walk:** on site, or virtually via Street View. Fix stop positions and accessibility issues.
8. **Print companion & publish:** A3 fold-out map with a QR code per stop; shareable link.

## Tech
Python (geopandas, osmnx, shapely, contextily, matplotlib; folium/MapLibre for web), R/Leaflet in earlier iterations. CRS: WGS84 for storage, Irish Transverse Mercator (EPSG:2157) for distances and routing.

## Sources
- Joyce, *Dubliners* (1914): public domain (Project Gutenberg #2814)
- Jasmine Mulliken, PhD, *Mapping Dubliners Project* (KML dataset); MappingDubliners.org
- Gunn & Hart, *James Joyce's Dublin* (2022)
- Liu et al. 2011, "Visual Analysis of Route Diversity", IEEE VAST
