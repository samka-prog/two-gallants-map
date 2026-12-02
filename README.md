# Two Gallants: a walking map of Joyce's Dublin

A mobile web map for walking the routes of James Joyce's "Two Gallants" (*Dubliners*, 1914), set on an August Sunday evening around 1904.

**Open the map:** see the GitHub Pages link in this repository's About section.

- **Precision:** the corners, railings, clocks and buildings the story names, placed on the pavement where a walker would stand. Turn-by-turn directions follow today's pavements and crossings; where Joyce says how the characters crossed a road, that crossing is drawn as he describes it.
- **Ambiguity:** where the story gives only the two ends of a walk, the plausible routes between them are drawn as a shaded "violin" instead of one invented line.
- **Story time:** a slider darkens the map from the grey evening [P1] to the gold coin [P92], with the harp's music, the lamps and the moon on the way.

Colours: Lenehan red, Corley brown, the young woman sky blue. Paragraph references [P1]–[P92] follow `data/raw/two_gallants_joyce_1914.txt` (public domain). Each description separates what Joyce states from what is inferred.

## Run locally
```
python3 -m http.server -d web        # then open http://localhost:8000
```
To rebuild the map data (Python 3, `pip install -r requirements.txt`):
```
python src/export_web.py             # writes web/data.js
```
The OpenStreetMap downloads are cached in `data/cache/` (not in git) and re-created on first run.
The Mapping Dubliners KML files used by the scripts are not included: download them from the [Mapping Dubliners Project](https://mappingdubliners.org/) and place them in `data/raw/`.

## Sources and credits
- Story text: James Joyce, "Two Gallants", *Dubliners* (1914), public domain.
- Map data © OpenStreetMap contributors (ODbL); basemap by OpenFreeMap.
- Earlier stop locations and critical readings: [Mapping Dubliners Project](https://mappingdubliners.org/) by Jasmine Mulliken, PhD. Readings are paraphrased and linked to their posts.
- 1904 topography checked against Ian Gunn & Clive Hart, *James Joyce's Dublin* (notes only; the book is not included).
