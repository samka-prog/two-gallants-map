# Visualisation plan

Decided 2026-12-02. Covers roadmap step 5 (design) and the start of step 6 (MapLibre build).

## Decisions
- **MapLibre** for the tourist map from now on (`web/`). `src/timeline_map.py` (folium) stays as the analysis map.
- **Motifs in v1:** light (evening, lamps, moon, the coin) and sound (the harp). Money thread and the closing loop at Rutland Square come later.
- **Critics' readings** appear in the stop card, collapsed, labelled as interpretation, with a link to the source post. Never on the map geometry.

## Encoding: one channel per meaning
| Meaning | Channel |
|---|---|
| Character | hue: Lenehan red, Corley brown, young woman sky blue |
| Story time | lightness of each route piece (P1 light → P92 dark) + an evening wash over the basemap (0 → 38 % navy) |
| Certainty | line style: solid = narrated, dashed fan = not narrated, dotted = unseen/off-map |
| Precision | geometry: point / building / street (footprints and street glows still to come) |
| Motifs | small symbols; **gold is reserved for the coin** |
| Critics | typography in the stop card only |

Mood never changes a line's colour.

## Motifs v1 and their text anchors
| Motif | On the map | Text |
|---|---|---|
| Evening | basemap darkens with the timeline | "The grey warm evening of August…" [P1] |
| Moon | corner widget with a double halo, from P16; veiled from P31; hidden after P42 (our choice) | [P16], [P31] |
| Harp | ♪ marker at Kildare St; rings travel up the street and stop at the Green | [P53], [P54] |
| Harp echo | faint rings on Lenehan's way back past Merrion Square | [P72] |
| Lamp in shadow | pale halo + shadow pool at the corner of Merrion St | [P80] |
| First lamp + coin | halo at Ely Place, gold coin appears at P92 | [P92] |

## Pedestrian precision (added 2026-12-02)
- Narrated legs are routed on today's pavements and crossings (`src/walking.py`, OSM with `footway=sidewalk|crossing` and crossing types). Pavements that OSM records only as a road tag (`sidewalk=left|right|both`) are built as lines offset from the carriageway. Paths inside parks and college grounds are avoided (the Green's perimeter path inside the railings is a pedestrian way named "St. Stephen's Green": not the pavement).
- Stops sit on the pavement the text implies (`PAVEMENT` in `timeline_map.py`), e.g. the Trinity railings side of Nassau St, the park side of the Green by the chains, the house side of Baggot St and Lenehan on "the other footpath".
- Where Joyce says how they crossed, the crossing is drawn straight and marked as his ("crossed the road" P54, "sauntered across" P69, "crossed the road obliquely" P70, "ran eagerly across the road" P84); the directions add where the nearest safe crossing is today.
- Each stop card has turn-by-turn directions ("Walk on"): street, pavement side, turns, crossings (lights / zebra / marked / unmarked).

## Violin of plausible routes
Where the text gives only the two ends of a leg, the fan of plausible routes (up to 20, at most 25 % or 150 m longer than the shortest, at least 40 m apart) is drawn as a **violin**: the area the routes cover, pinched at the two stated places and wide where they spread, with the routes as thin dashed lines inside. Three legs: Rutland Square → Trinity, Grafton St → Rutland Square, Capel St → City Hall.

## Screens
1. **Chapter overview:** chapter chips with Lenehan's distance and walking time (4.5 km/h), story-time slider with clock ticks (P42, P65, P80, the coin).
2. **Stop card:** quote + [Pn], characters, certainty and precision chips, motif chips, *Critics' reading* (collapsed), *Mapping notes* (collapsed).
3. **Fan view:** the violin is on the map; picking one route and following it with GPS is not built yet.

## Files
- `src/export_web.py` → `web/data.js` (routes with story time per piece, stops, ghosts, motifs, sound points, readings, chapter distances).
- `data/processed/readings.csv` → critics' claims. `checked` = `excerpt` (seen in the post's own text) or `summary` (from a summary only; check the post before publishing).
- `web/index.html`, `web/app.js`, `web/style.css`. Basemap: OpenFreeMap Positron (no key), road-number shields hidden.

## Next
1. Check the `summary` readings against the posts.
2. Fan view (screen 3) and route choice.
3. Building footprints and street glows (precision layer).
4. Motifs v2: money thread to the coin, the loop closing at Rutland Square.
5. Phone test outdoors (readability of the evening wash in daylight).
