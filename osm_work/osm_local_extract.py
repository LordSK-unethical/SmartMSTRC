#!/usr/bin/env python3
"""
Local Maharashtra OpenStreetMap extract -> transit feature index.

Stage B of the approved plan: instead of hammering the public Nominatim /
Overpass servers with a 5,173-record batch, we download one regional OSM
extract and mine it locally.

What it extracts (this mirrors the sanctioned Overpass discovery scope, plus
MSRTC route relations):

  * highway=bus_stop                      (node)
  * amenity=bus_station                   (node / way / relation)
  * public_transport=platform  + bus=yes  (node / way)
  * public_transport=stop_position+bus=yes(node)
  * operator/network mentioning MSRTC or "Maharashtra State Road"
  * names carrying the MSRTC depot words  (token-based: DEPOT / WORKSHOP / AGAR)
    or the literal phrases "bus stand" / "bus station" / "bus stop"
  * route relations with route=bus and an MSRTC operator/network

Output is a JSON store whose `features` map is keyed by `"<type>/<id>"` and
shaped exactly like the pipeline's OSM feature index, so the existing matcher
(`geocode_and_geometry.match_stop_against_features`) can consume it unchanged.

Every feature keeps: OSM type + id, all tags, coordinates, the source file,
the OSM object version, and the ODbL attribution. Ambiguity is NOT resolved
here -- that is the matcher's job.

The file is read twice (ways first to learn which node ids are needed, then
nodes to fetch their coordinates). This avoids building a full node-location
index, keeping peak memory low.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone

import osmium

# --------------------------------------------------------------------------- #
# Selection rules
# --------------------------------------------------------------------------- #

DEPOT_WORD_TOKENS = {"DEPOT", "WORKSHOP", "AGAR", "AAGAR"}
BUS_PHRASES = ("BUS STAND", "BUS STATION", "BUS STOP")

# Linear road features are never a bus stand/depot; excluding them from the
# name-based rule stops roads such as "Kokri Agar Road" or "X Depot Road"
# from being mistaken for a depot.
ROAD_HIGHWAY = {
    "motorway", "trunk", "primary", "secondary", "tertiary", "unclassified",
    "residential", "service", "living_street", "pedestrian", "path", "footway",
    "cycleway", "track", "steps", "bridleway", "construction", "road", "busway",
    "motorway_link", "trunk_link", "primary_link", "secondary_link",
    "tertiary_link",
}


def _tokens(name: str):
    return {t for t in re.split(r"[^A-Z0-9]+", (name or "").upper()) if t}


def looks_like_msrtc_operator(tags: dict) -> bool:
    blob = ((tags.get("operator") or "") + " " + (tags.get("network") or "")).upper()
    return "MSRTC" in blob or "MAHARASHTRA STATE ROAD" in blob


def looks_like_bus_name(tags: dict) -> bool:
    name = (tags.get("name") or "").upper()
    if not name:
        return False
    if _tokens(name) & DEPOT_WORD_TOKENS:
        return True
    return any(p in name for p in BUS_PHRASES)


def selection_reason(tags: dict):
    """Return a short reason string if this object belongs in the index."""
    highway = (tags.get("highway") or "").lower()
    amenity = (tags.get("amenity") or "").lower()
    pt = (tags.get("public_transport") or "").lower()
    bus = (tags.get("bus") or "").lower()

    if highway == "bus_stop":
        return "highway=bus_stop"
    if amenity == "bus_station":
        return "amenity=bus_station"
    if pt == "platform" and bus == "yes":
        return "public_transport=platform+bus=yes"
    if pt == "stop_position" and bus == "yes":
        return "public_transport=stop_position+bus=yes"
    if looks_like_msrtc_operator(tags):
        return "operator/network~MSRTC"
    if looks_like_bus_name(tags) and highway not in ROAD_HIGHWAY:
        return "name~depot/bus-stand"
    return None


def is_msrtc_route_relation(tags: dict) -> bool:
    if (tags.get("type") or "").lower() != "route":
        return False
    route = (tags.get("route") or "").lower()
    if route not in ("bus", "coach", "trolleybus", ""):
        return False
    return looks_like_msrtc_operator(tags)


# --------------------------------------------------------------------------- #
# Passes
# --------------------------------------------------------------------------- #

class WayRelationPass(osmium.SimpleHandler):
    """Collect interesting nodes/ways/relations and remember needed node ids."""

    def __init__(self):
        super().__init__()
        self.node_features = {}
        self.ways = {}          # way_id -> {"tags", "nodes": [refs]}
        self.relations = {}     # rel_id -> {"tags", "members": [ ... ]}
        self.needed_nodes = set()

    def node(self, n):
        if not n.tags:
            return
        tags = dict(n.tags)
        if selection_reason(tags):
            self.node_features[n.id] = {
                "tags": tags,
                "version": getattr(n, "version", None),
            }

    def way(self, w):
        if not w.tags:
            return
        tags = dict(w.tags)
        refs = [nd.ref for nd in w.nodes]
        if selection_reason(tags):
            self.ways[w.id] = {"tags": tags, "nodes": refs,
                               "version": getattr(w, "version", None)}
            self.needed_nodes.update(refs)

    def relation(self, r):
        if not r.tags:
            return
        tags = dict(r.tags)
        reason = selection_reason(tags)
        msrtc_route = is_msrtc_route_relation(tags)
        if not reason and not msrtc_route:
            return
        members = [{"type": m.type, "ref": m.ref, "role": m.role} for m in r.members]
        self.relations[r.id] = {
            "tags": tags,
            "members": members,
            "reason": reason or "route=bus+MSRTC",
            "is_msrtc_route": msrtc_route,
            "version": getattr(r, "version", None),
        }
        # Needed node ids for relation centroids (member nodes only).
        for m in r.members:
            if m.type == "n":
                self.needed_nodes.add(m.ref)


class NodeCoordPass(osmium.SimpleHandler):
    """Fetch coordinates for the node ids the first pass asked for."""

    def __init__(self, needed):
        super().__init__()
        self.needed = needed
        self.coords = {}

    def node(self, n):
        if n.id in self.needed:
            self.coords[n.id] = (n.location.lat, n.location.lon)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def utcnow():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def centroid(points):
    if not points:
        return None
    lat = sum(p[0] for p in points) / len(points)
    lon = sum(p[1] for p in points) / len(points)
    return (lat, lon)


def atomic_write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def extract(pbf_path, out_path, source_meta=None, log=print):
    log(f"[1/2] scanning ways + relations: {pbf_path}")
    p1 = WayRelationPass()
    p1.apply_file(pbf_path)
    log(f"      interesting nodes(named/transit)={len(p1.node_features)} "
        f"ways={len(p1.ways)} relations={len(p1.relations)} "
        f"needed_node_ids={len(p1.needed_nodes)}")

    # Also need coords for the nodes we already selected in pass 1.
    needed = set(p1.needed_nodes)
    needed.update(p1.node_features.keys())

    log(f"[2/2] scanning nodes for {len(needed)} coordinates")
    p2 = NodeCoordPass(needed)
    p2.apply_file(pbf_path)
    coords = p2.coords
    log(f"      resolved {len(coords)}/{len(needed)} node coordinates")

    features = {}

    # --- nodes ------------------------------------------------------------- #
    for nid, info in p1.node_features.items():
        c = coords.get(nid)
        if c is None:
            continue
        lat, lon = c
        key = f"node/{nid}"
        features[key] = {
            "osm_type": "node",
            "osm_id": nid,
            "osm_key": key,
            "latitude": lat,
            "longitude": lon,
            "tags": info["tags"],
            "source": "osm_pbf_local",
            "source_file": os.path.basename(pbf_path),
            "osm_version": info.get("version"),
            "selection": selection_reason(info["tags"]),
        }

    # --- ways (centroid of member nodes) ----------------------------------- #
    for wid, info in p1.ways.items():
        pts = [coords[r] for r in info["nodes"] if r in coords]
        c = centroid(pts)
        if c is None:
            continue
        lat, lon = c
        key = f"way/{wid}"
        features[key] = {
            "osm_type": "way",
            "osm_id": wid,
            "osm_key": key,
            "latitude": lat,
            "longitude": lon,
            "n_nodes_used": len(pts),
            "tags": info["tags"],
            "source": "osm_pbf_local",
            "source_file": os.path.basename(pbf_path),
            "osm_version": info.get("version"),
            "selection": selection_reason(info["tags"]),
            "geometry": "centroid_of_member_nodes",
        }

    # --- relations --------------------------------------------------------- #
    relations_out = {}
    for rid, info in p1.relations.items():
        pts = [coords[m["ref"]] for m in info["members"]
               if m["type"] == "n" and m["ref"] in coords]
        # pull in member-way centroids where available
        for m in info["members"]:
            if m["type"] == "w" and m["ref"] in p1.ways:
                wpts = [coords[r] for r in p1.ways[m["ref"]]["nodes"] if r in coords]
                wc = centroid(wpts)
                if wc:
                    pts.append(wc)
        c = centroid(pts)
        rec = {
            "osm_type": "relation",
            "osm_id": rid,
            "osm_key": f"relation/{rid}",
            "tags": info["tags"],
            "members": info["members"],
            "member_count": len(info["members"]),
            "is_msrtc_route": info.get("is_msrtc_route"),
            "selection": info.get("reason"),
            "source": "osm_pbf_local",
            "source_file": os.path.basename(pbf_path),
            "osm_version": info.get("version"),
        }
        if c is not None:
            rec["latitude"], rec["longitude"] = c
            rec["geometry"] = "centroid_of_members"
        relations_out[f"relation/{rid}"] = rec
        # amenity=bus_station relations with a coordinate can also be matched
        if (info["tags"].get("amenity") == "bus_station") and c is not None:
            features[rec["osm_key"]] = {
                "osm_type": "relation",
                "osm_id": rid,
                "osm_key": rec["osm_key"],
                "latitude": c[0],
                "longitude": c[1],
                "tags": info["tags"],
                "source": "osm_pbf_local",
                "source_file": os.path.basename(pbf_path),
                "osm_version": info.get("version"),
                "selection": "amenity=bus_station",
                "geometry": "centroid_of_members",
            }

    # --- stats ------------------------------------------------------------- #
    by_class = {}
    for f in features.values():
        tags = f["tags"]
        cls = (tags.get("amenity") or tags.get("highway")
               or tags.get("public_transport") or f.get("selection") or "other")
        by_class[cls] = by_class.get(cls, 0) + 1
    msrtc_routes = sum(1 for r in relations_out.values() if r.get("is_msrtc_route"))

    meta = {
        "type": "openstreetmap_pbf_local_extract",
        "attribution": "(c) OpenStreetMap contributors",
        "license": "ODbL 1.0 (Open Database License)",
        "extracted_at": utcnow(),
        "pbf_file": os.path.basename(pbf_path),
    }
    if source_meta:
        meta.update(source_meta)
    store = {
        "source": meta,
        "stats": {
            "features": len(features),
            "relations": len(relations_out),
            "msrtc_route_relations": msrtc_routes,
            "by_class": by_class,
        },
        "features": features,
        "relations": relations_out,
    }
    atomic_write_json(out_path, store)
    log(f"      wrote {len(features)} features + {len(relations_out)} relations "
        f"({msrtc_routes} MSRTC routes) -> {out_path}")
    return store


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pbf", help="path to the Maharashtra .osm.pbf extract")
    ap.add_argument("--out", required=True, help="output osm_features_local.json path")
    ap.add_argument("--url", default=None, help="source URL of the PBF")
    ap.add_argument("--extract-date", default=None, help="extract date (YYYY-MM-DD)")
    args = ap.parse_args(argv)

    source_meta = {}
    if args.url:
        source_meta["url"] = args.url
    if args.extract_date:
        source_meta["extract_date"] = args.extract_date

    extract(args.pbf, args.out, source_meta=source_meta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
