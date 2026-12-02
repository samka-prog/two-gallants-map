"""Export the Two Gallants walks for the MapLibre web map (web/index.html).

Reuses the itinerary (LEGS), routing and colour ramps of timeline_map.py and
writes everything the page needs into one script, web/data.js
(window.TG = {...}), so the page also opens straight from disk.

Run from the project root:
    .venv/bin/python src/export_web.py
"""

import json
from pathlib import Path

import pandas as pd
from shapely.geometry import LineString, mapping
from shapely.ops import transform

from osm_utils import _to_wgs, load_graph, street_graph, to_itm, to_wgs
from stops import build_stops
from timeline_map import (CHAPTERS, CHAR_ORDER, LEGS, ORDER, PAVEMENT, RAMPS, colour, default_offsets,
                          gradient_features, story_times, waypoints)
from walking import Walker, _join, fan_routes, violin

OUT = Path("web/data.js")
READINGS = Path("data/processed/readings.csv")
WALK_KMH = 4.5

# Motifs, version 1: light (lamps, moon, coin) and sound (the harp).
# Every motif carries its paragraph and what the text states, so the page never
# claims more than Joyce does.
MOTIF_TEXT = {
    "evening": ("The grey warm evening of August had descended upon the city… Like illumined pearls the lamps "
                "shone from the summits of their tall poles", 1),
    "moon": ("the large faint moon circled with a double halo", 16),
    "moon_veiled": ("the pale disc of the moon, now nearly veiled", 31),
    "harp": ("One hand played in the bass the melody of “Silent, O Moyle,” while the other hand careered in "
             "the treble after each group of notes.", 53),
    "silence": ("The two young men walked up the street without speaking, the mournful music following them. "
                "When they reached Stephen’s Green they crossed the road. Here the noise of trams, the lights "
                "and the crowd released them from their silence.", 54),
    "harp_echo": ("The air which the harpist had played began to control his movements.", 72),
    "lamp_shadow": ("he took his stand in the shadow of a lamp and brought out one of the cigarettes which he "
                    "had reserved and lit it", 80),
    "coin": ("Corley halted at the first lamp and stared grimly before him. Then with a grave gesture he "
             "extended a hand towards the light and, smiling, opened it slowly to the gaze of his disciple. "
             "A small gold coin shone in the palm.", 92),
}


def feature(geom, **props):
    return {"type": "Feature", "properties": props, "geometry": geom}


def point(lon, lat):
    return {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]}


def sample(line, step=22):
    """Points every `step` m along an ITM line, with d = fraction from the start."""
    n = max(int(line.length // step), 1)
    out = []
    for i in range(n + 1):
        lon, lat = to_wgs(line.interpolate(i / n, normalized=True))
        out.append((lon, lat, i / n))
    return out


def main():
    G = load_graph()
    stops = build_stops(G)
    t = story_times(stops)
    wp = waypoints(G)
    walker = Walker()  # pavements and crossings
    G_street = street_graph(G)  # named streets, for the fans of plausible routes

    def base(key):
        key = key.split("@")[0]
        if key in wp:
            return wp[key]
        r = stops.loc[key]
        return to_itm(r.lon, r.lat)

    def node(spec):
        """Walking-graph node for "key" or "key@side"; a stop defaults to its PAVEMENT side."""
        key, _, side = spec.partition("@")
        side = side or PAVEMENT.get(key)
        name = f"{key}@{side}" if side else key
        walker.insert(name, base(key), side or None)
        return name

    def ped(spec):
        return walker._pt(node(spec))

    def wgs(geom):
        return transform(_to_wgs.transform, geom)

    def street_names(line):
        names = []
        for i in range(0, int(line.length) + 1, 20):
            r = walker.nearest_road(line.interpolate(i), 20, skip_pedestrian=False)
            if r and (not names or names[-1] != r[1]):
                names.append(r[1])
        return names

    # ---- routes: pavements and crossings where narrated, violins where not --------
    routes, violins, crossings, legs_out = [], [], [], []
    chapter_len, leg_lines = [0.0] * len(CHAPTERS), {}
    for i, leg in enumerate(LEGS):
        t0 = leg.t0 if leg.t0 is not None else t[leg.a]
        t1 = leg.t1 if leg.t1 is not None else t[leg.b]
        label = leg.label or f"{stops.at[leg.a, 'place']} → {stops.at[leg.b, 'place']}"
        rec = {"i": i, "a": leg.a, "b": leg.b, "chars": leg.chars, "kind": leg.kind, "label": label}
        side_by_side = {c: o * 0.35 for c, o in default_offsets(leg.chars).items()}  # ~2.5 m apart on a pavement
        if leg.kind == "walked":
            nodes = [node(leg.at_a or leg.a), *(node(v) for v in leg.via), node(leg.at_b or leg.b)]
            hops = walker.leg(nodes, leg.story)
            line = _join([h.line for h in hops])
            lines, offs = [line], side_by_side
            steps, xings = walker.steps(hops)
            rec.update(steps=steps, m=round(line.length))
            for x in xings:
                f = line.project(x["point"]) / (line.length or 1)
                crossings.append(feature(mapping(wgs(x["point"])), kind=x["kind"], label=x["label"], leg=i,
                                         chapter=leg.chapter, chars=leg.chars, t=round(t0 + (t1 - t0) * f, 2)))
        elif leg.kind == "unnarrated":
            a, b = ped(leg.at_a or leg.a), ped(leg.at_b or leg.b)
            lines, offs = fan_routes(G_street, a, b), {c: 0 for c in leg.chars}
            shape = violin(lines)
            mid_t = (t0 + t1) / 2
            violins.append(feature(mapping(wgs(shape)), leg=i, chapter=leg.chapter, chars=leg.chars,
                                   color=colour(leg.chars[0], mid_t), t=round(t0, 2), n=len(lines),
                                   label=label))
            rec.update(n=len(lines), m=[round(ln.length) for ln in lines], streets=street_names(lines[0]))
        else:  # offmap: straight, through the unseen place
            lines = [LineString([ped(leg.at_a or leg.a), *(base(v) for v in leg.via), ped(leg.at_b or leg.b)])]
            offs = default_offsets(leg.chars)
        leg_lines.setdefault((leg.a, leg.b), lines)
        legs_out.append(rec)
        if "Lenehan" in leg.chars and leg.kind != "offmap":
            chapter_len[leg.chapter] += min(ln.length for ln in lines)
        for char in leg.chars:
            for k, ln in enumerate(lines):
                for f in gradient_features(ln, char, t0, t1, offs[char], {}):
                    f["properties"].update(char=char, chapter=leg.chapter, kind=leg.kind, leg=i, fan=k,
                                           label=label)
                    routes.append(f)

    # ---- stops --------------------------------------------------------------
    chapter_of = {}
    for leg in LEGS:
        chapter_of.setdefault(leg.a, leg.chapter)
        chapter_of.setdefault(leg.b, leg.chapter)

    def props(sid, r):
        return {
            "id": sid, "place": r.place, "quote": r.quote or "", "para": int(r.para),
            "status": r.status, "characters": list(r.characters), "certainty": r.certainty,
            "precision": r.precision, "story_time": r.story_time or "", "position": r.position or "",
            "note": r.note or "",
        }

    walked = []
    for n, sid in enumerate(ORDER, start=1):
        r = stops.loc[sid]
        cols = [colour(c, t[sid]) for c in CHAR_ORDER if c in r.characters]
        lon, lat = to_wgs(ped(sid))  # drawn where a walker stands: on the pavement
        walked.append(feature(point(lon, lat), n=n, pavement=PAVEMENT.get(sid, ""), t=round(t[sid], 2), chapter=chapter_of[sid],
                              colors=cols, **props(sid, r)))
    ghosts = []
    for sid, r in stops.iterrows():
        if sid in ORDER or r.lon is None or r.lon != r.lon:
            continue
        ghosts.append(feature(point(r.lon, r.lat), building=r.status == "named building", **props(sid, r)))
    unplaced = [{"place": r.place, "para": int(r.para)} for sid, r in stops.iterrows()
                if sid not in ORDER and (r.lon is None or r.lon != r.lon)]

    # ---- motifs -------------------------------------------------------------
    def at(sid):
        return point(*to_wgs(ped(sid)))

    def text(key, sid):
        """Motif text, shown on the map from the moment the walk reaches stop `sid`."""
        q, p = MOTIF_TEXT[key]
        return {"key": key, "quote": q, "para": p, "stop": sid, "t": round(t[sid], 2)}

    motifs = [
        feature(at("S13"), kind="harp", **text("harp", "S13")),
        feature(at("S29"), kind="lamp", shadow=True, **text("lamp_shadow", "S29")),
        feature(at("S31b"), kind="lamp", shadow=False, **text("coin", "S31b")),
        feature(at("S31b"), kind="coin", **text("coin", "S31b")),
    ]
    # sound: rings along the silent walk up Kildare Street to the Green (P53-54),
    # and a faint echo where the air "began to control his movements" (P72)
    sound = []
    for (a, b), key, t0, t1, strength in [(("S13", "S14"), "silence", 53.5, 55, 1.0),
                                          (("N_tram", "S19"), "harp_echo", 71.6, 73, 0.45)]:
        for lon, lat, d in sample(leg_lines[(a, b)][0]):
            sound.append(feature(point(lon, lat), d=round(d, 3), t0=t0, t1=t1, strength=strength, key=key))

    # ---- readings (critics, shown collapsed in the stop card) ---------------
    readings = {}
    if READINGS.exists():
        for r in pd.read_csv(READINGS).fillna("").itertuples():
            readings.setdefault(r.stop_id, []).append(
                {"theme": r.theme, "claim": r.claim, "critic": r.critic, "url": r.source_url,
                 "checked": r.checked})

    data = {
        "chapters": [{"name": name, "km": round(km / 1000, 2), "minutes": round(km / 1000 / WALK_KMH * 60)}
                     for name, km in zip(CHAPTERS, chapter_len)],
        "ramps": RAMPS,
        "tRange": [1, 92],
        "clocks": [{"t": 42, "label": "The clock by Trinity College railings: “Twenty after” [P43]"},
                   {"t": 65, "label": "“Half ten”: Corley and Lenehan agree to meet at the corner of Merrion Street"},
                   {"t": 80, "label": "College of Surgeons: the stroke of ten"},
                   {"t": 92, "label": "the coin"}],
        "text": {k: {"key": k, "quote": q, "para": p} for k, (q, p) in MOTIF_TEXT.items()},
        "routes": {"type": "FeatureCollection", "features": routes},
        "stops": {"type": "FeatureCollection", "features": walked},
        "ghosts": {"type": "FeatureCollection", "features": ghosts},
        "motifs": {"type": "FeatureCollection", "features": motifs},
        "sound": {"type": "FeatureCollection", "features": sound},
        "violins": {"type": "FeatureCollection", "features": violins},
        "crossings": {"type": "FeatureCollection", "features": crossings},
        "legs": legs_out,
        "readings": readings,
        "unplaced": unplaced,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("// Generated by src/export_web.py; do not edit by hand.\nwindow.TG = "
                   + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"Saved {OUT}: {len(routes)} route pieces, {len(violins)} violins, {len(crossings)} crossings, "
          f"{len(walked)} stops, {len(ghosts)} ghosts, "
          f"{len(sound)} sound points, readings for {len(readings)} stops; "
          + ", ".join(f"{c['name']} {c['km']} km" for c in data["chapters"]))


if __name__ == "__main__":
    main()
