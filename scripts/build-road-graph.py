#!/usr/bin/env python3
"""Lemos OS Survival v3.0 — Gerador de Malha Rodoviária Offline (A* OpenStreetMap).

Gera um grafo compactado (<3 MB) para roteamento offline de fuga/deslocamento no Raspberry Pi
para QUALQUER cidade/estado do Brasil ou do mundo.

Exemplos:
  # Padrão: gera malha local em torno de --lat/--lon (raio detalhado + corredores regionais):
  sudo python3 scripts/build-road-graph.py --lat -23.5505 --lon -46.6333

  # Usando automaticamente a BASE_LAT / BASE_LON do /etc/lemos-os/config.env:
  sudo python3 scripts/build-road-graph.py
"""
import argparse
import gzip
import json
import math
import time
import urllib.parse
import urllib.request
from pathlib import Path

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

SPEEDS = {
    "motorway": 90, "motorway_link": 60,
    "trunk": 80, "trunk_link": 55,
    "primary": 65, "primary_link": 45,
    "secondary": 50, "secondary_link": 35,
    "tertiary": 40, "tertiary_link": 30,
}


def load_base_coords():
    lat, lon = -15.7939, -47.8828
    cfg = Path("/etc/lemos-os/config.env")
    if cfg.exists():
        for line in cfg.read_text(encoding="utf-8", errors="ignore").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                v = v.strip().strip('"').strip("'")
                if k.strip() == "BASE_LAT":
                    lat = float(v)
                elif k.strip() == "BASE_LON":
                    lon = float(v)
    return lat, lon


def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def query_overpass(ql):
    data = urllib.parse.urlencode({"data": ql}).encode("utf-8")
    last_err = None
    for url in OVERPASS_URLS:
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": "LemosOS-Survival/3.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8", errors="replace"))
        except Exception as e:
            last_err = e
            time.sleep(2)
    raise RuntimeError(f"Overpass falhou: {last_err}")


def dp_simplify(pts, eps=0.0012):
    if len(pts) <= 2:
        return pts
    lat1, lon1 = pts[0]
    lat2, lon2 = pts[-1]
    dx, dy = lon2 - lon1, lat2 - lat1
    denom = math.hypot(dx, dy)
    max_d, idx = -1.0, 0
    for i in range(1, len(pts) - 1):
        lat, lon = pts[i]
        d = math.hypot(lon - lon1, lat - lat1) if denom == 0 else abs(dy * lon - dx * lat + lon2 * lat1 - lat2 * lon1) / denom
        if d > max_d:
            max_d, idx = d, i
    if max_d > eps:
        return dp_simplify(pts[:idx + 1], eps)[:-1] + dp_simplify(pts[idx:], eps)
    return [pts[0], pts[-1]]


def main():
    def_lat, def_lon = load_base_coords()
    ap = argparse.ArgumentParser(description="Constrói malha rodoviária offline A* a partir do OpenStreetMap.")
    ap.add_argument("--lat", type=float, default=def_lat, help="Latitude central da sua base")
    ap.add_argument("--lon", type=float, default=def_lon, help="Longitude central da sua base")
    ap.add_argument("--metro-deg", type=float, default=0.35, help="Raio em graus da malha urbana detalhada (~38 km)")
    ap.add_argument("--state-deg", type=float, default=2.6, help="Raio em graus das rodovias estaduais (~290 km)")
    ap.add_argument("--out", default="/var/lib/lemos-os/road_graph.json.gz", help="Caminho de saída")
    args = ap.parse_args()

    s1, w1, n1, e1 = args.lat - args.metro_deg, args.lon - args.metro_deg, args.lat + args.metro_deg, args.lon + args.metro_deg
    s2, w2, n2, e2 = args.lat - args.state_deg, args.lon - args.state_deg, args.lat + args.state_deg, args.lon + args.state_deg

    print(f"[1/3] Baixando vias locais ({s1:.2f},{w1:.2f})..({n1:.2f},{e1:.2f})...")
    q1 = f'[out:json][timeout:90];way["highway"~"^(motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|secondary_link|tertiary|tertiary_link)$"]({s1},{w1},{n1},{e1});(._;>;);out body;'
    d1 = query_overpass(q1)
    time.sleep(2)

    print(f"[2/3] Baixando corredores rodoviários regionais ({s2:.2f},{w2:.2f})..({n2:.2f},{e2:.2f})...")
    q2 = f'[out:json][timeout:90];way["highway"~"^(motorway|motorway_link|trunk|trunk_link|primary|primary_link)$"]({s2},{w2},{n2},{e2});(._;>;);out body;'
    d2 = query_overpass(q2)

    print("[3/3] Compactando grafo conectado...")
    raw_nodes, raw_ways = {}, {}
    for ds in (d1, d2):
        for el in ds.get("elements", []):
            if el.get("type") == "node":
                raw_nodes[el["id"]] = (el["lat"], el["lon"])
            elif el.get("type") == "way":
                raw_ways[el["id"]] = el

    node_deg = {}
    for w in raw_ways.values():
        nds = w.get("nodes", [])
        if len(nds) < 2:
            continue
        for i, nid in enumerate(nds):
            if nid in raw_nodes:
                node_deg[nid] = node_deg.get(nid, 0) + (2 if 0 < i < len(nds) - 1 else 1)

    j_map, j_coords, labels, l_map, edges = {}, [], [""], {"": 0}, []

    def jidx(nid):
        if nid not in j_map:
            j_map[nid] = len(j_coords)
            lat, lon = raw_nodes[nid]
            j_coords.append([round(lat, 5), round(lon, 5)])
        return j_map[nid]

    def lid(s):
        if s not in l_map:
            l_map[s] = len(labels)
            labels.append(s)
        return l_map[s]

    for w in raw_ways.values():
        nds = [n for n in w.get("nodes", []) if n in raw_nodes]
        if len(nds) < 2:
            continue
        tags = w.get("tags", {})
        hw = tags.get("highway", "tertiary")
        spd = SPEEDS.get(hw, 40)
        ref = tags.get("ref", "").strip()
        name = tags.get("name", "").strip()
        lbl = (ref if (ref and not name) else (f"{ref} ({name})" if (ref and name and ref not in name) else (name or ref or hw)))[:42]
        rlid = lid(lbl)
        seg = 0
        for i in range(1, len(nds)):
            if i == len(nds) - 1 or node_deg.get(nds[i], 0) != 2:
                sub = nds[seg:i + 1]
                pts = [raw_nodes[n] for n in sub]
                dist = sum(haversine(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1]) for k in range(len(pts) - 1))
                if dist > 0.001:
                    u, v = jidx(sub[0]), jidx(sub[-1])
                    if u != v:
                        simp = dp_simplify(pts, eps=0.0010 if hw in ("secondary", "tertiary") else 0.0015)
                        mid = []
                        for la, lo in simp[1:-1]:
                            mid.extend([round(la, 5), round(lo, 5)])
                        edges.append([u, v, round(dist, 3), spd, rlid, mid])
                seg = i

    # Keep largest connected component
    adj = [[] for _ in range(len(j_coords))]
    for ei, (u, v, *_) in enumerate(edges):
        adj[u].append(v)
        adj[v].append(u)
    vis = [False] * len(j_coords)
    best = []
    for i in range(len(j_coords)):
        if vis[i]:
            continue
        comp, st = [], [i]
        vis[i] = True
        while st:
            x = st.pop()
            comp.append(x)
            for y in adj[x]:
                if not vis[y]:
                    vis[y] = True
                    st.append(y)
        if len(comp) > len(best):
            best = comp

    keep = set(best)
    remap = {old: idx for idx, old in enumerate(best)}
    out_nodes = [j_coords[old] for old in best]
    out_edges = [[remap[u], remap[v], d, s, l, m] for u, v, d, s, l, m in edges if u in keep and v in keep]

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(out_path, "wt", encoding="utf-8", compresslevel=6) as gz:
        json.dump({"nodes": out_nodes, "labels": labels, "edges": out_edges}, gz, ensure_ascii=False, separators=(",", ":"))
    print(f"[OK] Grafo salvo em {out_path} ({out_path.stat().st_size / 1024:.1f} KB, {len(out_nodes)} cruzamentos, {len(out_edges)} trechos)")
    print("Reinicie a API: sudo systemctl restart lemos-api.service")


if __name__ == "__main__":
    main()
