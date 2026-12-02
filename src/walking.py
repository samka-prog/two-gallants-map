"""Pedestrian precision for the tourist map: pavements, crossings, turn-by-turn steps,
and the violin of plausible routes. All geometry in ITM (EPSG:2157, metres).

- Walking graph: OSM with pavements (footway=sidewalk) and crossings (footway=crossing,
  with their type: lights, zebra, marked, unmarked). Where a road's pavements are mapped
  as separate ways (sidewalk=separate) the carriageway is a last resort, so routes keep
  to a pavement and cross at crossings. Paths inside parks and college grounds are
  avoided: the walks go round the Green, not through it.
- Pavements that OSM records only as a tag on the road (sidewalk=left|right|both) are
  built as real lines, offset from the carriageway by half its width, joined round the
  corners. Going from one side of such a road to the other at a junction is a crossing.
- Points: every stop or waypoint snaps onto a pavement, on a given side of the street
  when the text fixes it ("key@side", side = N/NE/E/.../NW or "park").
- A leg is a chain of hops between points. A hop is routed on the graph, or drawn
  straight where Joyce says how they crossed ("crossed the road obliquely").
- Steps: turn-by-turn directions for a leg (street, pavement side, turns, crossings).
- Violin: the area covered by the fan of plausible routes between two stated places,
  narrow where the routes agree, wide where they spread.

Today's crossings are modern: the steps say where Joyce's characters cross and, when
that is not at a crossing, where the nearest safe crossing is today.
"""

import math
from dataclasses import dataclass, field
from itertools import combinations

import geopandas as gpd
import networkx as nx
import osmnx as ox
import shapely
from shapely.geometry import LineString, MultiPoint, Point
from shapely.ops import nearest_points, substring, unary_union
from shapely.strtree import STRtree

from osm_utils import CACHE, ITM, route_fan, street_graph, to_itm

PED_PATH = CACHE / "dublin_ped.graphml"  # OSM "all" network with footway/sidewalk/crossing tags
PARKS_PATH = CACHE / "dublin_parks.geojson"  # leisure=park, amenity=university|college

# Fan settings, as in experiment_lenehan_fans.py: up to 20 routes, at most 25 % (or 150 m)
# longer than the shortest, and at least 40 m apart (Hausdorff) so parallel
# carriageways do not count as different routes.
FAN = dict(k=20, penalty=1.5, max_stretch=1.25, slack_m=150, max_overlap=0.8, min_separation=40)

ROADS = {"trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
         "primary_link", "secondary_link", "tertiary_link", "service"}
FOOT = {"footway", "pedestrian", "path", "steps", "track"}
SIDES = {"N": 0, "NE": 45, "E": 90, "SE": 135, "S": 180, "SW": 225, "W": 270, "NW": 315}
COMPASS = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]
RANK = ["at the lights", "at the zebra crossing", "at the marked crossing", "(no marked crossing)", ""]


def _stronger(a, b):
    return min(a or "", b or "", key=lambda h: RANK.index(h) if h in RANK else len(RANK))


CROSSING_TEXT = {
    "traffic_signals": "at the lights", "pelican": "at the lights", "zebra": "at the zebra crossing",
    "marked": "at the marked crossing", "uncontrolled": "at the marked crossing",
    "unmarked": "(no marked crossing)", "informal": "(no marked crossing)",
}


def _set(d, key):
    v = d.get(key)
    if v is None:
        return set()
    return set(v) if isinstance(v, list) else {v}


def _name(d):
    n = d.get("name")
    return (n[0] if isinstance(n, list) else n) or ""


def bearing(p, q):
    return math.degrees(math.atan2(q.x - p.x, q.y - p.y)) % 360


def compass(b):
    return COMPASS[round(b / 45) % 8]


def turn_angle(b0, b1):
    return (b1 - b0 + 180) % 360 - 180  # + right, - left


def metres(m):
    return f"{round(m / 5) * 5:.0f} m" if m < 100 else f"{round(m / 10) * 10:.0f} m"


def _end_bearing(line, start, d=15):
    """Bearing of the first (start=True) or last d metres of a line."""
    L = line.length
    if L == 0:
        return 0.0
    if start:
        return bearing(line.interpolate(0), line.interpolate(min(d, L)))
    return bearing(line.interpolate(max(L - d, 0)), line.interpolate(L))


def _join(lines):
    coords = []
    for ln in lines:
        c = list(ln.coords)
        coords.extend(c if not coords else c[1:] if Point(c[0]).distance(Point(coords[-1])) < 0.5 else c)
    return LineString(coords) if len(coords) > 1 else LineString(coords * 2)


@dataclass
class Hop:
    line: LineString
    path: list = None  # graph nodes, if routed
    story: str = ""  # quote, if Joyce states this crossing (straight hop)


@dataclass
class Piece:
    kind: str  # walk | cross | story
    line: LineString
    street: str = ""
    side: str = ""  # left | right (pavement side, for walk pieces beside a road)
    how: str = ""  # crossing type text
    story: str = ""


class Walker:
    def __init__(self):
        G = ox.project_graph(ox.load_graphml(PED_PATH), to_crs=ITM)
        tagged = self._tagged_pavements(G)  # read from the directed graph, where the way's direction is known
        self.P = ox.convert.to_undirected(G)
        parks = gpd.read_file(PARKS_PATH).to_crs(ITM)
        self.parks = parks
        self._parks_union = parks.geometry.union_all()
        self._parks_edge = self._parks_union.boundary
        for u, v, k, d in self.P.edges(keys=True, data=True):
            d["geometry"] = self._geom(u, v, d)
        named = (ROADS - {"service"}) | {"pedestrian"}
        roads = [(d["geometry"], _name(d), _set(d, "highway"))
                 for u, v, d in self.P.edges(data=True) if _name(d) and (_set(d, "highway") & named)]
        self._add_pavements(tagged)
        self._roads = roads
        self._road_tree = STRtree([g for g, _, _ in roads])
        for u, v, k, d in self.P.edges(keys=True, data=True):
            d["cost"] = self._cost(d)
        self._crossing_nodes = [n for n, d in self.P.nodes(data=True)
                                if d.get("highway") in ("crossing", "traffic_signals")]
        self._xing_tree = STRtree([self._pt(n) for n in self._crossing_nodes])
        self._edge_tree()

    # ---- graph ----------------------------------------------------------------
    @staticmethod
    def _tagged_pavements(G):
        """Roads whose pavements are only tags: (u, v, osmid, name, geometry along the way, sides, offset m)."""
        out = []
        for u, v, k, d in G.edges(keys=True, data=True):
            if str(d.get("reversed")) == "True" or not _set(d, "highway") & ROADS:
                continue  # one copy per way segment, in the way's own direction
            sw = _set(d, "sidewalk")
            sides = set()
            if sw & {"both", "yes"} or "yes" in _set(d, "sidewalk:both"):
                sides |= {"left", "right"}
            if "left" in sw or "yes" in _set(d, "sidewalk:left"):
                sides.add("left")
            if "right" in sw or "yes" in _set(d, "sidewalk:right"):
                sides.add("right")
            if not sides:
                continue
            g = d.get("geometry") or LineString([(G.nodes[u]["x"], G.nodes[u]["y"]), (G.nodes[v]["x"], G.nodes[v]["y"])])
            try:
                lanes = float(str(d.get("lanes", 2)).strip("[]'").split("'")[0].split(",")[0])
            except ValueError:
                lanes = 2
            out.append((u, v, d.get("osmid"), _name(d), g, sides, lanes * 3.0 / 2 + 1.5))
        return out

    def _add_pavements(self, tagged):
        ends = {}  # road node -> [(pavement end node, offset)]
        for i, (u, v, osmid, name, g, sides, w) in enumerate(tagged):
            for d in self.P[u][v].values():
                if d.get("osmid") == osmid:
                    d["paved"] = True  # its pavements are now lines: keep walkers off the carriageway
            for side in sides:
                off = g.offset_curve(w if side == "left" else -w)
                if off.is_empty or off.geom_type != "LineString" or off.length < 2:
                    continue
                a, b = f"pv{i}{side[0]}a", f"pv{i}{side[0]}b"
                pa, pb = Point(off.coords[0]), Point(off.coords[-1])
                self.P.add_node(a, x=pa.x, y=pa.y, street_count=2)
                self.P.add_node(b, x=pb.x, y=pb.y, street_count=2)
                self.P.add_edge(a, b, geometry=off, length=off.length, highway="footway", footway="sidewalk",
                                name=name, virtual=True, of=osmid, side=side)
                for end, node, q in ((a, u, pa), (b, v, pb)):
                    c = LineString([self._pt(node), q])
                    self.P.add_edge(node, end, geometry=c, length=c.length, highway="footway", footway="kerb",
                                    virtual=True)
                    ends.setdefault(node, []).append((end, w))
        # round a corner (or continue straight) on the same side without stepping into the junction
        for node, es in ends.items():
            for (p, wp), (q, wq) in combinations(es, 2):
                P_, Q_ = self._pt(p), self._pt(q)
                if P_.distance(Q_) < 1.6 * max(wp, wq) and not self.P.has_edge(p, q):
                    c = LineString([P_, Q_]) if P_.distance(Q_) > 0 else LineString([P_, P_])
                    self.P.add_edge(p, q, geometry=c, length=c.length, highway="footway", footway="sidewalk",
                                    virtual=True, name="")

    def _pt(self, n):
        return Point(self.P.nodes[n]["x"], self.P.nodes[n]["y"])

    def _geom(self, u, v, d):
        g = d.get("geometry") or LineString([self._pt(u), self._pt(v)])
        return g

    def _cost(self, d):
        hw, fw, L = _set(d, "highway"), _set(d, "footway"), d["length"]
        sw = _set(d, "sidewalk") | _set(d, "sidewalk:both")
        if hw & {"corridor", "elevator"}:
            return L * 100
        if "crossing" in fw:
            return L + 6  # a road crossing costs a little time
        if "kerb" in fw:
            return L + 3  # into the junction and out again (two kerbs) = a crossing
        if hw & FOOT:
            if "sidewalk" in fw:
                return L
            mid = d["geometry"].interpolate(0.5, normalized=True)
            if self._parks_union.contains(mid) and self._parks_edge.distance(mid) > 6:
                return L * 25  # inside a park or college grounds, even if named (the Green's perimeter path
                # inside the railings is a pedestrian way called "St. Stephen's Green"): go round
            if _name(d) or "pedestrian" in hw:
                return L
            return L * 1.5
        if hw & ROADS:
            if "separate" in sw or d.get("paved"):
                return L * 8  # pavements mapped separately: keep off the carriageway
            if hw & {"trunk", "primary", "secondary"} and sw & {"no", "none"}:
                return L * 4
            return L * 1.05  # pavement implied (not mapped separately)
        if "cycleway" in hw:
            return L * 6
        return L * 2

    def _walkable(self, d):
        return d["cost"] <= 1.5 * d["length"] + 0.01 and "crossing" not in _set(d, "footway")

    def _edge_tree(self):
        self._edges = [(u, v, k) for u, v, k, d in self.P.edges(keys=True, data=True) if self._walkable(d)]
        self._etree = STRtree([self.P[u][v][k]["geometry"] for u, v, k in self._edges])
        # 2 = a pavement or footway mapped in OSM, 1 = one built from a road's sidewalk tag, 0 = a road
        self._tier = [(1 if self.P[u][v][k].get("virtual") else 2) if _set(self.P[u][v][k], "highway") & FOOT else 0
                      for u, v, k in self._edges]

    def _oriented(self, u, v, d):
        g = d["geometry"]
        if Point(g.coords[0]).distance(self._pt(u)) > Point(g.coords[-1]).distance(self._pt(u)):
            g = LineString(list(g.coords)[::-1])
        return g

    # ---- points on pavements ----------------------------------------------------
    def _side_bearing(self, pt, side):
        if side == "park":
            i = self.parks.geometry.distance(pt).idxmin()
            return bearing(pt, self.parks.geometry[i].representative_point())
        return SIDES[side]

    def insert(self, name, pt, side=None, radius=45):
        """Add node `name` on the nearest walkable edge to `pt` (an ITM Point), on `side`
        of pt if given, splitting that edge. Returns the snapped Point."""
        if name in self.P:
            return self._pt(name)
        want = self._side_bearing(pt, side) if side else None
        best = {2: None, 1: None, 0: None}  # nearest mapped pavement / built pavement / road
        for i in self._etree.query(pt.buffer(radius)):
            u, v, k = self._edges[i]
            g = self.P[u][v][k]["geometry"]
            q = nearest_points(g, pt)[0]
            dist = q.distance(pt)
            if want is not None and (dist < 1.5 or abs(turn_angle(want, bearing(pt, q))) > 65):
                continue  # with a side given, the point is a road centre: take a pavement on that side
            f = self._tier[i]
            if best[f] is None or dist < best[f][0]:
                best[f] = (dist, u, v, k, q)
        # A mapped pavement beats a built one, and both beat the carriageway, unless the
        # lesser kind lies more than 15 m nearer
        found = [best[t] for t in (2, 1, 0) if best[t]]
        best = found[0] if found else None
        for c in found[1:]:
            if c[0] + 15 < best[0]:
                best = c
        if best is None:
            raise ValueError(f"no pavement for {name!r} within {radius} m on side {side!r}")
        _, u, v, k, q = best
        d = dict(self.P[u][v][k])
        g = self._oriented(u, v, d)
        s = g.project(q)
        self.P.add_node(name, x=q.x, y=q.y, street_count=2)
        for a, b, part in ((u, name, substring(g, 0, s)), (name, v, substring(g, s, g.length))):
            if part.geom_type != "LineString" or part.length == 0:
                part = LineString([self._pt(a), self._pt(b)] if b in self.P else [q, q])
            frac = part.length / d["length"] if d["length"] else 0
            self.P.add_edge(a, b, **{**d, "geometry": part, "length": part.length, "cost": d["cost"] * frac})
        self.P.remove_edge(u, v, k)
        self._edge_tree()
        return q

    # ---- routing --------------------------------------------------------------------
    def _path_line(self, path):
        parts = []
        for u, v in zip(path[:-1], path[1:]):
            d = min(self.P[u][v].values(), key=lambda e: e["cost"])
            parts.append(self._oriented(u, v, d))
        return _join(parts)

    def leg(self, nodes, story=None):
        """Hops through graph nodes; story = {hop index: quote} for straight hops."""
        story = story or {}
        hops = []
        for i, (a, b) in enumerate(zip(nodes[:-1], nodes[1:])):
            if i in story:
                hops.append(Hop(LineString([self._pt(a), self._pt(b)]), None, story[i]))
            else:
                path = nx.shortest_path(self.P, a, b, weight="cost")
                hops.append(Hop(self._path_line(path) if len(path) > 1 else LineString([self._pt(a)] * 2), path))
        return hops

    # ---- steps ------------------------------------------------------------------------
    def nearest_road(self, geom, maxd=30, skip_pedestrian=False):
        best = None
        for i in self._road_tree.query(geom.buffer(maxd)):
            g, name, hw = self._roads[i]
            if skip_pedestrian and hw <= {"pedestrian"}:
                continue
            d = g.distance(geom)
            if d <= maxd and (best is None or d < best[0]):
                best = (d, name, g)
        return best

    def road_crossed(self, line):
        """Name of the road a crossing line cuts across: the road it meets nearest its middle
        (a crossing's ends touch the side streets at a corner), then the most perpendicular."""
        best = None
        b = _end_bearing(line, True, line.length)
        for i in self._road_tree.query(line.buffer(3)):
            g, name, hw = self._roads[i]
            if hw <= {"pedestrian"} or not g.intersects(line):
                continue
            x = g.intersection(line)
            x = x if x.geom_type == "Point" else x.centroid
            centred = 1 - 2 * abs(line.project(x) / (line.length or 1) - 0.5)
            s = g.project(x)
            rb = bearing(g.interpolate(max(s - 5, 0)), g.interpolate(min(s + 5, g.length)))
            score = (round(centred, 1), abs(math.sin(math.radians(turn_angle(b, rb)))))
            if best is None or score > best[0]:
                best = (score, name)
        if best:
            return best[1]
        r = self.nearest_road(line.interpolate(0.5, normalized=True), 15, skip_pedestrian=True)
        return r[1] if r else "the road"

    def _crossing_how(self, path_edge_nodes, d):
        kinds = _set(d, "crossing") | {self.P.nodes[n].get("crossing") for n in path_edge_nodes}
        if any(self.P.nodes[n].get("highway") == "traffic_signals" for n in path_edge_nodes):
            kinds.add("traffic_signals")
        for k in ("traffic_signals", "pelican", "zebra", "marked", "uncontrolled", "unmarked", "informal"):
            if k in kinds:
                return CROSSING_TEXT[k]
        return ""

    def pieces(self, hops):
        out = []
        for hop in hops:
            if hop.path is None:
                if hop.line.length < 0.5:
                    continue
                quote, what = hop.story if isinstance(hop.story, tuple) else (hop.story, None)
                out.append(Piece("story", hop.line, what or self.road_crossed(hop.line), story=quote))
                continue
            edges = [(u, v, min(self.P[u][v].values(), key=lambda e: e["cost"])) for u, v in zip(hop.path[:-1], hop.path[1:])]
            j = 0
            while j < len(edges):
                u, v, d = edges[j]
                j += 1
                g = self._oriented(u, v, d)
                if "kerb" in _set(d, "footway") and j < len(edges) and "kerb" in _set(edges[j][2], "footway"):
                    u2, v2, d2 = edges[j]
                    j += 1
                    line = _join([g, self._oriented(u2, v2, d2)])
                    if Point(line.coords[0]).distance(Point(line.coords[-1])) > 4:  # to the other side
                        out.append(Piece("cross", line, self.road_crossed(line),
                                         how=self._crossing_how((v,), {}) or "(no marked crossing)"))
                    continue
                if g.length < 0.3:
                    continue
                mid = g.interpolate(0.5, normalized=True)
                if "crossing" in _set(d, "footway"):
                    out.append(Piece("cross", g, self.road_crossed(g), how=self._crossing_how((u, v), d)))
                    continue
                hw = _set(d, "highway")
                if _name(d) and hw & (ROADS | {"pedestrian"}):
                    out.append(Piece("walk", g, _name(d)))
                    continue
                road = self.nearest_road(mid, 25, skip_pedestrian=False)
                if road is None:
                    out.append(Piece("walk", g, _name(d) or "the footpath"))
                    continue
                carriage = self.nearest_road(mid, 25, skip_pedestrian=True) or road  # side: from the carriageway
                q = nearest_points(carriage[2], mid)[0]
                b = _end_bearing(g, True, 8)
                # road to the right of the walking direction -> walking on the left-hand pavement
                side = "left" if turn_angle(b, bearing(mid, q)) > 0 else "right"
                out.append(Piece("walk", g, road[1], side=side))
        return self._merge(out)

    def _merge(self, pieces):
        merged = []
        for p in pieces:
            last = merged[-1] if merged else None
            if last and p.kind == last.kind == "walk" and p.street == last.street:
                last.line = _join([last.line, p.line])
                last.side = last.side or p.side
            elif last and p.kind == last.kind == "cross":
                last.line = _join([last.line, p.line])  # across an island or several carriageways
                if p.street not in last.street.split(" and "):
                    last.street = f"{last.street} and {p.street}"
                last.how = _stronger(last.how, p.how)
            else:
                merged.append(Piece(p.kind, p.line, p.street, p.side, p.how, p.story))
        # fold short walk scraps (corner fillets, connectors) into their neighbours
        out = []
        for i, p in enumerate(merged):
            if p.kind == "walk" and p.line.length < 15 and len(merged) > 1:
                continue
            last = out[-1] if out else None
            if last and p.kind == last.kind == "walk" and last.street == p.street:
                last.line = _join([last.line, p.line])
                continue
            if last and p.kind == last.kind == "cross":
                last.line = _join([last.line, p.line])
                for name in p.street.split(" and "):
                    if name not in last.street.split(" and "):
                        last.street = f"{last.street} and {name}"
                last.how = _stronger(last.how, p.how)
                continue
            out.append(p)
        return out

    def nearest_crossing(self, line, maxd=150):
        """Nearest crossing node today to a story crossing: (Point, how)."""
        best = None
        mid = line.interpolate(0.5, normalized=True)
        for i in self._xing_tree.query(mid.buffer(maxd)):
            n = self._crossing_nodes[i]
            nd = self.P.nodes[n]
            if nd.get("highway") != "traffic_signals" and nd.get("crossing") not in (
                    "traffic_signals", "pelican", "zebra", "marked", "uncontrolled"):
                continue  # recommend only crossings with lights or markings
            p = self._pt(n)
            d = p.distance(mid)
            if best is None or d < best[0]:
                nd = self.P.nodes[n]
                how = "at the lights" if nd.get("highway") == "traffic_signals" or nd.get("crossing") in (
                    "traffic_signals", "pelican") else CROSSING_TEXT.get(nd.get("crossing"), "at the crossing")
                best = (d, p, how)
        return best

    def steps(self, hops):
        """Turn-by-turn directions and the crossings used, for one leg."""
        pcs = self.pieces(hops)
        steps, crossings, prev_b, prev_street = [], [], None, None
        for p in pcs:
            if p.kind == "walk":
                if p.line.length < 4:
                    continue
                b0 = _end_bearing(p.line, True, 40)
                pave = f" on the {p.side}-hand pavement" if p.side else ""
                if prev_b is None:
                    s = f"Walk {compass(b0)} along {p.street}{pave}, {metres(p.line.length)}."
                else:
                    a = turn_angle(prev_b, b0)
                    verb = ("Continue along" if p.street == prev_street else "Continue into") if abs(a) < 35 else \
                        ("Turn back along" if abs(a) > 150 else ("Turn right into" if a > 0 else "Turn left into"))
                    if p.street == prev_street and abs(a) >= 35:
                        verb = verb.replace(" into", " along")
                    s = f"{verb} {p.street}{pave}, {metres(p.line.length)}."
                steps.append(s)
                prev_b, prev_street = _end_bearing(p.line, False), p.street
            elif p.kind == "cross":
                how = f" {p.how}" if p.how else ""
                names = p.street.split(" and ")
                what = p.street if len(names) <= 2 else f"at the corner of {', '.join(names[:-1])} and {names[-1]}"
                text = f"Cross {what}{how}" if len(names) <= 2 else f"Cross {what}{(',' + how) if how else ''}"
                steps.append(text + ".")
                crossings.append({"kind": "today", "point": p.line.interpolate(0.5, normalized=True), "label": text})
                prev_b = _end_bearing(p.line, False)
            else:  # story crossing: drawn as Joyce says
                near = self.nearest_crossing(p.line)
                today = ""
                if near and near[0] > 12:
                    today = f" Today, cross {near[2]} about {metres(near[0])} to the {compass(bearing(p.line.interpolate(0.5, normalized=True), near[1]))}."
                elif near:
                    today = f" Today there is a crossing here ({near[2].replace('at the ', '')})."
                q, _, para = p.story.rpartition(" [")
                q, para = (q, f" [{para}") if para.startswith("P") else (p.story, "")
                steps.append(f"Cross {p.street}: “{q}”{para}.{today}")
                crossings.append({"kind": "story", "point": p.line.interpolate(0.5, normalized=True),
                                  "label": f"“{q}”{para}.{today}"})
                prev_b = _end_bearing(p.line, False)
        return steps, crossings


# ---- violin of plausible routes ------------------------------------------------------

def fan_routes(G_street, a, b):
    """Plausible routes between two stated places, on named streets (centrelines)."""
    return route_fan(G_street, a, b, **FAN)


def violin(lines, pad=7.0, ratio=0.3):
    """Area covered by a fan of routes: pinched at the two stated ends, wide where
    the routes spread (a concave hull of the routes, plus a margin round each)."""
    corridor = unary_union([ln.buffer(pad) for ln in lines])
    if len(lines) == 1:
        return corridor
    pts = MultiPoint([c for ln in lines for c in ln.segmentize(15).coords])
    hull = shapely.concave_hull(pts, ratio=ratio)
    return hull.union(corridor).buffer(3).buffer(-3).simplify(1.0)


def load_street_graph(G_all):
    return street_graph(G_all)


__all__ = ["Walker", "Hop", "fan_routes", "violin", "FAN", "to_itm", "metres", "compass"]
