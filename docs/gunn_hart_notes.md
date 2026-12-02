# Gunn & Hart: what *James Joyce's Dublin* says about the Two Gallants stops

Source: Ian Gunn & Clive Hart (with Harald Beck), *James Joyce's Dublin: A Topographical Guide to the Dublin of Ulysses*, revised edition (Split Pea Press, 2022), `references/JJD2_Small.pdf`. Page references are given as **PDF page / printed page**. Row-level data: `data/processed/gunn_hart_matches.csv` (76 rows).
Stop list: `data/processed/timeline_stops.csv`. It has **39** stops, not 40: S01–S30, S31a, S31b and 7 `N_` rows.

## Summary

- **38 of 39 stops have at least one match; 1 has none** (S26 Egan's).
  - **8 stops are identified as a building with an address**: Waterhouse's (S04), Pim's (S08), Shelbourne (S17), Duke's Lawn / Leinster House (S19), City Hall (S23), City Markets (S27), Royal College of Surgeons (S28), Kildare Street Club (N_club). Trinity College (S11) and the Rotunda (S01) are listed too, but only at street level.
  - **27 stops are matched through their street, corner or route**, using the 1904 tram routes, the location maps and Ulysses walks along the same streets.
  - **3 stops have only conjectural context**: S02 Dorset Street pub, S05 the canal, S31b the first lamp.
- The book treats Dubliners places only briefly: "Places occurring only in Dubliners … are not discussed in detail" (115/121). In practice that means an address, a map button and a grid square, with no commentary.
- **The most useful single source is Appendix 2, the 1904 tram routes (169–171 / 183–185), with Map XVII (176 / 190–191).** It lists the streets of every tram line, so it shows which streets had trams and where the Donnybrook tram could be boarded.

### Key findings
1. **Waterhouse's clock (S04) can now be placed.** It was Waterhouse and Co., gold and silver smiths, 25–26 Dame Street (151/157). On Map VIII (161/172–173) the shop is on the **south side of Dame Street**, between the corner of South Great George's Street and Dame Court, with Hely's next door to the east. My estimate from the map is **lon −6.26398, lat 53.34410 (±20 m)**. That is about **35 m from S24 (corner of George's Street)**, so the pick-up spot Corley describes and the corner where Lenehan meets his friends are practically the same place. G&H never mention the clock itself.
2. **Pim's (S08) is in the wrong place on the current map.** Pim Brothers was at 75–88 South Great George's Street (143/149). Map VIII puts it on the **west side at the north end, just south of Dame Street**: about lon −6.26468, lat 53.34376. The current point is about **270 m further south**. Lenehan passes it when he "went up George's Street" (P80).
3. **The Donnybrook tram (N_tram) didn't run on Merrion Square West.** Route 6 ran Donnybrook Bridge → Morehampton Rd → Waterloo Rd → Baggot St → Fitzwilliam St Lower → Merrion Square East and North → Clare St → Nassau St … (170/184). The couple could only board on Merrion Square North, Merrion Square East or Clare Street. After walking down Merrion Square West, the natural boarding point is the **north-west corner, on Merrion Square North**. The trams were open-topped double-deckers (169/183), which fits "climbing the stairs".
4. **"One side of Merrion Square" (S18) is probably the West side.** On Bloomsday at 10 p.m. Mulligan walks from Ely Place "along Upper Merrion Street and Merrion Square West, turning right into Merrion Square North" (106/112). That is the same line, at the same hour, ending where the Donnybrook tram ran.
5. **Lenehan's "turned to the left at the City Markets" (S27) means Exchequer Street.** The South City Market is on the east side of South Great George's Street, with Exchequer Street along its north side. Exchequer Street continues as Wicklow Street to Grafton Street, which matches N_grafton2 at Grafton × Wicklow (maps VIII and XI).
6. **Capel Street to City Hall (S22 → S23) is a single route**: Capel St → Grattan (Essex) Bridge → Parliament St → Cork Hill. Tram route 15 ran exactly this way (171/185), so this leg barely needs a fan.
7. **Grafton Street had trams only at its north end**, between College Green and Nassau Street (169–170/183–184). The long stretch up to the Green had no trams.

### Contradictions with `timeline_stops.csv`
| Stop | Current | Gunn & Hart | Action |
|---|---|---|---|
| S08 Pim's | −6.265662, 53.341334 | 75–88 S. Great George's St, west side, north end (~−6.26468, 53.34376) | **Move ~270 m north** |
| N_tram | "north end of Merrion Square West" | Donnybrook tram ran on Merrion Sq North/East and Clare St, not West | **Snap to Merrion Square North at the NW corner**; update the position text |
| S04 Waterhouse's clock | unplaced | 25–26 Dame St, south side, next to the George's St corner (~−6.26398, 53.34410) | **Place it** (`certainty`: address stated, position inferred) |
| S21 Refreshment Bar | note implies a quiet street | Great Britain St carried tram route 12 (171/185) | Minor: note that "dark quiet street" was still a tram street |

No other stop conflicts with the book. City Hall, the Shelbourne, the College of Surgeons (current OSM point), the Kildare Street Club, Duke's Lawn and the City Markets all agree with G&H.

---

## Stop by stop

**S01 Rutland Square (start).** The Rotunda is listed under "Rutland Square (Parnell Square)" (146/152; Map IV 157/166–167). Tram routes 5–8 ran along Rutland Square East (170/184). That supports placing the start on **Parnell Square East**, although G&H say nothing about a hill. The unnarrated stretch to Trinity follows the tram trunk line: Sackville St, O'Connell Bridge, Westmoreland St, College Green (Map 16, 48/48; 169/183). G&H give no source for the Rotunda's founding, so that CSV note is still open.

**S02 Dorset Street pub.** Joyce names no pub. G&H list three Dorset Street pubs for Ulysses: O'Rourke at 72–73 Upper (142/148), Cassidy at 71 Upper (121/127) and M'Auley at 39 and 82 Lower (137/143). Any of them would be conjecture, so keep this stop at street level.

**S03 Dame Street.** In 1904 the house numbers stopped at 82 (132/138). Five tram routes used the street (4, 7, 8, 11, 15). No change.

**S04 Waterhouse's clock.** See Key finding 1 and the section on unresolved stops below.

**S05 The canal.** Nothing direct. See the section on unresolved stops below.

**S06 Baggot Street house (mentioned).** Lower and Upper Baggot Street appear on Map XII (165/178) and Map II. The Donnybrook tram (route 6) ran along Baggot Street (170/184), which matches "paying the tram out and back" (P10). No house number anywhere.

**S07 Donnybrook field.** Route 6 started "From the Dodder at Donnybrook Bridge" (170/184), and Map II shows the village (155/162–163). The tram terminus is the likely arrival point. The field can't be identified, and the KML point is fine at district level.

**S08 Pim's.** See Key finding 2. It is also one of the "real places" named in the Two Gallants passage (19/18).

**S09 South Circular.** G&H confirm it is a long ring road: Raymond Terrace, Rialto Bridge and the Richmond Bridewell are all listed on it (145/151, 122/128), and Map XIV shows it (167/180–181). Tram route 7 ran along it. Show it as a line or a label rather than a point.

**S10 Earl Street.** North Earl Street appears in the address list (e.g. Meagher, 4 N. Earl St, 139/145). The Howth tram ran along it (169/183). Monto, "universally known" as the brothel quarter, lay just beyond Talbot Street (70/75), which supports the "on the turf" reading.

**S11 Trinity College railings + clock.** Trinity College is listed (150/156, D53.19), and Map 16 shows College Green, the Provost's House and Yeates & Son (48/48). **G&H never mention a Trinity clock.** The nearest thing is the Northern Banking Co. at 114 Grafton St, opposite the Provost's House, where Bloom looks for "a little watch up there on the roof of the bank" but fails to see it (95/101). That is a conjectural candidate only.

**S12 Nassau Street.** Trams 1, 3, 5, 6 and 16 ran along it. G&H route Stephen and Mulligan from Kildare St "turning left, along Nassau Street" (105/111) and Artifoni along College Green, Nassau St and Clare St (52/52–53). These are the gallants' streets in reverse.

**S13 Kildare Street / harpist.** Map XI (164/176–177) shows the club at the north end, then the Library, the Museum and Leinster House, with the street running "up" (south) to the Green. Nothing on the harpist.

**N_club Kildare Street Club (porch).** Kildare Street Club, 1–3 Kildare Street (134/140, D54.7). On Map XI it is the corner building on the **east side of Kildare St at Leinster St**, which agrees with the current point. The Turkish baths were next door at 11 Leinster St (40/40).

**S14 Stephen's Green (crossing).** Route 5 ran along Stephen's Green North (170/184), which fits "the noise of trams" (P54). Boylan makes the same turn from the south end of Kildare St onto Stephen's Green North (82/88).

**S15 Corner of Hume Street.** Hume St runs from Stephen's Green East to Ely Place (Map XI). Tram route 9 turned at this corner (Hume St → Stephen's Green East, 170/184). G&H don't name a tram stop here.

**S16 / S29 Corner of Merrion Street.** The Huguenot Churchyard at 10 Merrion Row (133/139) confirms that the street from the Green is **Merrion Row**, with the "corner of Merrion Street" at its east end. Route 9 crossed this junction from Merrion St into Ely Place. For P81, "each tram stopped at the far corner of the square", see the S29 rows in the CSV. The inbound Donnybrook tram would stop either at the SE corner of Merrion Square (Baggot St × Fitzwilliam St, Map XII 165/178) or at the NW corner (Clare St). This is conjectural, so show both.

**S17 Shelbourne Hotel.** Shelbourne Hotel, 27–32 St Stephen's Green North (148/154, D56.7). Map XI puts it east of the Kildare St corner. Consistent with the current point.

**S18 Merrion Square (following).** See Key finding 4. Route 9 ran on the West side, routes 1, 6 and 16 on the North side, and route 6 on the East side.

**N_tram Donnybrook tram.** See Key finding 3. Snap the point onto Merrion Square North.

**S19 Duke's Lawn railings.** "Duke's Lawn is on the Merrion Square side of the house" (135/141, D56.19). Map 67 labels it "Leinster Lawn (Duke's Lawn)" on Merrion Square West, with the National Gallery next to it (141/147). The 1904 name is Duke's Lawn; today it is Leinster Lawn. Consistent.

**N_round_green Round Stephen's Green.** Trams ran on the West side (route 3), the North side (route 5) and the East side (routes 5 and 9). No route used the South side. Nothing tells us which way Lenehan went round.

**S20 Grafton Street (1st time).** Lenehan walks the tram-free length of Grafton Street, then takes the unnarrated trunk line through College Green, Westmoreland St, O'Connell Bridge and Sackville St (48/48; 169/183). G&H list the 1904 shops: Brown Thomas, Switzer's, Maison Claire, Thornton's.

**N_rutland_return Corner of Rutland Square (return).** "Great Britain Street (Parnell Street)" (148/154). Map IV shows it running west from the top of Sackville St, so walking north, "turned to the left" means west. Consistent.

**S21 Refreshment Bar.** No match for the shop. The street is Great Britain Street (Parnell Street), with Simpson's Hospital at 206 and Williams & Woods at 204–206 near Capel St (148/154, 152/158). Tram route 12 ran along it (171/185).

**S22 Capel Street.** The Capel Street Public Library was at no. 106 (121/127). The river crossing goes by Grattan Bridge, which G&H list as "Essex Bridge (= Grattan Bridge)" (128/134), and Parliament St, as in Key finding 6.

**S23 City Hall.** City Hall, Cork Hill (122/128, D58.15; Map VII). Consistent.

**S24 Corner of George's Street.** Rowe's, at 2 South Great George's St, stood on the corner, and Waterhouse's was the next building along Dame St (Map VIII). Trams 4, 7 and 8 turned here.

**S25 Westmoreland Street (Mac).** Only neighbouring addresses: the Ballast Office, Harrison's and the Irish Times (117/123 etc.). Nothing on Mac.

**S26 Egan's.** No match. See the section on unresolved stops below.

**S27 City Markets.** South City Market, South Great George's Street (149/155, D58.30). See Key finding 5. Kellett's draper had an entrance in the Market Arcade (134/140).

**N_georges_walk George's Street (walking up).** Lenehan walks south past Pim's, which is on the west side (143/149). Trams 4, 7 and 8 ran on this street.

**N_grafton2 Grafton Street (2nd time).** Wicklow Street joins Grafton Street here (maps VIII and XI). Consistent.

**S28 College of Surgeons clock.** Royal College of Surgeons, 123 St Stephen's Green West (146/152, D59.17). Map XI shows the building at the north end of the West side, by York St. That agrees with the current OSM point; the "150 m too far west" note was about the old KML point. **G&H don't mention the clock.** Tram route 3 passed in front of it.

**N_green_north North side of the Green.** The Shelbourne is on this side, Boylan walks the same street, and tram route 5 ran along it.

**S30 Baggot Street house (climax).** Lower Baggot Street (Map XII 165/178), with Burke's at no. 50 (120/126). The tram ran along the street. No house identified.

**S31a Corner of Ely Place.** Ely Place runs south from the junction to Hume St (Map XI). Coming from Baggot St towards the Green, "swerved to the left" means south. Route 9 trams ran up lower Ely Place. George Moore lived at 4 Upper Ely Place (140/146), and Mulligan is there from 8 to 10 p.m. on Bloomsday (106/112).

**S31b First lamp, Ely Place.** Nothing about lamps. The only clue is the route 9 tram line along the lower part of Ely Place.

---

## The unresolved stops

### Waterhouse's clock (S04): resolved to about 20 m
- **Stated:** "Waterhouse and Co., gold and silver smiths, 25–26 Dame Street", Map VIII button 579 (151/157; D50.31).
- **Inferred from Map VIII (161/172–173):** south side of Dame St, in the short block between South Great George's St (Rowe's at no. 2 on the corner) and Dame Court, with Hely's (27–30 Dame St) to the east. I georeferenced the map from its Irish Grid lines, checked it against the Ballast Office (about 30 m off) and adjusted it to the OSM corner of George's St. The result is **lon −6.26398, lat 53.34410**.
- **Not in G&H:** the clock itself, and whether it hung over the pavement. Check against the OSM building at 25–26 Dame St or a photograph before finalising.
- **For the map text:** P10 (Corley's pick-up) and P79 (Lenehan's friends at the corner of George's Street) happen within about 35 m of each other. Label this as an inference.

### Egan's (S26): no match
- The text layer, the letter-spaced map labels and the address index have no Egan's pub or business. The only Egan is A. W. Egan of the B&I Steam Packet Co., 3 North Wall Quay (128/134), who is unrelated.
- The book adds nothing about the CSV's "a pub off Sackville Street", and that claim is still unverified. Next sources: Thom's 1904 directory (publicans under Egan), and Jackson & McGinley, *James Joyce's Dubliners: An Illustrated Edition*, which is in the G&H bibliography.

### The canal (S05): nothing direct, two candidates
- G&H never discuss Corley's walk. They do give the geography:
  - Lad Lane "running from Lower Baggot Street to the Grand Canal" (135/141);
  - the Grand Canal crossing Baggot St by the City of Dublin Hospital, 18 Upper Baggot St (Map II, 155/162–163);
  - Eustace Bridge (Leeson St) on Map XIV (167/180–181).
- The Donnybrook tram crossed the canal at Baggot Street (170/184, inferred from the route list).
- **Suggestion (conjectural):** show a fan from Dame St to the Grand Canal between **Leeson St (Eustace) Bridge and Baggot St Bridge**, ending in Baggot St, rather than one point. Baggot Street Bridge is the most likely single crossing, because the slavey lives on Baggot Street.

---

## Passages that mention "Two Gallants" directly
1. **PDF 19 / p. 18** (Chapter 1, "Applied Thomism"): "The perambulations of the two gallants are presented with a Ulyssean care for accuracy". The passage goes on to name Mulligan's, Corless's, Pim's and Downes's cakeshop as real places. Of these, only Pim's is in Two Gallants.

This is the only passage that names the story. The other links are the nine D49–60 page references in the List of Addresses: Waterhouse, Pim, Trinity College, Kildare Street Club, Shelbourne, Leinster House, City Hall, South City Market and the Royal College of Surgeons (pp. 128–157 printed). Lenehan and Corley appear in the book only as Ulysses characters (85/91, 120/126).

---

*Method note.* I searched the text extraction with a whitespace-collapsing search, which also catches the letter-spaced map labels. The PDF couldn't be rendered with the Read tool (poppler isn't installed), so I extracted single pages with pypdf and rasterised them with macOS `sips`. I read maps II, IV, VII, VIII, XI, XII, XIV and XVII as images. The map-derived coordinates are approximate (±20–25 m), because the buttons label places rather than marking exact positions.
