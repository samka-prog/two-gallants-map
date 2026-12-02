"""OpenStreetMap helpers: the street graph, named junctions, routes and route fans.

All geometry here is in Irish Transverse Mercator (EPSG:2157, metres).
Convert to/from WGS84 with `to_itm` / `to_wgs`.

The graph is downloaded once from Overpass and cached in data/cache/ (git-ignored),
so later runs work offline.
"""

from pathlib import Path

import networkx as nx
import osmnx as ox
from pyproj import Transformer
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points

CACHE = Path("data/cache")
GRAPH_PATH = CACHE / "dublin_all.graphml"
# west, south, east, north: Parnell Square to the south side of Stephen's Green
BBOX = (-6.275, 53.330, -6.244, 53.358)
ITM = "EPSG:2157"

_to_itm = Transformer.from_crs("EPSG:4326", ITM, always_xy=True)
_to_wgs = Transformer.from_crs(ITM, "EPSG:4326", always_xy=True)


def to_itm(lon, lat):
    return Point(_to_itm.transform(lon, lat))


def to_wgs(pt):
    return _to_wgs.transform(pt.x, pt.y)


def line_to_wgs(line):
    """LineString in ITM -> list of (lat, lon) for folium."""
    return [(lat, lon) for lon, lat in (_to_wgs.transform(x, y) for x, y in line.coords)]


def load_graph():
    """Street graph of central Dublin, projected to ITM.

    Uses network_type="all", not "walk": in OSM, several main streets (Dame St,
    Nassau St, Merrion St Upper, Ely Place, ...) are tagged so they drop out of the
    walk network, and in 1904 pedestrians walked in the roadway anyway.
    """
    if GRAPH_PATH.exists():
        G = ox.load_graphml(GRAPH_PATH)
    else:
        CACHE.mkdir(parents=True, exist_ok=True)
        ox.settings.cache_folder = str(CACHE)
        G = ox.graph_from_bbox(BBOX, network_type="all", simplify=True)
        ox.save_graphml(G, GRAPH_PATH)
    # "all" keeps car one-way rules; pedestrians walk both ways
    return ox.convert.to_undirected(ox.project_graph(G, to_crs=ITM))


def _names(data):
    n = data.get("name")
    if not n:
        return set()
    return set(n) if isinstance(n, list) else {n}


def _node_pt(G, n):
    return Point(G.nodes[n]["x"], G.nodes[n]["y"])


def _edge_geom(G, u, v, data):
    """Edge geometry oriented from u to v."""
    geom = data.get("geometry") or LineString([_node_pt(G, u), _node_pt(G, v)])
    if Point(geom.coords[0]).distance(_node_pt(G, u)) > Point(geom.coords[-1]).distance(_node_pt(G, u)):
        geom = LineString(list(geom.coords)[::-1])
    return geom


def street_nodes(G, name):
    nodes = {n for u, v, d in G.edges(data=True) if name in _names(d) for n in (u, v)}
    if not nodes:
        raise KeyError(f"No OSM street named {name!r} in the graph")
    return nodes


def junction(G, a, b, near=None):
    """Point where streets `a` and `b` meet. If they meet more than once (e.g. a
    square), pick the junction nearest to `near` (an ITM Point)."""
    shared = street_nodes(G, a) & street_nodes(G, b)
    if not shared:
        raise KeyError(f"{a!r} and {b!r} share no node")
    pts = [_node_pt(G, n) for n in shared]
    if near is not None:
        return min(pts, key=near.distance)
    # split carriageways give a cluster of nodes at one junction: use its centre
    if max(p.distance(q) for p in pts for q in pts) > 40:
        raise ValueError(f"{a!r} x {b!r} meet at {len(pts)} places; pass near=")
    return Point(sum(p.x for p in pts) / len(pts), sum(p.y for p in pts) / len(pts))


def on_street(G, name, near):
    """Nearest point on street `name` to `near` (an ITM Point)."""
    best = None
    for u, v, d in G.edges(data=True):
        if name in _names(d):
            p = nearest_points(_edge_geom(G, u, v, d), near)[0]
            if best is None or p.distance(near) < best.distance(near):
                best = p
    if best is None:
        raise KeyError(f"No OSM street named {name!r}")
    return best


def _nearest_node(G, pt):
    return ox.distance.nearest_nodes(G, pt.x, pt.y)


def _path_line(G, path):
    coords = []
    for u, v in zip(path[:-1], path[1:]):
        data = min(G[u][v].values(), key=lambda d: d["length"])
        seg = list(_edge_geom(G, u, v, data).coords)
        coords.extend(seg if not coords else seg[1:])
    return coords


def route(G, points):
    """Shortest walking line through a sequence of ITM points (stops and waypoints)."""
    coords = [(points[0].x, points[0].y)]
    for a, b in zip(points[:-1], points[1:]):
        path = nx.shortest_path(G, _nearest_node(G, a), _nearest_node(G, b), weight="length")
        coords += _path_line(G, path) if len(path) > 1 else [(G.nodes[path[0]]["x"], G.nodes[path[0]]["y"])]
        coords.append((b.x, b.y))
    return LineString(coords)


def route_fan(G, a, b, k=6, penalty=2.0, max_stretch=1.2, max_overlap=0.75, slack_m=0, min_separation=0):
    """A fan of plausible routes from `a` to `b` (ITM points).

    Iterative penalty method (cf. Liu et al., VAST 2011, route diversity): find the
    shortest path, make its edges `penalty` times more expensive, repeat. Keep a
    path if it is at most `max_stretch` x the shortest length and shares at most
    `max_overlap` of its length with every path already kept.
    `slack_m` lets short legs detour at least that many metres; `min_separation`
    (metres, Hausdorff distance) drops near-copies such as parallel carriageways.
    Returns a list of LineStrings, the shortest first.
    """
    s, t = _nearest_node(G, a), _nearest_node(G, b)
    if s == t:
        return [LineString([a, b])]
    pen = {}

    def weight(u, v, d):
        return min(e["length"] for e in d.values()) * pen.get((u, v), 1.0)

    def edges_len(path):
        return {(u, v): min(e["length"] for e in G[u][v].values()) for u, v in zip(path[:-1], path[1:])}

    kept, kept_edges, shortest = [], [], None
    for _ in range(k):
        path = nx.shortest_path(G, s, t, weight=weight)
        el = edges_len(path)
        length = sum(el.values())
        shortest = shortest or length
        undirected = {frozenset(e) for e in el}
        line = LineString([(a.x, a.y), *_path_line(G, path), (b.x, b.y)])
        ok = length <= max(max_stretch * shortest, shortest + slack_m) and all(
            sum(l for e, l in el.items() if frozenset(e) in other) / length <= max_overlap
            for other in kept_edges
        ) and all(line.hausdorff_distance(other) >= min_separation for other in kept)
        if ok:
            kept.append(line)
            kept_edges.append(undirected)
        for u, v in el:
            pen[(u, v)] = pen.get((u, v), 1.0) * penalty
            pen[(v, u)] = pen.get((v, u), 1.0) * penalty
    return kept


MINOR = {"footway", "path", "steps", "cycleway", "track", "service", "corridor", "bridleway", "elevator"}


def street_graph(G):
    """Named streets only: drop unnamed footways, paths and service roads (park paths,
    modern sidewalks and plazas) but keep named ones such as the Ha'penny Bridge.
    Returns the largest connected part."""
    def minor(d):
        hw = d.get("highway")
        hw = set(hw) if isinstance(hw, list) else {hw}
        return hw <= MINOR and not d.get("name")

    H = G.edge_subgraph([(u, v, k) for u, v, k, d in G.edges(keys=True, data=True) if not minor(d)]).copy()
    return H.subgraph(max(nx.connected_components(H), key=len)).copy()
