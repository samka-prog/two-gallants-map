"""Interactive timeline map of the walks in Joyce's "Two Gallants".

Each character's walk is routed on the OSM street graph and coloured along the
story's timeline (paragraph [P2] light -> [P92] dark):
    Lenehan red, Corley brown, the young woman sky blue.
Line styles keep what Joyce narrates apart from what is inferred:
    solid   a narrated walk (the exact streets between stops are the shortest route)
    dashed  an unnarrated stretch, drawn as a fan of plausible routes
    dotted  unseen and off-map (the couple's hour, probably in Donnybrook)
Places that are only mentioned appear as grey ghost circles.

Run from the project root:
    .venv/bin/python src/timeline_map.py
Output: outputs/two_gallants_timeline.html, data/processed/timeline_stops.csv
"""

import html
import math
from dataclasses import dataclass, field
from pathlib import Path

import folium
from branca.element import Element
from shapely.geometry import LineString

from osm_utils import junction, line_to_wgs, load_graph, route, route_fan, to_itm
from stops import GREEN, WOMAN, build_stops

OUT_HTML = Path("outputs/two_gallants_timeline.html")
OUT_CSV = Path("data/processed/timeline_stops.csv")

# light (story start) -> dark (story end)
RAMPS = {
    "Lenehan": ("#f7b8b8", "#8b0a0a"),  # red
    "Corley": ("#e2c49f", "#4a2a0c"),  # brown
    WOMAN: ("#c6eaff", "#2a8dd4"),  # sky blue
}
CHAR_ORDER = ["Lenehan", "Corley", WOMAN]
T_MIN, T_MAX = 2, 93
CHAPTERS = ["1 · The Two Gallants", "2 · Lenehan Alone", "3 · The Coin"]
GHOST = "#8a8a8a"

L, C, W = "Lenehan", "Corley", WOMAN

# Walked stops in story order. Numbers on the map follow this list.
ORDER = ["S01", "S11", "S12", "S13", "S14", "N_chains", "S15", "S17", "S18", "N_tram",
         "S19", "N_round_green", "S20", "N_rutland_return", "S21", "S22", "S23", "S24",
         "N_georges_walk", "S27", "N_grafton2", "S28", "N_green_north", "S29",
         "S30", "S31a", "S31b"]


@dataclass
class Leg:
    a: str  # stop id
    b: str  # stop id
    chars: list
    chapter: int
    kind: str = "walked"  # walked | unnarrated | offmap
    via: list = field(default_factory=list)  # routing points: waypoint or stop keys, optionally "key@side"
    t0: float = None  # override the story time at a (the leg starts later than the stop, e.g. after waiting)
    t1: float = None  # override the story time at b
    offset: dict = field(default_factory=dict)  # metres, per character (folium map only)
    label: str = ""
    at_a: str = None  # pedestrian start point if not the stop's own pavement, e.g. "S30@N"
    at_b: str = None  # pedestrian end point, likewise
    story: dict = field(default_factory=dict)  # {hop index: (quote [Pn], what is crossed)}: Joyce says how they crossed; drawn straight


# Pavement sides that the text fixes, or that follow from it (pedestrian map, src/walking.py).
# A stop snaps to the pavement on this side of its point; "park" = the side facing the park.
PAVEMENT = {
    "S11": "W",  # "along the railings of Trinity College" [P42]: the pavement outside the front railings (the stop point is inside Front Square)
    "S12": "N",  # they walk along Nassau Street [P53]; Trinity's railings (P42) are on its north side, so the north pavement is inferred
    "S13": "E",  # the harpist near the porch of the Kildare Street Club, at the north-east corner (side inferred; check Gunn & Hart)
    "S14": "NE",  # they reach the Green at the end of Kildare Street (east pavement, as S13), then cross the road [P54]
    # N_chains: its point is already on the park-side pavement of the Green's east side, by the chains [P63, P70]
    "S15": "E",  # she stands on the curbstone at the corner of Hume Street [P56]
    "S17": "N",  # the hotel front [P71]
    "S19": "W",  # his hand runs along the railings of the Duke's Lawn [P72]
    "N_round_green": "park",  # "round Stephen's Green" [P73]: park-side pavement (conjectural)
    "S23": "S",  # City Hall stands on the south side of Dame Street / Cork Hill [P79]
    "S24": "S",  # George's Street joins Dame Street from the south [P79]
    "S28": "W",  # the front of the College of Surgeons [P80]
    "S29": "NW",  # his lamp at the corner of Merrion Street, north of Merrion Row; he arrives from the west [P80]
    "S30": "S",  # the house: south side of Baggot Street (inferred: Corley later swerves left into Ely Place without crossing)
    "S31a": "SE",  # corner of Ely Place, south of Merrion Row: walking west from Baggot St they reach its east corner [P90]
    "S31b": "E",  # up Ely Place on Corley's side (inferred) [P90-92]
}

LEGS = [
    # 1 · The Two Gallants
    Leg("S01", "S11", [L, C], 0, "unnarrated", label="Rutland Square → Trinity: not narrated"),
    Leg("S11", "S12", [L, C], 0, label="“As they passed along the railings of Trinity College” [P42]"),
    Leg("S12", "S13", [L, C], 0, label="“They walked along Nassau Street and then turned into Kildare Street” [P53]"),
    Leg("S13", "S14", [L, C], 0, label="“walked up the street… the mournful music following them” [P54]"),
    Leg("S14", "N_chains", [L, C], 0, via=["S14@S"], story={0: ("When they reached Stephen’s Green they crossed the road [P54]", "the road to the park side")},
        label="“they crossed the road”, then along the park side, beside the chains"),
    Leg("N_chains", "S15", [C], 0, t0=69, t1=69.5, story={0: ("He sauntered across the road [P69]", "the road to the corner of Hume Street")},
        label="“He sauntered across the road” to the young woman"),
    Leg("N_chains", "S15", [L], 0, via=["chains_south"], t0=70, t1=70.5,
        story={1: ("Then he walked rapidly along beside the chains at some distance and crossed the road obliquely [P70]",
                   "the road obliquely, towards the corner of Hume Street")},
        label="“walked rapidly along beside the chains at some distance and crossed the road obliquely”: he passes by her"),
    Leg("S15", "S17", [L], 0, t0=70.5, label="Lenehan walks on as far as the Shelbourne [P71]"),
    # P71: Lenehan at the Shelbourne "saw them coming towards him and, when they turned to the right, he followed":
    # they come north up the Green's east side and turn right into Merrion Row before reaching him
    Leg("S15", "S18", [C, W], 0, t0=70.5, via=["green_merrion_row@SE"],
        label="they come towards Lenehan, then “turned to the right” [P71] (the turn into Merrion Row, short of the Shelbourne, is inferred)"),
    Leg("S17", "S18", [L], 0, via=["green_merrion_row@N"],
        label="Lenehan follows them, timing his pace to theirs [P71]"),
    Leg("S18", "N_tram", [L, C, W], 0),
    # 2 · Lenehan Alone
    Leg("N_tram", "S29", [C, W], 1, "offmap", via=["S07"], t1=82,
        label="Unseen: the couple board the Donnybrook tram [P71]; where they go and what they do is not narrated (P10 suggests Donnybrook)"),
    Leg("N_tram", "S19", [L], 1, label="“went back the way he had come” [P71]"),
    Leg("S19", "N_round_green", [L], 1, via=["merrion_corner@NW", "green_merrion_row@SE", "green_leeson@park"],
        label="“He walked listlessly round Stephen’s Green” [P73] (direction round the Green conjectural)"),
    Leg("N_round_green", "S20", [L], 1, via=["green_harcourt@park", "grafton_top"], label="“down Grafton Street” [P73]"),
    Leg("S20", "N_rutland_return", [L], 1, "unnarrated", label="Grafton St → Rutland Square: not narrated"),
    Leg("N_rutland_return", "S21", [L], 1, label="“turned to the left… the dark quiet street” [P73]"),
    Leg("S21", "S22", [L], 1, via=["parnell_capel"]),
    Leg("S22", "S23", [L], 1, "unnarrated", label="Capel St → City Hall: the river crossing is not narrated"),
    Leg("S23", "S24", [L], 1, label="“Then he turned into Dame Street” [P79]"),
    Leg("S24", "N_georges_walk", [L], 1),
    Leg("N_georges_walk", "S27", [L], 1),
    Leg("S27", "N_grafton2", [L], 1, label="“turned to the left at the City Markets” [P80]"),
    Leg("N_grafton2", "S28", [L], 1, via=["grafton_top"]),
    Leg("S28", "N_green_north", [L], 1),
    Leg("N_green_north", "S29", [L], 1, label="“hurrying for fear Corley should return too soon” [P80]"),
    # 3 · The Coin
    Leg("S29", "S30", [C, W], 2, at_a="S29@S", label="“They turned down Baggot Street” [P83]"),
    Leg("S29", "S30", [L], 2, at_b="S30@N", offset={L: 14},
        label="“he followed them at once, taking the other footpath” [P83]"),
    Leg("S30", "S31a", [C], 2, label="“Corley began to walk swiftly towards Stephen’s Green” [P83]"),
    Leg("S30", "S31a", [L], 2, at_a="S30@N", via=["baggot_run@N", "baggot_run2@S"],
        story={1: ("he ran eagerly across the road [P84]", "Baggot Street")},
        label="Lenehan hurries on in the same direction, then runs across the road to Corley [P84]"),
    Leg("S31a", "S31b", [L, C], 2, label="“Corley swerved to the left and went up the side street” [P90]"),
]


def waypoints(G):
    """Routing-only points that keep a route on the streets the text names."""
    return {
        "merrion_corner": junction(G, "Merrion Row", "Merrion Street Upper"),
        "green_leeson": junction(G, GREEN, "Leeson Street Lower"),
        "green_harcourt": junction(G, GREEN, "Harcourt Street"),
        "grafton_top": junction(G, "Grafton Street", GREEN),
        "parnell_capel": junction(G, "Parnell Street", "Capel Street"),
        # "along beside the chains at some distance" (P70): ~60 m south on the park-side pavement; direction inferred
        "chains_south": to_itm(-6.2563341, 53.3375528),
        "green_merrion_row": junction(G, GREEN, "Merrion Row", near=to_itm(-6.2558, 53.3387)),
        # Baggot St between the house and the Ely Place corner: where Lenehan runs across (P84); spot inferred
        "baggot_run": to_itm(-6.253206, 53.338038),
        "baggot_run2": to_itm(-6.253296, 53.338061),
    }


# ---- colour and geometry helpers --------------------------------------------

def _mix(c0, c1, f):
    a = [int(c0[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * f):02x}" for x, y in zip(a, b))


def colour(char, t):
    f = min(max((t - T_MIN) / (T_MAX - T_MIN), 0), 1)
    return _mix(*RAMPS[char], f)


def story_times(stops):
    """Story time for each walked stop: its paragraph, spread out when several
    stops share one paragraph (P73 and P80 cover long walks)."""
    t, by_para = {}, {}
    for sid in ORDER:
        by_para.setdefault(stops.at[sid, "para"], []).append(sid)
    for para, ids in by_para.items():
        for i, sid in enumerate(ids):
            t[sid] = para + i / len(ids)
    return t


def default_offsets(chars):
    """Side-by-side offsets (metres) so characters walking together stay visible."""
    present = [c for c in CHAR_ORDER if c in chars]
    n = len(present)
    return {c: (i - (n - 1) / 2) * 7 for i, c in enumerate(present)}


def gradient_features(line, char, t0, t1, offset, style):
    """Split an ITM line into ~10 m pieces, shift them `offset` m to the left and
    colour each by story time; neighbouring pieces of equal colour are merged."""
    line = line.segmentize(10)
    pts = list(line.coords)
    total = line.length or 1
    feats, run, run_col, run_t, done = [], [], None, None, 0.0
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg == 0:
            continue
        nx, ny = -(y1 - y0) / seg * offset, (x1 - x0) / seg * offset
        mid = (done + seg / 2) / total
        done += seg
        t = t0 + (t1 - t0) * mid
        col = colour(char, t)
        piece = [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny)]
        if col == run_col:
            run.append(piece[1])
        else:
            if run:
                feats.append((run, run_col, run_t))
            run, run_col, run_t = piece, col, t
    if run:
        feats.append((run, run_col, run_t))
    return [{
        "type": "Feature",
        "properties": {**style, "color": col, "t": round(t, 2)},  # t: story time where the piece starts
        "geometry": {"type": "LineString", "coordinates": [[lon, lat] for lat, lon in line_to_wgs(LineString(c))]},
    } for c, col, t in feats]


def add_lines(group, features, tooltip):
    if not features:
        return
    folium.GeoJson(
        {"type": "FeatureCollection", "features": features},
        style_function=lambda f: {k: f["properties"][k] for k in ("color", "weight", "opacity", "dashArray")},
        tooltip=tooltip,
    ).add_to(group)


# ---- markers and popups -----------------------------------------------------

def popup_html(n, row, t=None):
    esc = html.escape
    head = f"{n}. {esc(row.place)}" if n else esc(row.place)
    lines = [f"<b>{head}</b>",
             f"<i>“{esc(row.quote)}”</i> [P{row.para}]",
             f"<span style='color:#555'>{esc(row.status)} · {esc(', '.join(row.characters))}"
             + (f" · {esc(row.story_time)}" if row.story_time else "") + "</span>",
             f"<small>Certainty: <b>{esc(row.certainty)}</b> · precision: {esc(row.precision)}<br>"
             f"Position: {esc(row.position)}</small>"]
    if row.note:
        lines.append(f"<small style='color:#555'>{esc(row.note)}</small>")
    return folium.Popup("<br>".join(lines), max_width=300)


def stop_icon(n, chars, t, shift=0):
    cols = [colour(c, t) for c in CHAR_ORDER if c in chars]
    stops = ", ".join(f"{c} {i * 100 / len(cols):.0f}% {(i + 1) * 100 / len(cols):.0f}%" for i, c in enumerate(cols))
    return folium.DivIcon(
        icon_size=(22, 22), icon_anchor=(11 - shift, 11),
        html=(f"<div style='width:22px;height:22px;border-radius:50%;border:2px solid #fff;"
              f"box-shadow:0 0 2px rgba(0,0,0,.6);background:linear-gradient(90deg,{stops});"
              f"color:#fff;font:bold 11px/18px system-ui,sans-serif;text-align:center;"
              f"text-shadow:0 0 2px #000'>{n}</div>"),
    )


def legend_html(unplaced):
    def bar(char):
        return (f"<div style='display:flex;align-items:center;gap:6px;margin:2px 0'>"
                f"<span style='flex:0 0 78px'>{char}</span>"
                f"<span style='flex:1;height:8px;border-radius:4px;background:linear-gradient(90deg,{RAMPS[char][0]},{RAMPS[char][1]})'></span></div>")

    def key(svg, text):
        return f"<div style='display:flex;align-items:center;gap:6px;margin:3px 0'>{svg}<span>{text}</span></div>"

    def line(dash):
        return (f"<svg width='30' height='8'><line x1='0' y1='4' x2='30' y2='4' stroke='#555' stroke-width='3' "
                f"stroke-dasharray='{dash}'/></svg>")

    ghost = f"<svg width='30' height='14'><circle cx='15' cy='7' r='5' fill='none' stroke='{GHOST}' stroke-dasharray='2 2' stroke-width='2'/></svg>"
    missing = "".join(f"<li>{html.escape(p)} [P{para}]</li>" for p, para in unplaced)
    return f"""
<style>
  .tg-legend {{position:fixed;top:10px;left:50px;z-index:1000;max-width:270px;background:rgba(255,255,255,.95);
    padding:8px 10px;border-radius:6px;box-shadow:0 1px 4px rgba(0,0,0,.3);font:12px/1.35 system-ui,sans-serif;color:#222}}
  .tg-legend summary {{font-weight:600;cursor:pointer}}
  .tg-legend ul {{margin:2px 0 0 16px;padding:0}}
  @media (max-width:480px) {{ .tg-legend {{left:10px;right:60px;max-width:none;top:auto;bottom:20px}} }}
</style>
<div class="tg-legend"><details open><summary>“Two Gallants”: walks on the timeline</summary>
  <div style="margin-top:4px;color:#555">Colour darkens with story time, [P2] → [P92]:</div>
  {bar("Lenehan")}{bar("Corley")}{bar(WOMAN)}
  <div style="color:#555;font-size:11px">“Twenty after” P42 · quarter to ten P80 · ten P80 · ~half ten P81</div>
  <hr style="border:none;border-top:1px solid #ddd;margin:6px 0">
  {key(line("0"), "narrated walk (streets between stops inferred)")}
  {key(line("8 6"), "not narrated: fan of plausible routes")}
  {key(line("2 6"), "unseen, off-map")}
  {key("<span style='display:inline-block;width:30px;text-align:center'><b>7</b></span>", "stop, in story order (tap for the text)")}
  {key(ghost, "place only mentioned")}
  <div style="margin-top:6px"><b>Not yet placed:</b><ul>{missing}</ul></div>
</details></div>
<script>if (window.innerWidth < 600) document.querySelector(".tg-legend details").open = false;</script>"""


# ---- main -------------------------------------------------------------------

def main():
    G = load_graph()
    stops = build_stops(G)
    t = story_times(stops)
    wp = waypoints(G)

    def pt(key):
        key = key.split("@")[0]  # pavement side: pedestrian map only
        if key in wp:
            return wp[key]
        r = stops.loc[key]
        return to_itm(r.lon, r.lat)

    m = folium.Map(tiles=None, control_scale=True, zoom_snap=0.25)
    esri = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/{}/MapServer/tile/{{z}}/{{y}}/{{x}}"
    attr = "Tiles © Esri, HERE, Garmin, © OpenStreetMap contributors"
    folium.TileLayer(esri.format("World_Light_Gray_Base"), attr=attr, name="Light grey", max_zoom=20, max_native_zoom=16).add_to(m)
    folium.TileLayer(esri.format("World_Light_Gray_Reference"), attr=attr, name="Street names", overlay=True,
                     max_zoom=20, max_native_zoom=16).add_to(m)
    groups = [folium.FeatureGroup(name=name).add_to(m) for name in CHAPTERS]
    ghosts = folium.FeatureGroup(name="Places only mentioned").add_to(m)

    for leg in LEGS:
        a, b = pt(leg.a), pt(leg.b)
        t0 = leg.t0 if leg.t0 is not None else t[leg.a]
        t1 = leg.t1 if leg.t1 is not None else t[leg.b]
        offs = {**default_offsets(leg.chars), **leg.offset}
        if leg.kind == "walked":
            lines, style = [route(G, [a, *(pt(v) for v in leg.via), b])], {"weight": 4, "opacity": 0.9, "dashArray": None}
        elif leg.kind == "unnarrated":
            lines, style = route_fan(G, a, b), {"weight": 3, "opacity": 0.6, "dashArray": "8 6"}
        else:  # offmap: straight, through the unseen place
            lines, style = [LineString([a, *(pt(v) for v in leg.via), b])], {"weight": 3, "opacity": 0.6, "dashArray": "2 6"}
        tip = leg.label or f"{stops.at[leg.a, 'place']} → {stops.at[leg.b, 'place']}"
        if leg.kind == "unnarrated":
            tip += f" ({len(lines)} plausible routes)"
        for char in leg.chars:
            feats = [f for ln in lines for f in gradient_features(ln, char, t0, t1, offs[char], style)]
            add_lines(groups[leg.chapter], feats, f"{char}: {tip}")

    chapter_of = {}
    for leg in LEGS:
        chapter_of.setdefault(leg.a, leg.chapter)
        chapter_of.setdefault(leg.b, leg.chapter)
    placed = []  # stops at the same spot (e.g. Merrion St corner = Ely Place corner) sit side by side
    for n, sid in enumerate(ORDER, start=1):
        r = stops.loc[sid]
        here = to_itm(r.lon, r.lat)
        shift = 18 * sum(here.distance(p) < 5 for p in placed)
        placed.append(here)
        folium.Marker((r.lat, r.lon), icon=stop_icon(n, r.characters, t[sid], shift),
                      popup=popup_html(n, r), tooltip=f"{n}. {r.place}").add_to(groups[chapter_of[sid]])

    unplaced = []
    for sid, r in stops.iterrows():
        if sid in ORDER:
            continue
        if r.lon is None or r.lon != r.lon:  # None or NaN
            unplaced.append((r.place, r.para))
            continue
        building = r.status == "named building"
        folium.CircleMarker(
            (r.lat, r.lon), radius=8 if building else 9, color="#444" if building else GHOST, weight=2,
            dash_array=None if building else "3 3", fill=True, fill_opacity=0.15 if building else 0.05,
            popup=popup_html(None, r), tooltip=f"{r.place} ({r.status}, P{r.para})",
        ).add_to(groups[0] if building else ghosts)

    m.get_root().html.add_child(Element(legend_html(unplaced)))
    folium.LayerControl(collapsed=True).add_to(m)
    walked = stops.loc[ORDER]
    m.fit_bounds([[walked.lat.min(), walked.lon.min()], [walked.lat.max(), walked.lon.max()]], padding=(20, 20))
    m.get_root().header.add_child(Element("<title>Two Gallants timeline</title>"))

    OUT_HTML.parent.mkdir(exist_ok=True)
    m.save(OUT_HTML)
    out = stops.copy()
    out["characters"] = out["characters"].str.join("; ")
    out.insert(1, "story_order", [ORDER.index(i) + 1 if i in ORDER else None for i in out.index])
    out.insert(2, "t", [round(t[i], 2) if i in t else None for i in out.index])
    out.to_csv(OUT_CSV)
    print(f"Saved {OUT_HTML} and {OUT_CSV} ({len(ORDER)} stops, {len(LEGS)} legs, {len(unplaced)} unplaced)")


if __name__ == "__main__":
    main()
