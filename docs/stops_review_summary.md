# Stops review: text vs. data (2026-11-16)

**Inputs**
- Text: `two_gallants_joyce_1914.txt` (Standard Ebooks / PG #2814, paragraphs [P1]–[P92]).
- `two-gallants.pdf` (libraryofshortstories.com) has the same wording. The only differences are older hyphenated spellings (good-night, lamp-post, work-girls), which are closer to 1914.
- Data: `locations_two_gal_categorized.csv` (31 rows) and the Mapping Dubliners KML.
- Full table: `stops_review.csv` in the mapvis folder (31 rows + 9 missing stops, with paragraph, verdict, issue and fix for each).

## What's solid
- All 31 quotes appear verbatim in the text, in the right paragraphs.
- 29 of 31 coordinates are copied exactly from the Mulliken KML. Only the Refreshment Bar and the College of Surgeons were placed by hand, and both are off.

## Corrections needed
**Coordinates**
- Refreshment Bar → Great Britain (Parnell) St. Certainty: inferred.
- College of Surgeons → about 150 m east, onto Stephen's Green West.
- Merrion Square (row 18) is on the Merrion Street corner point.
- The canal is on Dame Street.
- Egan's is on Westmoreland Street; its real location is unknown.
- Stephen's Green and the Shelbourne are 16 m apart.

**Shared points:** 3/4/5, 6/30, 16/18/29 and 25/26 each share one coordinate.

**Person fields**
- Hume St (row 15): Lenehan is there too. *Corrected 2026-12-02:* he only passes by (P70). Corley and Lenehan part across the road, by the Green's chains (new stop `N_chains`, P55–68); only Corley crosses to her (P69).
- Baggot St climax (row 30): Lenehan watches from the other footpath.

**Descriptions that overstate the text**
- Shelbourne: "Lenehan avoids its front" is not in the text.
- Baggot St: "theft" and "receives payment" are implied, not stated.
- Unsourced claims: "part of the Donnybrook tram route", "only two shared refs with A Little Cloud", "metaphor for corruption".

**Category**
- Pim's is Corley's lie about having a job, not leisure.

**Ely Place:** split into the corner (P90) and the first lamp where the coin is shown (P92).

## Missing from the data
1. Kildare Street Club, the building whose porch the harpist plays near (P53).
2. The Donnybrook tram the couple board (P71). Their hour away is unseen and probably in Donnybrook: an inferred off-map journey.
3. Round Stephen's Green (P73).
4. **Corner of Rutland Square, revisited (P73):** the story's main circle.
5. The unnarrated stretch Grafton St → Rutland Sq (P73).
6. Walking up George's Street (P80); already in the KML.
7. Grafton Street, second time (P80).
8. North side of the Green (P80).
9. Corley walking towards Stephen's Green after the house (P83).

## Story-time cues to add
- Trinity clock, "Twenty after" (P43)
- Meeting set for "Half ten" (P65)
- Lenehan leaves his friends "a quarter to ten" (P80)
- College of Surgeons clock, "on the stroke of ten" (P80)
- "Surely half-an-hour" of waiting (P81)

## Unnarrated stretches (route-fan candidates)
- Rutland Sq → Trinity
- Grafton St → Rutland Sq corner
- Capel St → City Hall (river crossing)
- The couple's unseen hour (Donnybrook tram → back to Baggot St)

## Still open
Exact positions of the corners and buildings, Waterhouse's clock, Egan's and the canal. This needs map data (OSM was blocked in this session) or Gunn & Hart.
