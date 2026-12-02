"""Experiment: Lenehan's walk as a progression in time, with plausible trajectories.

Two ideas tested together:
1. Time is encoded by both hue and opacity: pale and transparent at the start of the
   story ([P2]), deep red and fully opaque at the end ([P92]).
2. Where the text gives only the endpoints of a leg, not the streets in between, the
   leg is drawn as a fan of plausible trajectories, computed separately for that leg.
   Where the text names the street walked, the leg is one line.

Routes use named streets only (no park interiors or modern plazas): Lenehan walks
"round" Stephen's Green, not through it.

Run from the project root:
    .venv/bin/python src/experiment_lenehan_fans.py                    # time = progress through his stops
    .venv/bin/python src/experiment_lenehan_fans.py --axis paragraph   # time = paragraph [P2]-[P92]
Output: outputs/experiment_lenehan_fans.html (or ..._paragraph.html)
"""

import argparse
import html
import math
from pathlib import Path

import folium
from branca.element import Element
from shapely.geometry import LineString

from osm_utils import line_to_wgs, load_graph, route, route_fan, street_graph, to_itm
from stops import build_stops
from timeline_map import ORDER, popup_html, story_times, waypoints

OUT = Path("outputs/experiment_lenehan_fans.html")
T_RANGE = [0, 1]  # set in main() from the chosen time axis

LIGHT, DARK = (246, 176, 176), (139, 10, 10)  # Lenehan red, start -> end
ALPHA_START, ALPHA_END = 0.22, 1.0
FAN = dict(k=20, penalty=1.5, max_stretch=1.25, slack_m=150, max_overlap=0.8, min_separation=40)

# (from, to, routing waypoints, mode, what the text says)
# mode "given": the text names the street(s) walked -> one line
# mode "fan":   only the endpoints are given        -> plausible trajectories
LEGS = [
    ("S01", "S11", [], "fan", "Not narrated: Rutland Square → Trinity College"),
    ("S11", "S12", [], "given", "“along the railings of Trinity College… along Nassau Street” [P42, P53]"),
    ("S12", "S13", [], "given", "“then turned into Kildare Street” [P53]"),
    ("S13", "S14", [], "given", "“walked up the street” [P54]"),
    ("S14", "N_chains", [], "fan", "Endpoints only: “crossed the road”… beside the chains, opposite Hume Street [P54–55]"),
    ("N_chains", "S15", ["chains_south"], "given", "“walked rapidly along beside the chains at some distance and crossed the road obliquely”: he passes Hume Street corner [P70]"),
    ("S15", "S17", [], "fan", "Endpoints only: Hume Street corner → “as far as the Shelbourne” [P70–71]"),
    ("S17", "S18", ["merrion_corner"], "given", "“when they turned to the right, he followed them… down one side of Merrion Square” [P71]"),
    ("S18", "N_tram", [], "given", "“kept the pair in view… the Donnybrook tram” [P71]"),
    ("N_tram", "S19", [], "given", "“went back the way he had come… the railings of the Duke’s Lawn” [P71–72]"),
    ("S19", "N_round_green", [], "fan", "Endpoints only: Duke’s Lawn → “round Stephen’s Green” [P72–73]"),
    ("N_round_green", "S20", ["green_harcourt", "grafton_top"], "given", "“round Stephen’s Green and then down Grafton Street” [P73]"),
    ("S20", "N_rutland_return", [], "fan", "Not narrated: Grafton Street → corner of Rutland Square [P73]"),
    ("N_rutland_return", "S21", [], "given", "“turned to the left… the dark quiet street” [P73]"),
    ("S21", "S22", [], "fan", "Endpoints only: Refreshment Bar → “He went into Capel Street” [P79]"),
    ("S22", "S23", [], "fan", "Endpoints only: “walked along towards the City Hall” [P79]; the river crossing is not narrated"),
    ("S23", "S24", [], "given", "“Then he turned into Dame Street” [P79]"),
    ("S24", "N_georges_walk", [], "given", "“went up George’s Street” [P80]"),
    ("N_georges_walk", "S27", [], "given", "“went up George’s Street” [P80]"),
    ("S27", "N_grafton2", [], "fan", "Endpoints only: “turned to the left at the City Markets and walked on into Grafton Street” [P80]"),
    ("N_grafton2", "S28", ["grafton_top"], "given", "“on his way up the street… as far as the clock of the College of Surgeons” [P80]"),
    ("S28", "N_green_north", [], "given", "“along the northern side of the Green” [P80]"),
    ("N_green_north", "S29", [], "given", "“along the northern side of the Green… the corner of Merrion Street” [P80]"),
    ("S29", "S30", [], "given", "“They turned down Baggot Street and he followed them… taking the other footpath” [P83]"),
    ("S30", "S31a", [], "given", "“Corley began to walk swiftly towards Stephen’s Green… Lenehan hurried on” [P83–84]"),
    ("S31a", "S31b", [], "given", "“went up the side street… halted at the first lamp” [P90–92]"),
]


def ramp(t):
    """Story time -> (hex colour, opacity)."""
    lo, hi = T_RANGE
    f = min(max((t - lo) / (hi - lo), 0), 1)
    rgb = [round(a + (b - a) * f) for a, b in zip(LIGHT, DARK)]
    return "#" + "".join(f"{c:02x}" for c in rgb), round(ALPHA_START + (ALPHA_END - ALPHA_START) * f, 3)


def time_features(line, t0, t1, weight, seen):
    """Cut an ITM line into ~10 m pieces coloured by story time. Pieces already drawn
    by another trajectory of the same leg are skipped, so where routes coincide the
    opacity still shows time, not the number of overlapping lines."""
    pts = list(line.segmentize(10).coords)
    total = line.length or 1
    feats, done = [], 0.0
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg == 0:
            continue
        key = (round((x0 + x1) / 4), round((y0 + y1) / 4))  # midpoint on a 2 m grid
        mid = (done + seg / 2) / total
        done += seg
        if key in seen:
            continue
        seen.add(key)
        col, alpha = ramp(t0 + (t1 - t0) * mid)
        coords = [[lon, lat] for lat, lon in line_to_wgs(LineString([(x0, y0), (x1, y1)]))]
        feats.append({"type": "Feature", "properties": {"color": col, "opacity": alpha, "weight": weight},
                      "geometry": {"type": "LineString", "coordinates": coords}})
    return feats


def stop_icon(n, t, shift=0):
    col, alpha = ramp(t)
    r, g, b = (int(col[i:i + 2], 16) for i in (1, 3, 5))
    return folium.DivIcon(icon_size=(22, 22), icon_anchor=(11 - shift, 11), html=(
        f"<div style='width:22px;height:22px;border-radius:50%;border:2px solid #fff;"
        f"box-shadow:0 0 2px rgba(0,0,0,{0.25 + 0.4 * alpha:.2f});background:rgba({r},{g},{b},{max(alpha, 0.45)});"
        f"color:#fff;font:bold 11px/18px system-ui,sans-serif;text-align:center;text-shadow:0 0 2px #000'>{n}</div>"))


def legend(n_fan, n_legs, axis):
    a0 = f"rgba({','.join(map(str, LIGHT))},{ALPHA_START})"
    a1 = f"rgba({','.join(map(str, DARK))},{ALPHA_END})"
    return f"""
<style>
  .tg-legend {{position:fixed;top:10px;left:50px;z-index:1000;max-width:280px;background:rgba(255,255,255,.95);
    padding:8px 10px;border-radius:6px;box-shadow:0 1px 4px rgba(0,0,0,.3);font:12px/1.35 system-ui,sans-serif;color:#222}}
  .tg-legend summary {{font-weight:600;cursor:pointer}}
</style>
<div class="tg-legend"><details open><summary>Experiment: Lenehan’s evening</summary>
  <div style="margin:4px 0 2px;color:#555">Hue and opacity follow {"his progress through the walk (stop 1 → 26)" if axis == "stops" else "story time ([P2] → [P92])"}:</div>
  <div style="height:10px;border-radius:5px;background:linear-gradient(90deg,{a0},{a1})"></div>
  <div style="display:flex;justify-content:space-between;color:#555;font-size:11px">
    <span>Rutland Square, dusk</span><span>Ely Place, the coin</span></div>
  <hr style="border:none;border-top:1px solid #ddd;margin:6px 0">
  <div style="display:flex;gap:6px;align-items:center;margin:3px 0"><svg width="30" height="8"><line x1="0" y1="4" x2="30" y2="4" stroke="#8b0a0a" stroke-width="5"/></svg>
    <span>street named in the text</span></div>
  <div style="display:flex;gap:6px;align-items:center;margin:3px 0"><svg width="30" height="14">
    <path d="M0 7 C10 0 20 0 30 7 M0 7 L30 7 M0 7 C10 14 20 14 30 7" fill="none" stroke="#8b0a0a" stroke-width="2"/></svg>
    <span>only the endpoints given: plausible trajectories, computed per leg ({n_fan} of {n_legs} legs)</span></div>
  <div style="color:#555;font-size:11px;margin-top:4px">Tap a line for the text that fixes or leaves open the route; tap a stop for its quote.</div>
</details></div>
<script>if (window.innerWidth < 600) document.querySelector(".tg-legend details").open = false;</script>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--axis", choices=["stops", "paragraph"], default="stops")
    axis = ap.parse_args().axis
    out = OUT if axis == "stops" else OUT.with_name(OUT.stem + "_paragraph.html")

    G_full = load_graph()
    stops = build_stops(G_full)  # positions are found on the full graph
    G = street_graph(G_full)  # routes use named streets only
    wp = waypoints(G_full)
    if axis == "stops":
        t = {sid: i for i, sid in enumerate(ORDER)}
    else:
        t = story_times(stops)
    T_RANGE[:] = [min(t.values()), max(t.values())]

    def pt(key):
        return wp[key] if key in wp else to_itm(stops.at[key, "lon"], stops.at[key, "lat"])

    m = folium.Map(tiles=None, control_scale=True, zoom_snap=0.25)
    esri = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/{}/MapServer/tile/{{z}}/{{y}}/{{x}}"
    attr = "Tiles © Esri, HERE, Garmin, © OpenStreetMap contributors"
    folium.TileLayer(esri.format("World_Light_Gray_Base"), attr=attr, name="Light grey", max_zoom=20, max_native_zoom=16).add_to(m)
    folium.TileLayer(esri.format("World_Light_Gray_Reference"), attr=attr, name="Street names", overlay=True,
                     max_zoom=20, max_native_zoom=16).add_to(m)
    given_g = folium.FeatureGroup(name="Streets named in the text").add_to(m)
    fan_g = folium.FeatureGroup(name="Plausible trajectories").add_to(m)
    stops_g = folium.FeatureGroup(name="Stops").add_to(m)

    print(f"{'leg':>3}  {'from':16} {'to':16} {'mode':5} routes  lengths (m)")
    for i, (a, b, via, mode, basis) in enumerate(LEGS, start=1):
        pa, pb = pt(a), pt(b)
        if mode == "given":
            lines = [route(G, [pa, *(pt(v) for v in via), pb])]
        else:
            lines = route_fan(G, pa, pb, **FAN)
        seen = set()
        feats = [f for ln in lines for f in time_features(ln, t[a], t[b], 5 if mode == "given" else 2.5, seen)]
        lengths = ", ".join(f"{ln.length:.0f}" for ln in lines)
        tip = (f"<b>Leg {i}: {html.escape(stops.at[a, 'place'])} → {html.escape(stops.at[b, 'place'])}</b><br>"
               f"{html.escape(basis)}<br><span style='color:#555'>"
               + ("one route" if mode == "given" else f"{len(lines)} plausible trajectories") + f" · {lengths} m</span>")
        folium.GeoJson({"type": "FeatureCollection", "features": feats},
                       style_function=lambda f: {**f["properties"], "lineCap": "butt"},
                       tooltip=folium.Tooltip(tip, sticky=True)).add_to(given_g if mode == "given" else fan_g)
        print(f"{i:>3}  {a:16} {b:16} {mode:5} {len(lines):>6}  {lengths}")

    placed = []  # co-located stops (Merrion St corner = Ely Place corner) sit side by side
    for n, sid in enumerate(ORDER, start=1):
        r = stops.loc[sid]
        here = to_itm(r.lon, r.lat)
        shift = 18 * sum(here.distance(q) < 5 for q in placed)
        placed.append(here)
        folium.Marker((r.lat, r.lon), icon=stop_icon(n, t[sid], shift), popup=popup_html(n, r),
                      tooltip=f"{n}. {r.place}").add_to(stops_g)

    n_fan = sum(mode == "fan" for *_, mode, _ in LEGS)
    m.get_root().html.add_child(Element(legend(n_fan, len(LEGS), axis)))
    m.get_root().header.add_child(Element("<title>Lenehan time experiment</title>"))
    folium.LayerControl(collapsed=True).add_to(m)
    walked = stops.loc[ORDER]
    m.fit_bounds([[walked.lat.min(), walked.lon.min()], [walked.lat.max(), walked.lon.max()]], padding=(20, 20))
    out.parent.mkdir(exist_ok=True)
    m.save(out)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
