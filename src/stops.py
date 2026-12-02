"""Stop table for "Two Gallants": the master CSV with the fixes from stops_review.csv.

Interim step towards data/processed/two_gallants.geojson (roadmap step 1). The
source files are only read, never written.

Every stop records:
  status     walked | mentioned | narrated past | dialogue: future | named building
  certainty  stated | inferred | conjectural  (does Joyce state the place, or is it inferred?)
  precision  building | corner | street | district
  position   where the coordinate comes from (Mulliken KML, OSM junction, ...)
Stops with lon/lat = None are named in the text but not placed yet.
"""

import pandas as pd

from osm_utils import junction, on_street, to_itm, to_wgs

MASTER = "data/raw/locations_two_gal_categorized.csv"
REVIEW = "data/processed/stops_review.csv"

GREEN = "St. Stephen's Green"
WOMAN = "young woman"


def _characters(person):
    p = person.replace("the Lady", WOMAN).replace(" (acquaintance)", "")
    return [c.strip() for c in p.replace(" and ", ",").split(",") if c.strip()]


def _osm(G, a, b=None, near=None):
    """WGS84 (lon, lat) of a junction of two streets, or of the nearest point on one street."""
    near_pt = to_itm(*near) if near else None
    pt = junction(G, a, b, near_pt) if b else on_street(G, a, near_pt)
    return to_wgs(pt)


def build_stops(G):
    master = pd.read_csv(MASTER)
    review = pd.read_csv(REVIEW, dtype=str)
    issues = dict(zip(review["sequence"], review["issues"].fillna("")))

    rows = {}
    for r in master.itertuples(index=False):
        seq = int(r.sequence)
        lon, lat = (float(v) for v in r.Coordinates.split(","))
        visited = r[3].strip() == "Visited"  # "Visited or Mentioned"
        rows[f"S{seq:02d}"] = dict(
            seq=str(seq),
            place=review.loc[review["sequence"] == str(seq), "place"].iloc[0],
            para=int(review.loc[review["sequence"] == str(seq), "text_paragraph"].iloc[0].split()[0][1:]),
            status="walked" if visited else "mentioned",
            characters=_characters(r.Person),
            quote=r[5].strip().strip('"').strip(),  # "Text Excerpt"
            story_time="",
            certainty="stated",
            precision="street" if "Street" in r[8] else "building",  # "Type of Place"
            category=r.Category,
            lon=lon, lat=lat,
            position="Mulliken KML",
            note=issues.get(str(seq), ""),
        )

    def fix(sid, **kw):
        rows[sid].update(kw)

    # ---- fixes from stops_review.csv, row by row ----------------------------
    # The KML point is inside the Rotunda grounds; "the hill of Rutland Square" is the
    # east side (Cavendish Row / Parnell Sq East) running down to Sackville St.
    hill = _osm(G, "Parnell Square East", near=(rows["S01"]["lon"], rows["S01"]["lat"]))
    fix("S01", lon=hill[0], lat=hill[1], certainty="inferred",
        position="OSM, Parnell Square East (which side of the square is inferred); KML point was inside the Rotunda grounds")
    fix("S02", status="narrated past")
    fix("S04", lon=None, lat=None, precision="building", position="unplaced: Waterhouse & Co. clock, to verify in Gunn & Hart")
    fix("S05", lon=None, lat=None, certainty="conjectural", position="unplaced: Grand Canal by implication (towards Baggot St Bridge, outside the graph)")
    fix("S06", precision="street (house unknown)")
    fix("S07", precision="district")
    fix("S08", category="Deception/status",
        note="What Corley tells the young woman: that he is out of a job and was in Pim’s, so that she thinks him "
             "‘a bit of class’ [P12]. Joyce does not say how much of it is true.")
    fix("S10", note="Corley’s earlier girl from the South Circular [P25–34], not the young woman of this evening. "
                    "‘On the turf’ is usually read as prostitution (inferred from P34).")
    fix("S11", story_time="“Twenty after”")
    fix("S13", note="The harpist plays “Silent, O Moyle” near the porch of the Kildare Street Club.")
    fix("S14", **dict(zip(("lon", "lat"), _osm(G, "Kildare Street", GREEN))), precision="corner",
        position="OSM junction Kildare St × Stephen's Green")
    # She waits at the corner; the men stand across the road by the Green's chains
    # (N_chains). Corley crosses to her (P69); Lenehan only passes by (P70).
    fix("S15", characters=["Corley", WOMAN], precision="corner",
        note="The young woman waits here; Corley crosses the road to her (P69). Lenehan does not stop: he passes by "
             "to look at her (P70) and walks on to the Shelbourne.")
    fix("S16", status="dialogue: future", story_time="half ten", precision="corner")
    # The KML point sits on the Kildare St corner, 9 m from S14; move to the hotel front.
    shel = _osm(G, GREEN, near=(-6.2557, 53.3389))
    fix("S17", lon=shel[0], lat=shel[1], characters=["Lenehan"], precision="building",
        position="OSM, Stephen's Green North at the hotel front (approx.); footprint to do",
        note="He walks as far as the Shelbourne, halts and waits.")
    # Merrion Square: Lenehan comes back past the Duke's Lawn railings, which face
    # Merrion Square West, so "one side" is most likely the west side.
    msq_w = _osm(G, "Merrion Square West", near=(-6.2516, 53.3391))
    fix("S18", lon=msq_w[0], lat=msq_w[1], characters=["Corley", WOMAN, "Lenehan"], certainty="inferred",
        position="OSM, Merrion Square West (side inferred from P71–72)")
    # The KML point lies inside Leinster Lawn; he walks along its railings on the street.
    duke = _osm(G, "Merrion Square West", near=(rows["S19"]["lon"], rows["S19"]["lat"]))
    fix("S19", lon=duke[0], lat=duke[1], precision="street",
        position="OSM, Merrion Square West beside Leinster (Duke's) Lawn; KML point was inside the lawn")
    fix("S20", precision="street")
    # Refreshment Bar: in the street west of the Rutland Square corner (Great Britain St,
    # now Parnell St), on the way to Capel St. Shop position along the street unknown.
    bar = _osm(G, "Parnell Street", near=(-6.2640, 53.3522))
    fix("S21", lon=bar[0], lat=bar[1], certainty="inferred", precision="street",
        position="OSM, Parnell St (Great Britain St) west of the Rutland Sq corner; shop unknown")
    fix("S26", lon=None, lat=None, position="unplaced: Egan's, look up in Gunn & Hart")
    # "He turned to the left at the City Markets" (P80): the turn is George's St x Exchequer St, at the
    # markets' north-west corner; the KML point was on Dame Court, a lane to the east.
    mk = _osm(G, "South Great George's Street", "Exchequer Street")
    fix("S27", story_time="after a quarter to ten", lon=mk[0], lat=mk[1], precision="corner",
        position="OSM junction South Great George's St x Exchequer St (where he turns left); KML point was on Dame Court")
    # College of Surgeons: the façade on Stephen's Green West, not 150 m further west.
    rcsi = _osm(G, GREEN, near=(-6.2627, 53.3392))
    fix("S28", lon=rcsi[0], lat=rcsi[1], story_time="ten (“on the stroke of ten”)",
        position="OSM, Stephen's Green West (façade); footprint to do")
    corner = _osm(G, "Merrion Row", "Merrion Street Upper")
    fix("S16", lon=corner[0], lat=corner[1], position="OSM junction Merrion Row × Merrion St Upper")
    fix("S29", lon=corner[0], lat=corner[1], precision="corner", story_time="after ten; Lenehan reckons about half an hour of waiting (P81)",
        position="OSM junction Merrion Row × Merrion St Upper",
        note="He stands in the shadow of a lamp; trams stop at the far corner of the square.")
    fix("S30", characters=["Corley", WOMAN, "Lenehan"], precision="street (house unknown)",
        note="Lenehan watches from the other footpath. Here the young woman goes down into the area of the house; "
             "then ‘a woman’ comes out of the hall-door, runs down the front steps to Corley and back up (P83). That she is "
             "the young woman, and that the gold coin at P92 is the money she brought him (probably her employers’), is "
             "implied, not stated, but the story leaves little room for another reading.")

    # Ely Place: two moments (P90 corner, P92 first lamp)
    ely = rows.pop("S31")
    c = _osm(G, "Merrion Row", "Ely Place")
    rows["S31a"] = {**ely, "seq": "31a", "place": "Corner of Ely Place", "lon": c[0], "lat": c[1],
                    "precision": "corner", "position": "OSM junction Merrion Row × Ely Place",
                    "quote": "They had reached the corner of Ely Place.", "note": ""}
    rows["S31b"] = {**ely, "seq": "31b", "place": "First lamp, Ely Place", "para": 92, "precision": "street",
                    "certainty": "inferred", "quote": "Corley halted at the first lamp… A small gold coin shone in the palm.",
                    "note": "Lamp position inferred (~100 m up Ely Place)."}

    # ---- missing stops (NEW rows in the review) -----------------------------
    def new(sid, place, para, status, chars, quote, lonlat, certainty, precision, position, story_time="", note=""):
        rows[sid] = dict(seq="NEW", place=place, para=para, status=status, characters=chars, quote=quote,
                         story_time=story_time, certainty=certainty, precision=precision, category="",
                         lon=lonlat[0] if lonlat else None, lat=lonlat[1] if lonlat else None,
                         position=position, note=note)

    CL = ["Corley", "Lenehan"]
    new("N_club", "Kildare Street Club (porch)", 53, "named building", CL,
        "Not far from the porch of the club a harpist stood in the roadway",
        _osm(G, "Kildare Street", "Nassau Street"), "stated", "building",
        "OSM junction Kildare St × Nassau St (corner building); footprint to do")
    new("N_chains", "Beside the chains, opposite Hume Street", 55, "walked", CL,
        "“There she is!” said Corley.",
        (-6.2559400, 53.3380262), "inferred", "street",
        "Park-side pavement of Stephen's Green East (OSM sidewalk=left on the carriageway), opposite Hume St (spot inferred)",
        note="They crossed the road at the Green (P54), so they stand on the park side, by the chains. "
             "“There she is!” (P55): she is across the road. “Corley had already thrown one leg over the chains when "
             "Lenehan called out” (P63). Here Corley and Lenehan part and agree to meet at "
             "half ten at the corner of Merrion Street (P65–67). Lenehan watches for a few minutes (P70).")
    new("N_tram", "Donnybrook tram (couple board)", 71, "walked", ["Corley", WOMAN, "Lenehan"],
        "he had seen them climbing the stairs of the Donnybrook tram",
        _osm(G, "Merrion Square West", "Merrion Square North"), "conjectural", "street",
        "OSM, north end of Merrion Square West (tram stop position conjectural)",
        note="They board the Donnybrook tram (P71). Where they go and what they do is not narrated; P10 suggests Donnybrook.")
    new("N_round_green", "Round Stephen's Green", 73, "walked", ["Lenehan"],
        "He walked listlessly round Stephen’s Green",
        _osm(G, GREEN, near=(-6.2595, 53.3363)), "stated", "street",
        "OSM, Stephen's Green South (direction round the Green conjectural)")
    new("N_rutland_return", "Corner of Rutland Square (return)", 73, "walked", ["Lenehan"],
        "He turned to the left when he came to the corner of Rutland Square",
        _osm(G, "O'Connell Street Upper", "Parnell Street"), "inferred", "corner",
        "OSM junction Sackville (O'Connell) St × Great Britain (Parnell) St",
        note="Back at the story's start: the main circle closes.")
    new("N_georges_walk", "George's Street (walking up)", 80, "walked", ["Lenehan"],
        "He left his friends at a quarter to ten and went up George’s Street.",
        _osm(G, "South Great George's Street", near=(-6.26446, 53.343199)), "stated", "street",
        "OSM, South Great George's Street nearest the unused Mulliken KML George's Street point",
        story_time="quarter to ten")
    new("N_grafton2", "Grafton Street (2nd time)", 80, "walked", ["Lenehan"],
        "walked on into Grafton Street… he heard many groups and couples bidding one another goodnight",
        _osm(G, "Grafton Street", "Wicklow Street"), "stated", "street", "OSM junction Grafton St × Wicklow St")
    new("N_green_north", "North side of the Green", 80, "walked", ["Lenehan"],
        "He set off briskly along the northern side of the Green",
        _osm(G, "Dawson Street", GREEN), "stated", "street", "OSM junction Dawson St × Stephen's Green North")

    df = pd.DataFrame.from_dict(rows, orient="index")
    df.index.name = "id"
    return df
