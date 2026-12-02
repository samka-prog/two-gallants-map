"""
Plot the "Two Gallants" location markers from the Mapping Dubliners KML,
plus the additional annotated locations, on a static CartoDB Positron
basemap — colored by thematic Category (Men's Leisure/Social, Women's
Labor, Neutral/Transit) and with each character's route drawn as a line.

Requires: geopandas, contextily, matplotlib, shapely, pandas
    pip install geopandas contextily matplotlib shapely pandas

Usage:
    python plot_two_gallants.py
"""

import xml.etree.ElementTree as ET

import contextily as ctx
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
from shapely.geometry import Point

# ---- settings -------------------------------------------------------------
KML_PATH = "data/raw/Mapping_Dubliners_Project_Grouped.kml"
STORY = "Two Gallants"
EXTRA_CSV_PATH = "data/raw/locations_two_gal_categorized.csv"
OUTPUT_PATH = "outputs/two_gallants_map.png"

KML_NS = {"kml": "http://www.opengis.net/kml/2.2"}

CHARACTER_STYLES = {
    "Lenehan": {"color": "#1f77b4", "linewidth": 2.5, "linestyle": "-", "alpha": 0.8},
    "Corley": {"color": "#ff7f0e", "linewidth": 2.5, "linestyle": "--", "alpha": 0.8},
    "Lady": {"color": "#9467bd", "linewidth": 2.5, "linestyle": ":", "alpha": 0.8},
}

# fallback colors, only used if the CSV has no Category/Color columns
CATEGORY_COLORS = {
    "Men's Leisure/Social": "#e67e22",
    "Women's Labor": "#8e44ad",
    "Neutral/Transit": "#7f8c8d",
}


def get_text(elem, tag):
    """Return the text of a child tag, or '' if missing."""
    child = elem.find(f"kml:{tag}", KML_NS)
    return child.text.strip() if child is not None and child.text else ""


def extract_story_points(kml_path, story_name):
    """Parse the KML and return Point placemarks belonging to the given story
    (non-point placemarks, e.g. routes, are skipped)."""
    root = ET.parse(kml_path).getroot()

    records = []
    for placemark in root.iter(f"{{{KML_NS['kml']}}}Placemark"):
        story_value = None
        for data in placemark.iter(f"{{{KML_NS['kml']}}}Data"):
            if data.get("name") == "story":
                val = data.find("kml:value", KML_NS)
                story_value = val.text.strip().strip('"') if val is not None else None

        if story_value != story_name:
            continue

        point = placemark.find("kml:Point", KML_NS)
        if point is None:
            continue

        lon, lat, *_ = (float(v) for v in get_text(point, "coordinates").split(","))
        records.append({"name": get_text(placemark, "name"), "lon": lon, "lat": lat})

    return records


def load_extra_csv_points(csv_path):
    """Load the annotated locations CSV (with lon/lat parsed from
    'Coordinates', an id, a sort key, and category color)."""
    df = pd.read_csv(csv_path, dtype={"ID_visited": str, "ID_mentioned": str})

    lonlat = df["Coordinates"].str.split(",", expand=True).astype(float)
    df["lon"], df["lat"] = lonlat[0], lonlat[1]

    df["id"] = df["ID_visited"].fillna("") + df["ID_mentioned"].fillna("")
    df["name"] = df["Point of Mentioning/Comment"]
    df["type"] = df["Type of Place"]
    df["visited_or_mentioned"] = df["Visited or Mentioned"]
    df["person"] = df["Person"]
    df["category"] = df.get("Category", "Neutral/Transit")
    df["color"] = df.get("Color", df["category"].map(CATEGORY_COLORS))

    cols = ["id", "name", "lon", "lat", "type", "visited_or_mentioned",
            "person", "sequence", "category", "color"]
    return df[cols]


def build_geodataframe(df_or_records):
    """Build a Web-Mercator GeoDataFrame from a DataFrame/list of dicts
    that has 'lon'/'lat' columns."""
    df = pd.DataFrame(df_or_records)
    gdf = gpd.GeoDataFrame(
        df, geometry=[Point(xy) for xy in zip(df["lon"], df["lat"])], crs="EPSG:4326"
    )
    return gdf.to_crs(epsg=3857)


def plot_character_routes(ax, extra_gdf):
    """Draw a line through each character's 'Visited' locations, in order."""
    visited = extra_gdf[extra_gdf["visited_or_mentioned"].str.strip().str.lower() == "visited"].copy()
    visited["sequence"] = pd.to_numeric(visited["sequence"], errors="coerce")
    visited = visited.dropna(subset=["sequence"]).sort_values("sequence")

    for name, style in CHARACTER_STYLES.items():
        char_gdf = visited[visited["person"].str.lower().str.contains(name.lower(), na=False)]
        if len(char_gdf) > 1:
            ax.plot(
                char_gdf.geometry.x, char_gdf.geometry.y,
                color=style["color"], linewidth=style["linewidth"],
                linestyle=style["linestyle"], alpha=style["alpha"],
                label=f"{name}'s Path", zorder=2,
            )


def plot_extra_locations(ax, extra_gdf):
    """Plot the annotated locations, colored by thematic Category."""
    is_street = extra_gdf["type"].str.strip().str.lower() == "street"

    for category, color in CATEGORY_COLORS.items():
        cat_mask = extra_gdf["category"] == category
        street_gdf = extra_gdf[cat_mask & is_street]
        other_gdf = extra_gdf[cat_mask & ~is_street]

        street_gdf.plot(ax=ax, color=color, marker="_", markersize=200,
                         linewidths=2, zorder=4)
        other_gdf.plot(ax=ax, color=color, markersize=40, edgecolor="black", zorder=4)

    for _, row in extra_gdf.iterrows():
        ax.annotate(
            str(row["id"]), xy=(row.geometry.x, row.geometry.y),
            xytext=(5, -10), textcoords="offset points",
            fontsize=7, color="black", fontweight="bold",
        )


def plot_kml_locations(ax, gdf):
    """Plot the original KML story locations, labeled by name."""
    gdf.plot(ax=ax, color="crimson", markersize=80, edgecolor="black", zorder=3, label="KML locations")
    for _, row in gdf.iterrows():
        ax.annotate(row["name"], xy=(row.geometry.x, row.geometry.y),
                    xytext=(5, 5), textcoords="offset points", fontsize=8)


def build_legend(ax):
    """Combine the auto-generated line/marker legend with manual patches
    for the Category color-coding."""
    handles, labels = ax.get_legend_handles_labels()
    category_patches = [mpatches.Patch(color=color, label=category)
                         for category, color in CATEGORY_COLORS.items()]
    ax.legend(handles=handles + category_patches, loc="upper left", fontsize=9)


def main():
    kml_records = extract_story_points(KML_PATH, STORY)
    print(f"Found {len(kml_records)} location markers for '{STORY}'")
    gdf = build_geodataframe(kml_records)

    extra_df = load_extra_csv_points(EXTRA_CSV_PATH)
    print(f"Found {len(extra_df)} additional locations in '{EXTRA_CSV_PATH}'")
    extra_gdf = build_geodataframe(extra_df)

    fig, ax = plt.subplots(figsize=(12, 12))

    plot_character_routes(ax, extra_gdf)
    plot_kml_locations(ax, gdf)
    plot_extra_locations(ax, extra_gdf)

    build_legend(ax)
    ctx.add_basemap(ax, source=ctx.providers.CartoDB.Positron)
    ax.set_axis_off()
    ax.set_title(f'"{STORY}" — Dubliners locations', fontsize=14)

    plt.tight_layout()
    plt.savefig(OUTPUT_PATH, dpi=200)
    print(f"Saved map to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
