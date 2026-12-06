#!/usr/bin/env python3
"""Lemos OS Survival Edition v3.0 — Full Offline Backend API.
Escuta em 127.0.0.1:8765 (Nginx /api/). Zero dependencias externas (apenas Python stdlib).
Recursos: Telemetria, Roteamento A* Offline em Rodovias OSM, Waypoints, Rotas Salvas,
Chat + Recados de Voz, Checklist, Cofre de Arquivos, Estante de Livros/PDFs,
Ficha da Familia e Controle do Sistema protegido por PIN.
"""
import gzip
import hashlib
import heapq
import json
import math
import mimetypes
import os
import re
import shutil
import socket
import subprocess
import threading
import time
import urllib.parse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

STATE_DIR = Path("/var/lib/lemos-os")
CHAT_PATH = STATE_DIR / "chat.json"
CHAT_AUDIO_DIR = STATE_DIR / "chat-audio"
CHECKLIST_PATH = STATE_DIR / "checklist.json"
WAYPOINTS_PATH = STATE_DIR / "waypoints.json"
ROUTES_PATH = STATE_DIR / "routes.json"
FAMILIA_PATH = STATE_DIR / "familia.json"
GRAPH_PATH = STATE_DIR / "road_graph.json.gz"
POS_PATH = STATE_DIR / "posicao.json"
PIN_PATH = Path("/etc/lemos-os/pin")
ZIM_DIR = Path("/srv/lemos/Biblioteca/zim")
CONFIG_ENV = Path("/etc/lemos-os/config.env")

_lock = threading.Lock()
_graph_lock = threading.Lock()
_graph = None  # Lazy-loaded {"nodes": [...], "labels": [...], "edges": [...], "adj": [...]}
_cache = {"status": None, "ts": 0.0, "net_ok": False, "net_ts": 0.0, "filmes_count": None}


def load_env_config():
    cfg = {
        "BASE_NAME": "Base Local",
        "BASE_CITY": "Brasília",
        "BASE_STATE": "DF",
        "BASE_LAT": "-15.7939",
        "BASE_LON": "-47.8828",
        "AP_SSID": "LEMOS-SURVIVAL",
        "AP_IP": "192.168.50.1",
        "AP_CHANNEL": "11",
        "CONTROL_PIN": "1234",
        "MEDIA_MOUNT": "/mnt/externo",
        "WEB_ROOT": "/var/www/lemos-os",
    }
    if CONFIG_ENV.exists():
        for line in CONFIG_ENV.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip().strip('"').strip("'")
    return cfg


ENV_CFG = load_env_config()
BASE_LAT = float(ENV_CFG.get("BASE_LAT", "-15.7939"))
BASE_LON = float(ENV_CFG.get("BASE_LON", "-47.8828"))
BASE_NAME = ENV_CFG.get("BASE_NAME", "Base Local")
BASE_CITY = ENV_CFG.get("BASE_CITY", "Brasília")
BASE_STATE = ENV_CFG.get("BASE_STATE", "DF")
WEB_ROOT = Path(ENV_CFG.get("WEB_ROOT", "/var/www/lemos-os"))
MEDIA_MOUNT = ENV_CFG.get("MEDIA_MOUNT", "/mnt/externo")

DEFAULT_CHECKLIST = [
    {"id": "w1", "cat": "Água & Filtragem", "texto": "Reserva de água potável (mín. 3 L/pessoa/dia para 72h+)", "ok": False},
    {"id": "w2", "cat": "Água & Filtragem", "texto": "Água sanitária sem perfume (hipoclorito 2–2,5%) + conta-gotas", "ok": False},
    {"id": "w3", "cat": "Água & Filtragem", "texto": "Filtro portátil ou pano limpo + panela exclusiva para fervura", "ok": False},
    {"id": "e1", "cat": "Energia & Comunicação", "texto": "Power banks carregados + fonte 5V 3A reserva para o Raspberry", "ok": False},
    {"id": "e2", "cat": "Energia & Comunicação", "texto": "Lanterna de cabeça/mão + pilhas AA/AAA extras", "ok": False},
    {"id": "e3", "cat": "Energia & Comunicação", "texto": "Rádio FM/AM portátil a pilhas ou manivela + apito", "ok": False},
    {"id": "s1", "cat": "Saúde & Primeiros Socorros", "texto": "Kit primeiros socorros (gaze, atadura, soro, antisséptico, tesoura)", "ok": False},
    {"id": "s2", "cat": "Saúde & Primeiros Socorros", "texto": "Medicamentos de uso contínuo (estoque mínimo 15–30 dias)", "ok": False},
    {"id": "a1", "cat": "Alimentos & Fogo", "texto": "Alimentos não perecíveis (enlatados, arroz, feijão, mel, sal) + abridor", "ok": False},
    {"id": "a2", "cat": "Alimentos & Fogo", "texto": "Isqueiros, fósforos impermeáveis e fogareiro/gás reserva", "ok": False},
    {"id": "d1", "cat": "Abrigo & Documentos", "texto": "Cópias de documentos em saco estanque + dinheiro em espécie", "ok": False},
    {"id": "d2", "cat": "Abrigo & Documentos", "texto": "Backup dos arquivos críticos conferido no HD externo", "ok": True},
]

DEFAULT_WAYPOINTS = [
    {"id": "wp_base", "nome": BASE_NAME, "cat": "base", "lat": BASE_LAT, "lon": BASE_LON, "nota": "Ponto de referência principal configurado em /etc/lemos-os/config.env"},
]

DEFAULT_FAMILIA = {
    "membros": [
        {"id": "m1", "nome": "Responsável da Base", "sangue": "A definir", "alergias": "Nenhuma informada", "remedios": "", "obs": "Configure em /familia.html"}
    ],
    "encontros": [
        {"nivel": "Ponto A (Imediato)", "local": BASE_NAME, "coords": f"{BASE_LAT}, {BASE_LON}", "obs": "Se for seguro permanecer no imóvel"},
        {"nivel": "Ponto B (Bairro / Cidade)", "local": "Definir ponto secundário", "coords": "", "obs": "Caso haja evacuação local"},
        {"nivel": "Ponto C (Fora da Cidade)", "local": "Definir ponto regional", "coords": "", "obs": "Deslocamento prolongado"},
    ],
    "plano_nota": "Regra de ouro: em caso de queda da rede celular e internet, conectar no Wi-Fi LEMOS-SURVIVAL ou dirigir-se ao Ponto A.",
}

ZIM_LABELS = {
    "medicine": ("Medicina (c/ imagens)", "Enciclopédia médica, doenças, fármacos e anatomia"),
    "history": ("História", "História geral, civilizações, guerras e ciência"),
    "geography": ("Geografia", "Países, cidades, relevo, clima e rotas"),
    "top": ("Wikipédia Principal", "Artigos mais consultados: ciência, física, química, elétrica e engenharia"),
    "wikihow": ("WikiHow Prático", "Guias passo a passo de reparos, cozinha, higiene e sobrevivência"),
    "wikiversity": ("Wikiversidade (c/ imagens)", "Cursos e apostilas técnicas e científicas livres em português"),
    "wikibooks": ("Wikilivros (c/ imagens)", "Manuais técnicos e livros didáticos livres em português"),
    "ifixit": ("iFixit Reparos", "Manuais ilustrados de conserto de eletrônicos e equipamentos"),
}


def atomic_write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def safe_filename(name: str) -> str:
    base = Path(name).name
    clean = re.sub(r"[^A-Za-z0-9._\- ()áéíóúâêôãõçÁÉÍÓÚÂÊÔÃÕÇ]", "_", base).strip(" .")
    return clean[:120] or f"arquivo_{int(time.time())}"


def get_cofre_dir() -> Path:
    if os.path.ismount("/mnt/externo"):
        d = Path("/mnt/externo/Lemos-Cofre")
    else:
        d = Path("/srv/lemos/Cofre")
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_livros_dir() -> Path:
    if os.path.ismount("/mnt/externo"):
        d = Path("/mnt/externo/Livros")
    else:
        d = Path("/srv/lemos/Livros")
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_pin() -> str:
    try:
        p = PIN_PATH.read_text(encoding="utf-8").strip()
        if p:
            return p
    except OSError:
        pass
    return "1234"


def ensure_data_files():
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    CHAT_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    if not PIN_PATH.exists():
        PIN_PATH.parent.mkdir(parents=True, exist_ok=True)
        PIN_PATH.write_text("1234\n", encoding="utf-8")
        os.chmod(PIN_PATH, 0o600)
    if not CHAT_PATH.exists():
        now = datetime.now()
        atomic_write_json(CHAT_PATH, [{
            "id": int(time.time() * 1000),
            "ts": int(time.time()),
            "hora": now.strftime("%d/%m %H:%M"),
            "autor": "SISTEMA",
            "tipo": "normal",
            "texto": "Mural offline iniciado. Todos conectados na rede LEMOS-SURVIVAL ou na rede da casa podem enviar mensagens e recados de voz aqui sem internet.",
        }])
    if not CHECKLIST_PATH.exists():
        atomic_write_json(CHECKLIST_PATH, DEFAULT_CHECKLIST)
    if not WAYPOINTS_PATH.exists():
        atomic_write_json(WAYPOINTS_PATH, DEFAULT_WAYPOINTS)
    if not ROUTES_PATH.exists():
        atomic_write_json(ROUTES_PATH, [])
    if not FAMILIA_PATH.exists():
        atomic_write_json(FAMILIA_PATH, DEFAULT_FAMILIA)
    get_cofre_dir()
    get_livros_dir()


def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def bearing_info(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    deg = round((math.degrees(math.atan2(y, x)) + 360) % 360)
    dirs = ["N", "NE", "L", "SE", "S", "SO", "O", "NO"]
    return deg, dirs[round(deg / 45) % 8]


def load_road_graph():
    global _graph
    if _graph is not None:
        return _graph
    if not GRAPH_PATH.exists():
        return None
    with _graph_lock:
        if _graph is not None:
            return _graph
        with gzip.open(GRAPH_PATH, "rt", encoding="utf-8") as gz:
            data = json.load(gz)
        nodes = data["nodes"]
        labels = data["labels"]
        edges = data["edges"]
        adj = [[] for _ in range(len(nodes))]
        for ei, e in enumerate(edges):
            u, v, dist, spd, lid = e[0], e[1], e[2], e[3], e[4]
            adj[u].append((v, dist, spd, lid, ei, False))
            adj[v].append((u, dist, spd, lid, ei, True))
        _graph = {"nodes": nodes, "labels": labels, "edges": edges, "adj": adj}
        return _graph


def calc_offline_route(lat1, lon1, lat2, lon2, mode="rapida", avoid_pts=None):
    az_deg, az_dir = bearing_info(lat1, lon1, lat2, lon2)
    direct_km = haversine(lat1, lon1, lat2, lon2)
    g = load_road_graph()
    avoid_pts = avoid_pts or []

    if g is None:
        return _straight_fallback(lat1, lon1, lat2, lon2, direct_km, az_deg, az_dir, "Grafo rodoviário não instalado.")

    nodes = g["nodes"]
    labels = g["labels"]
    edges = g["edges"]
    adj = g["adj"]

    # Snap start and goal to nearest junction node
    def nearest(lat, lon):
        best_i, best_d2 = 0, 1e18
        for i, (nlat, nlon) in enumerate(nodes):
            d2 = (nlat - lat) ** 2 + (nlon - lon) ** 2
            if d2 < best_d2:
                best_d2, best_i = d2, i
        return best_i, haversine(lat, lon, nodes[best_i][0], nodes[best_i][1])

    s_idx, s_snap = nearest(lat1, lon1)
    t_idx, t_snap = nearest(lat2, lon2)

    # If either endpoint is >45 km outside our regional OSM graph, fall back cleanly to straight tactical line
    if s_snap > 45.0 or t_snap > 45.0:
        return _straight_fallback(
            lat1, lon1, lat2, lon2, direct_km, az_deg, az_dir,
            "Destino fora da malha rodoviária regional (MG/Sudeste) — exibindo rota direta com azimute."
        )

    if s_idx == t_idx:
        return _straight_fallback(lat1, lon1, lat2, lon2, direct_km, az_deg, az_dir, "Pontos muito próximos — deslocamento direto.")

    # Precompute avoided nodes (within radius_km of any blocked/danger point)
    blocked_nodes = set()
    for av in avoid_pts:
        try:
            alat, alon = float(av[0]), float(av[1])
            rad = float(av[2]) if len(av) > 2 else 1.5
            deg_box = rad / 90.0
            for i, (nlat, nlon) in enumerate(nodes):
                if abs(nlat - alat) <= deg_box and abs(nlon - alon) <= deg_box:
                    if haversine(alat, alon, nlat, nlon) <= rad:
                        blocked_nodes.add(i)
        except (ValueError, TypeError, IndexError):
            pass
    blocked_nodes.discard(s_idx)
    blocked_nodes.discard(t_idx)

    glat, glon = nodes[t_idx]
    max_spd = 95.0 if mode != "curta" else 1.0
    pq = [(0.0, s_idx)]
    gcost = {s_idx: 0.0}
    prev = {}
    t0 = time.time()

    while pq:
        _, cur = heapq.heappop(pq)
        if cur == t_idx:
            break
        cc = gcost[cur]
        for nxt, dist, spd, lid, ei, rev in adj[cur]:
            if mode == "curta":
                w = dist
            elif mode == "secundaria":
                # Penalize major highways (motorway/trunk spd >= 75) to find bypass/secondary roads
                mult = 2.6 if spd >= 75 else 1.0
                w = (dist / max(spd, 20)) * mult
            else:
                w = dist / max(spd, 20)
            if nxt in blocked_nodes:
                w *= 25.0  # Strong avoidance penalty without breaking connectivity if unavoidable
            nc = cc + w
            if nc < gcost.get(nxt, 1e18):
                gcost[nxt] = nc
                prev[nxt] = (cur, dist, lid, ei, rev)
                h = haversine(nodes[nxt][0], nodes[nxt][1], glat, glon) / max_spd
                heapq.heappush(pq, (nc + h, nxt))

    if t_idx not in prev:
        return _straight_fallback(lat1, lon1, lat2, lon2, direct_km, az_deg, az_dir, "Sem caminho rodoviário conectado — rota direta.")

    # Reconstruct full polyline & road names
    path_edges = []
    cur = t_idx
    while cur != s_idx:
        p_idx, dist, lid, ei, rev = prev[cur]
        path_edges.append((p_idx, cur, dist, lid, ei, rev))
        cur = p_idx
    path_edges.reverse()

    coords = [[round(lon1, 5), round(lat1, 5)]]
    tot_km = s_snap + t_snap
    roads = []
    for u, v, dist, lid, ei, rev in path_edges:
        tot_km += dist
        rn = labels[lid]
        if rn and rn not in ("motorway", "trunk", "primary", "secondary", "tertiary", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link"):
            if not roads or roads[-1] != rn:
                roads.append(rn)
        u_lat, u_lon = nodes[u]
        if not coords or coords[-1] != [u_lon, u_lat]:
            coords.append([u_lon, u_lat])
        mid = edges[ei][5]
        if mid:
            pairs = [[mid[k + 1], mid[k]] for k in range(0, len(mid), 2)]
            if rev:
                pairs.reverse()
            coords.extend(pairs)
        v_lat, v_lon = nodes[v]
        coords.append([v_lon, v_lat])
    coords.append([round(lon2, 5), round(lat2, 5)])

    # Deduplicate consecutive identical road segments & summarize main corridors
    vias_unicas = []
    for r in roads:
        if r not in vias_unicas:
            vias_unicas.append(r)

    return {
        "ok": True,
        "tipo": "rodovias_osm",
        "modo": mode,
        "calc_ms": round((time.time() - t0) * 1000),
        "dist_km": round(tot_km, 2),
        "direta_km": round(direct_km, 2),
        "azimute_deg": az_deg,
        "azimute_dir": az_dir,
        "tempo_carro_h": round(tot_km / 58.0, 2),
        "tempo_bike_h": round(tot_km / 14.0, 2),
        "tempo_pe_h": round(tot_km / 4.2, 2),
        "combustivel_l": round(tot_km / 10.0, 1),
        "agua_pe_l": round(max(1.0, (tot_km / 4.2) * 0.6), 1),
        "vias": vias_unicas[:14],
        "bloqueios_evitados": len(avoid_pts),
        "coords": coords,
    }


def _straight_fallback(lat1, lon1, lat2, lon2, direct_km, az_deg, az_dir, aviso):
    return {
        "ok": True,
        "tipo": "linha_reta",
        "aviso": aviso,
        "dist_km": round(direct_km, 2),
        "direta_km": round(direct_km, 2),
        "azimute_deg": az_deg,
        "azimute_dir": az_dir,
        "tempo_carro_h": round(direct_km * 1.25 / 58.0, 2),
        "tempo_bike_h": round(direct_km * 1.2 / 14.0, 2),
        "tempo_pe_h": round(direct_km * 1.15 / 4.2, 2),
        "combustivel_l": round(direct_km * 1.25 / 10.0, 1),
        "agua_pe_l": round(max(1.0, (direct_km * 1.15 / 4.2) * 0.6), 1),
        "vias": [],
        "coords": [[round(lon1, 5), round(lat1, 5)], [round(lon2, 5), round(lat2, 5)]],
    }


def run_cmd(args, timeout=2.5):
    try:
        p = subprocess.run(args, text=True, capture_output=True, timeout=timeout, check=False)
        return p.returncode, p.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def check_internet():
    now = time.time()
    if now - _cache["net_ts"] < 25:
        return _cache["net_ok"]
    ok = False
    for target in (("1.1.1.1", 53), ("8.8.8.8", 53)):
        try:
            with socket.create_connection(target, timeout=0.8):
                ok = True
                break
        except OSError:
            pass
    _cache["net_ok"] = ok
    _cache["net_ts"] = now
    return ok


def get_uptime():
    raw = read_text("/proc/uptime")
    try:
        sec = int(float(raw.split()[0]))
    except (ValueError, IndexError):
        sec = 0
    days, rem = divmod(sec, 86400)
    hours, rem = divmod(rem, 3600)
    mins, _ = divmod(rem, 60)
    if days > 0:
        s = f"{days}d {hours}h {mins}m"
    elif hours > 0:
        s = f"{hours}h {mins}m"
    else:
        s = f"{mins}m"
    return sec, s


def get_memory():
    info = {}
    for line in read_text("/proc/meminfo").splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            try:
                info[k] = int(v.strip().split()[0])
            except (ValueError, IndexError):
                pass
    total = info.get("MemTotal", 0) // 1024
    avail = info.get("MemAvailable", 0) // 1024
    used = max(0, total - avail)
    pct = round((used / total) * 100) if total else 0
    zram_total = info.get("SwapTotal", 0) // 1024
    zram_free = info.get("SwapFree", 0) // 1024
    zram_used = max(0, zram_total - zram_free)
    return {"total_mb": total, "used_mb": used, "avail_mb": avail, "pct": pct, "zram_used_mb": zram_used, "zram_total_mb": zram_total}


def get_disk(mount_point):
    try:
        if mount_point != "/" and not os.path.ismount(mount_point):
            return {"montado": False, "total_gb": 0, "used_gb": 0, "avail_gb": 0, "pct": 0}
        u = shutil.disk_usage(mount_point)
        total = round(u.total / (1024 ** 3), 1)
        used = round(u.used / (1024 ** 3), 1)
        avail = round(u.free / (1024 ** 3), 1)
        pct = round((u.used / u.total) * 100) if u.total else 0
        return {"montado": True, "total_gb": total, "used_gb": used, "avail_gb": avail, "pct": pct}
    except OSError:
        return {"montado": False, "total_gb": 0, "used_gb": 0, "avail_gb": 0, "pct": 0}


def get_throttled():
    rc, out = run_cmd(["vcgencmd", "get_throttled"], timeout=1.5)
    m = re.search(r"0x([0-9a-fA-F]+)", out)
    if rc != 0 or not m:
        return "0x0", True, "Indisponível"
    val = int(m.group(1), 16)
    hex_str = f"0x{val:x}"
    if val == 0:
        return hex_str, True, "Alimentação nominal (5V estável)"
    if val & 0x1:
        return hex_str, False, "ALERTA: Subtensão agora! Verifique a fonte 5V"
    if val & 0x4:
        return hex_str, False, "ALERTA: Throttling ativo agora"
    if val & 0x10000:
        return hex_str, False, "Subtensão registrada desde o boot (use fonte 5V/3A ou hub alimentado)"
    return hex_str, True, f"Aviso histórico ({hex_str})"


def get_wifi_info(iface):
    rc, ip_out = run_cmd(["ip", "-4", "-o", "addr", "show", "dev", iface], timeout=1.5)
    ip_addr = ""
    if rc == 0 and ip_out:
        m = re.search(r"inet\s+([0-9.]+)", ip_out)
        if m:
            ip_addr = m.group(1)
    rc2, iw_out = run_cmd(["/usr/sbin/iw", "dev", iface, "info"], timeout=1.5)
    ssid, channel = "", ""
    if rc2 == 0:
        ms = re.search(r"ssid\s+(.+)", iw_out)
        mc = re.search(r"channel\s+(\d+)", iw_out)
        if ms:
            ssid = ms.group(1).strip()
        if mc:
            channel = mc.group(1)
    return ip_addr, ssid, channel


def get_ap_clients(iface="wlan1"):
    rc, out = run_cmd(["/usr/sbin/iw", "dev", iface, "station", "dump"], timeout=1.5)
    if rc != 0 or not out:
        return 0
    return len(re.findall(r"^Station\s+", out, re.MULTILINE))


def get_zims():
    zims = []
    if ZIM_DIR.exists():
        for f in sorted(ZIM_DIR.glob("*.zim")):
            size_mb = round(f.stat().st_size / (1024 * 1024), 1)
            stem = f.stem
            slug = re.sub(r"_\d{4}-\d{2}$", "", stem)
            title, desc = stem, "Acervo offline Kiwix"
            for key, (lbl, d) in ZIM_LABELS.items():
                if key in stem.lower():
                    title, desc = lbl, d
                    break
            zims.append({"titulo": title, "descricao": desc, "arquivo": f.name, "slug": slug, "tamanho_mb": size_mb, "url": f"/wiki/content/{slug}/"})
    return zims


def get_filmes_count():
    if _cache["filmes_count"] is None:
        p = WEB_ROOT / "catalogo-filmes.html"
        try:
            _cache["filmes_count"] = p.read_text(encoding="utf-8", errors="ignore").count('class="bloco"')
        except OSError:
            _cache["filmes_count"] = 0
    return _cache["filmes_count"]


def get_sdr():
    root = Path("/sys/bus/usb/devices")
    if root.exists():
        for node in root.iterdir():
            v = read_text(node / "idVendor").lower()
            p = read_text(node / "idProduct").lower()
            if v == "0bda" and p in {"2832", "2838"}:
                return {"conectado": True, "texto": "RTL-SDR conectado"}
    return {"conectado": False, "texto": "Sem receptor SDR conectado"}


def get_gps():
    base = load_json(POS_PATH, {"lat": BASE_LAT, "lon": BASE_LON, "cidade": BASE_CITY, "regiao": BASE_STATE})
    has_gps_dev = any(Path("/dev").glob("ttyACM*")) or any(Path("/dev").glob("ttyUSB*"))
    if has_gps_dev and shutil.which("gpspipe"):
        rc, out = run_cmd(["gpspipe", "-w", "-n", "5"], timeout=2.0)
        if rc == 0 and "TPV" in out:
            for line in out.splitlines():
                try:
                    item = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if item.get("class") == "TPV" and item.get("mode", 0) >= 2:
                    lat, lon = item.get("lat"), item.get("lon")
                    if lat is not None and lon is not None:
                        alt = item.get("alt")
                        return {"fix": True, "fonte": "Satélite GNSS USB", "lat": round(lat, 5), "lon": round(lon, 5), "alt": round(alt) if isinstance(alt, (int, float)) else None, "texto": f"FIX {lat:.5f}, {lon:.5f}"}
    return {"fix": False, "fonte": f"Base salva ({base.get('cidade', 'Betim')}, {base.get('regiao', 'MG')})", "lat": base.get("lat", BASE_LAT), "lon": base.get("lon", BASE_LON), "alt": None, "texto": f"Sem receptor GNSS USB — usando base configurada ({BASE_CITY}, {BASE_STATE})"}


def get_services():
    names = {"nginx": "nginx", "kiwix": "lemos-kiwix", "smbd": "smbd", "minidlna": "minidlna", "gpsd": "gpsd.socket", "chrony": "chrony", "lightdm": "lightdm"}
    res = {}
    for k, unit in names.items():
        _, out = run_cmd(["systemctl", "is-active", unit], timeout=1.5)
        res[k] = (out == "active")
    return res


def list_dir_files(directory: Path):
    items = []
    if directory.exists():
        for f in sorted(directory.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            if f.is_file() and not f.name.startswith("."):
                st = f.stat()
                items.append({
                    "nome": f.name,
                    "tamanho": st.st_size,
                    "ext": f.suffix.lower().lstrip("."),
                    "data": datetime.fromtimestamp(st.st_mtime).strftime("%d/%m/%Y %H:%M"),
                })
    return items


def build_status():
    now_ts = time.time()
    with _lock:
        if _cache["status"] is not None and (now_ts - _cache["ts"]) < 3.0:
            data = dict(_cache["status"])
            now = datetime.now()
            data["hora_local"] = now.strftime("%H:%M:%S")
            data["data_local"] = now.strftime("%d/%m/%Y")
            data["hora_utc"] = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
            return data

    temp_raw = read_text("/sys/class/thermal/thermal_zone0/temp")
    temp_c = round(int(temp_raw) / 1000.0, 1) if temp_raw.isdigit() else 0.0
    freq_raw = read_text("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq")
    freq_mhz = int(freq_raw) // 1000 if freq_raw.isdigit() else 0
    load_1m = read_text("/proc/loadavg").split()[0] if read_text("/proc/loadavg") else "0.00"
    up_sec, up_str = get_uptime()
    th_hex, th_ok, th_msg = get_throttled()
    w0_ip, w0_ssid, w0_ch = get_wifi_info("wlan0")
    w1_ip, w1_ssid, w1_ch = get_wifi_info("wlan1")
    zims = get_zims()
    chat = load_json(CHAT_PATH, [])
    chk = load_json(CHECKLIST_PATH, DEFAULT_CHECKLIST)
    wps = load_json(WAYPOINTS_PATH, DEFAULT_WAYPOINTS)
    rts = load_json(ROUTES_PATH, [])
    fam = load_json(FAMILIA_PATH, DEFAULT_FAMILIA)
    now = datetime.now()

    data = {
        "hostname": socket.gethostname(),
        "versao": "3.0 Survival",
        "hora_local": now.strftime("%H:%M:%S"),
        "data_local": now.strftime("%d/%m/%Y"),
        "hora_utc": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
        "uptime_sec": up_sec,
        "uptime": up_str,
        "cpu_temp_c": temp_c,
        "cpu_freq_mhz": freq_mhz,
        "load_1m": load_1m,
        "energia": {"throttled": th_hex, "ok": th_ok, "mensagem": th_msg},
        "ram": get_memory(),
        "discos": {"sd": get_disk("/"), "externo": get_disk("/mnt/externo")},
        "rede": {
            "internet_online": check_internet(),
            "wlan0_ip": w0_ip, "wlan0_ssid": w0_ssid, "wlan0_canal": w0_ch,
            "wlan1_ip": w1_ip or "192.168.50.1", "wlan1_ssid": w1_ssid or "LEMOS-SURVIVAL", "wlan1_canal": w1_ch or "11",
            "ap_clientes": get_ap_clients("wlan1"),
        },
        "servicos": get_services(),
        "acervo": {
            "zims": zims,
            "zims_total_mb": round(sum(z["tamanho_mb"] for z in zims), 1),
            "filmes_count": get_filmes_count(),
            "mapa_offline": WEB_ROOT / "mapa/brasil.pmtiles".exists(),
            "rotas_offline": GRAPH_PATH.exists(),
        },
        "hardware": {"sdr": get_sdr(), "gps": get_gps()},
        "chat_count": len(chat),
        "checklist_done": sum(1 for item in chk if item.get("ok")),
        "checklist_total": len(chk),
        "waypoints_count": len(wps),
        "routes_count": len(rts),
        "cofre_count": len(list_dir_files(get_cofre_dir())),
        "livros_count": len(list_dir_files(get_livros_dir())),
        "familia_count": len(fam.get("membros", [])),
        "modo_emergencia": Path("/etc/lemos-os/emergencia").exists(),
    }

    with _lock:
        _cache["status"] = data
        _cache["ts"] = now_ts
    return data


def delayed_cmd(args, delay=1.5):
    def _run():
        time.sleep(delay)
        subprocess.run(args, check=False)
    threading.Thread(target=_run, daemon=True).start()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def send_json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path: Path, inline=False):
        if not path.is_file():
            self.send_json(404, {"erro": "arquivo nao encontrado"})
            return
        ctype, _ = mimetypes.guess_type(str(path))
        ctype = ctype or "application/octet-stream"
        size = path.stat().st_size
        disp = "inline" if inline else "attachment"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(size))
        self.send_header("Content-Disposition", f'{disp}; filename="{path.name}"')
        self.end_headers()
        with path.open("rb") as f:
            shutil.copyfileobj(f, self.wfile, length=128 * 1024)

    def read_json(self, max_bytes=262144):
        try:
            n = int(self.headers.get("Content-Length", "0") or 0)
        except ValueError:
            return None
        if n <= 0 or n > max_bytes:
            return None
        raw = self.rfile.read(n)
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path in ("/status", "/api/status"):
            self.send_json(200, build_status())
            return
        if path in ("/chat", "/api/chat"):
            self.send_json(200, {"mensagens": load_json(CHAT_PATH, [])})
            return
        if path.startswith("/api/chat/audio/"):
            fname = safe_filename(urllib.parse.unquote(path.split("/api/chat/audio/", 1)[1]))
            self.send_file(CHAT_AUDIO_DIR / fname, inline=True)
            return
        if path in ("/checklist", "/api/checklist"):
            self.send_json(200, {"itens": load_json(CHECKLIST_PATH, DEFAULT_CHECKLIST)})
            return
        if path == "/api/waypoints":
            self.send_json(200, {"waypoints": load_json(WAYPOINTS_PATH, DEFAULT_WAYPOINTS)})
            return
        if path == "/api/routes":
            self.send_json(200, {"rotas": load_json(ROUTES_PATH, [])})
            return
        if path == "/api/familia":
            self.send_json(200, load_json(FAMILIA_PATH, DEFAULT_FAMILIA))
            return
        if path == "/api/cofre":
            d = get_cofre_dir()
            self.send_json(200, {"pasta": str(d), "arquivos": list_dir_files(d)})
            return
        if path.startswith("/api/cofre/download/"):
            fname = safe_filename(urllib.parse.unquote(path.split("/api/cofre/download/", 1)[1]))
            inline = fname.lower().endswith((".pdf", ".png", ".jpg", ".jpeg", ".webp", ".txt", ".mp3", ".ogg", ".wav"))
            self.send_file(get_cofre_dir() / fname, inline=inline)
            return
        if path == "/api/livros":
            d = get_livros_dir()
            self.send_json(200, {"pasta": str(d), "livros": list_dir_files(d)})
            return
        if path.startswith("/api/livros/file/"):
            fname = safe_filename(urllib.parse.unquote(path.split("/api/livros/file/", 1)[1]))
            self.send_file(get_livros_dir() / fname, inline=True)
            return
        self.send_json(404, {"erro": "nao encontrado"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]

        # 1. CHAT TEXTO
        if path in ("/chat", "/api/chat"):
            body = self.read_json(8192)
            if not isinstance(body, dict):
                self.send_json(400, {"erro": "json invalido"})
                return
            autor = str(body.get("autor", "Visitante")).strip()[:24] or "Visitante"
            texto = str(body.get("texto", "")).strip()[:500]
            tipo = str(body.get("tipo", "normal")).strip().lower()
            if tipo not in ("normal", "recursos", "alerta", "localizacao"):
                tipo = "normal"
            if not texto:
                self.send_json(400, {"erro": "mensagem vazia"})
                return
            with _lock:
                msgs = load_json(CHAT_PATH, [])
                item = {"id": int(time.time() * 1000), "ts": int(time.time()), "hora": datetime.now().strftime("%d/%m %H:%M"), "autor": autor, "tipo": tipo, "texto": texto}
                msgs.append(item)
                msgs = msgs[-200:]
                atomic_write_json(CHAT_PATH, msgs)
                _cache["ts"] = 0.0
            self.send_json(200, {"ok": True, "mensagem": item, "mensagens": msgs})
            return

        # 2. CHAT RECADO DE VOZ / AUDIO
        if path == "/api/chat/audio":
            try:
                n = int(self.headers.get("Content-Length", "0") or 0)
            except ValueError:
                n = 0
            if n <= 0 or n > 3 * 1024 * 1024:
                self.send_json(400, {"erro": "audio invalido ou maior que 3 MB"})
                return
            raw = self.rfile.read(n)
            autor = urllib.parse.unquote(self.headers.get("X-Autor", "Visitante")).strip()[:24] or "Visitante"
            tipo = self.headers.get("X-Tipo", "normal").strip().lower()
            if tipo not in ("normal", "recursos", "alerta", "localizacao"):
                tipo = "normal"
            ext = re.sub(r"[^a-z0-9]", "", self.headers.get("X-Ext", "webm").lower())[:6] or "webm"
            fname = f"voz_{int(time.time() * 1000)}.{ext}"
            CHAT_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
            (CHAT_AUDIO_DIR / fname).write_bytes(raw)
            # Keep max 40 audio files on SD
            audios = sorted(CHAT_AUDIO_DIR.iterdir(), key=lambda x: x.stat().st_mtime)
            for old in audios[:-40]:
                try:
                    old.unlink()
                except OSError:
                    pass
            with _lock:
                msgs = load_json(CHAT_PATH, [])
                item = {
                    "id": int(time.time() * 1000),
                    "ts": int(time.time()),
                    "hora": datetime.now().strftime("%d/%m %H:%M"),
                    "autor": autor,
                    "tipo": tipo,
                    "texto": "🎙 Recado de voz",
                    "audio": f"/api/chat/audio/{fname}",
                }
                msgs.append(item)
                msgs = msgs[-200:]
                atomic_write_json(CHAT_PATH, msgs)
                _cache["ts"] = 0.0
            self.send_json(200, {"ok": True, "mensagem": item, "mensagens": msgs})
            return

        # 3. CHECKLIST
        if path in ("/checklist/toggle", "/api/checklist/toggle"):
            body = self.read_json(2048)
            if not isinstance(body, dict) or not body.get("id"):
                self.send_json(400, {"erro": "id ausente"})
                return
            tid = str(body["id"])
            with _lock:
                itens = load_json(CHECKLIST_PATH, DEFAULT_CHECKLIST)
                for it in itens:
                    if str(it.get("id")) == tid:
                        it["ok"] = not bool(it.get("ok"))
                        break
                atomic_write_json(CHECKLIST_PATH, itens)
                _cache["ts"] = 0.0
            self.send_json(200, {"ok": True, "itens": itens})
            return

        if path in ("/checklist/add", "/api/checklist/add"):
            body = self.read_json(2048)
            if not isinstance(body, dict):
                self.send_json(400, {"erro": "json invalido"})
                return
            texto = str(body.get("texto", "")).strip()[:160]
            cat = str(body.get("cat", "Personalizado")).strip()[:40] or "Personalizado"
            if not texto:
                self.send_json(400, {"erro": "texto vazio"})
                return
            with _lock:
                itens = load_json(CHECKLIST_PATH, DEFAULT_CHECKLIST)
                if len(itens) >= 80:
                    self.send_json(400, {"erro": "limite de 80 itens"})
                    return
                itens.append({"id": f"u{int(time.time() * 1000)}", "cat": cat, "texto": texto, "ok": False})
                atomic_write_json(CHECKLIST_PATH, itens)
                _cache["ts"] = 0.0
            self.send_json(200, {"ok": True, "itens": itens})
            return

        if path in ("/checklist/delete", "/api/checklist/delete"):
            body = self.read_json(2048)
            if not isinstance(body, dict) or not body.get("id"):
                self.send_json(400, {"erro": "id ausente"})
                return
            tid = str(body["id"])
            with _lock:
                itens = [it for it in load_json(CHECKLIST_PATH, DEFAULT_CHECKLIST) if str(it.get("id")) != tid]
                atomic_write_json(CHECKLIST_PATH, itens)
                _cache["ts"] = 0.0
            self.send_json(200, {"ok": True, "itens": itens})
            return

        # 4. WAYPOINTS TATICOS
        if path == "/api/waypoints/add":
            body = self.read_json(4096)
            if not isinstance(body, dict):
                self.send_json(400, {"erro": "json invalido"})
                return
            try:
                lat = round(float(body["lat"]), 5)
                lon = round(float(body["lon"]), 5)
            except (KeyError, ValueError, TypeError):
                self.send_json(400, {"erro": "coordenadas invalidas"})
                return
            nome = str(body.get("nome", "Ponto")).strip()[:60] or "Ponto"
            cat = str(body.get("cat", "encontro")).strip().lower()
            if cat not in ("base", "encontro", "saude", "agua", "abrigo", "rota", "perigo", "suprimentos"):
                cat = "encontro"
            nota = str(body.get("nota", "")).strip()[:200]
            with _lock:
                wps = load_json(WAYPOINTS_PATH, DEFAULT_WAYPOINTS)
                if len(wps) >= 120:
                    self.send_json(400, {"erro": "limite de 120 pontos"})
                    return
                wp = {"id": f"wp_{int(time.time() * 1000)}", "nome": nome, "cat": cat, "lat": lat, "lon": lon, "nota": nota}
                wps.append(wp)
                atomic_write_json(WAYPOINTS_PATH, wps)
                _cache["ts"] = 0.0
            self.send_json(200, {"ok": True, "waypoint": wp, "waypoints": wps})
            return

        if path == "/api/waypoints/delete":
            body = self.read_json(2048)
            if not isinstance(body, dict) or not body.get("id"):
                self.send_json(400, {"erro": "id ausente"})
                return
            tid = str(body["id"])
            with _lock:
                wps = [w for w in load_json(WAYPOINTS_PATH, DEFAULT_WAYPOINTS) if str(w.get("id")) != tid]
                atomic_write_json(WAYPOINTS_PATH, wps)
                _cache["ts"] = 0.0
            self.send_json(200, {"ok": True, "waypoints": wps})
            return

        # 5. ROTEAMENTO OFFLINE A* & ROTAS SALVAS
        if path == "/api/route/calc":
            body = self.read_json(16384)
            if not isinstance(body, dict):
                self.send_json(400, {"erro": "json invalido"})
                return
            try:
                f_pt = body["from"]
                t_pt = body["to"]
                lat1, lon1 = float(f_pt[0]), float(f_pt[1])
                lat2, lon2 = float(t_pt[0]), float(t_pt[1])
            except (KeyError, ValueError, TypeError, IndexError):
                self.send_json(400, {"erro": "informe from:[lat,lon] e to:[lat,lon]"})
                return
            mode = str(body.get("mode", "rapida"))
            if mode not in ("rapida", "curta", "secundaria"):
                mode = "rapida"
            avoid = body.get("avoid", [])
            if not isinstance(avoid, list):
                avoid = []
            # Automatically include waypoints tagged "perigo" if requested
            if body.get("evitar_perigos", True):
                for w in load_json(WAYPOINTS_PATH, DEFAULT_WAYPOINTS):
                    if w.get("cat") == "perigo":
                        avoid.append([w["lat"], w["lon"], 1.5])
            res = calc_offline_route(lat1, lon1, lat2, lon2, mode=mode, avoid_pts=avoid)
            self.send_json(200, res)
            return

        if path == "/api/routes/save":
            body = self.read_json(262144)
            if not isinstance(body, dict) or not isinstance(body.get("coords"), list) or len(body["coords"]) < 2:
                self.send_json(400, {"erro": "rota invalida"})
                return
            nome = str(body.get("nome", "Rota de deslocamento")).strip()[:70] or "Rota"
            coords = [[round(float(c[0]), 5), round(float(c[1]), 5)] for c in body["coords"][:4000]]
            dist_km = round(float(body.get("dist_km", 0)), 2)
            vias = [str(v)[:50] for v in (body.get("vias") or [])[:12]]
            nota = str(body.get("nota", "")).strip()[:200]
            with _lock:
                rts = load_json(ROUTES_PATH, [])
                if len(rts) >= 40:
                    self.send_json(400, {"erro": "limite de 40 rotas salvas"})
                    return
                rt = {
                    "id": f"rt_{int(time.time() * 1000)}",
                    "nome": nome,
                    "dist_km": dist_km,
                    "vias": vias,
                    "nota": nota,
                    "criada": datetime.now().strftime("%d/%m/%Y %H:%M"),
                    "coords": coords,
                }
                rts.append(rt)
                atomic_write_json(ROUTES_PATH, rts)
                _cache["ts"] = 0.0
            self.send_json(200, {"ok": True, "rota": rt, "rotas": rts})
            return

        if path == "/api/routes/delete":
            body = self.read_json(2048)
            if not isinstance(body, dict) or not body.get("id"):
                self.send_json(400, {"erro": "id ausente"})
                return
            tid = str(body["id"])
            with _lock:
                rts = [r for r in load_json(ROUTES_PATH, []) if str(r.get("id")) != tid]
                atomic_write_json(ROUTES_PATH, rts)
                _cache["ts"] = 0.0
            self.send_json(200, {"ok": True, "rotas": rts})
            return

        # 6. COFRE DE ARQUIVOS & ESTANTE DE LIVROS
        if path in ("/api/cofre/upload", "/api/livros/upload"):
            try:
                n = int(self.headers.get("Content-Length", "0") or 0)
            except ValueError:
                n = 0
            if n <= 0 or n > 60 * 1024 * 1024:
                self.send_json(400, {"erro": "arquivo vazio ou acima de 60 MB"})
                return
            raw_name = urllib.parse.unquote(self.headers.get("X-Filename", "arquivo.bin"))
            fname = safe_filename(raw_name)
            dest_dir = get_livros_dir() if path == "/api/livros/upload" else get_cofre_dir()
            dest = dest_dir / fname
            tmp = dest.with_suffix(dest.suffix + ".tmp")
            rem = n
            with tmp.open("wb") as f:
                while rem > 0:
                    chunk = self.rfile.read(min(rem, 128 * 1024))
                    if not chunk:
                        break
                    f.write(chunk)
                    rem -= len(chunk)
            os.replace(tmp, dest)
            _cache["ts"] = 0.0
            self.send_json(200, {"ok": True, "nome": fname, "arquivos": list_dir_files(dest_dir)})
            return

        if path in ("/api/cofre/delete", "/api/livros/delete"):
            body = self.read_json(2048)
            if not isinstance(body, dict) or not body.get("nome"):
                self.send_json(400, {"erro": "nome ausente"})
                return
            fname = safe_filename(str(body["nome"]))
            dest_dir = get_livros_dir() if path == "/api/livros/delete" else get_cofre_dir()
            target = dest_dir / fname
            if target.is_file():
                target.unlink()
            _cache["ts"] = 0.0
            self.send_json(200, {"ok": True, "arquivos": list_dir_files(dest_dir)})
            return

        # 7. FICHA DA FAMILIA
        if path == "/api/familia/save":
            body = self.read_json(65536)
            if not isinstance(body, dict):
                self.send_json(400, {"erro": "json invalido"})
                return
            with _lock:
                data = {
                    "membros": body.get("membros", [])[:30],
                    "encontros": body.get("encontros", [])[:10],
                    "plano_nota": str(body.get("plano_nota", ""))[:1000],
                }
                atomic_write_json(FAMILIA_PATH, data)
                _cache["ts"] = 0.0
            self.send_json(200, {"ok": True, "familia": data})
            return

        # 8. CONTROLE DO SISTEMA PROTEGIDO POR PIN
        if path == "/api/controle":
            body = self.read_json(4096)
            if not isinstance(body, dict):
                self.send_json(400, {"erro": "json invalido"})
                return
            pin = str(body.get("pin", "")).strip()
            if pin != get_pin():
                self.send_json(403, {"erro": "PIN incorreto"})
                return
            acao = str(body.get("acao", "")).strip().lower()
            if acao == "emergencia":
                subprocess.Popen(["/usr/local/sbin/lemos-emergencia"])
                _cache["ts"] = 0.0
                self.send_json(200, {"ok": True, "mensagem": "Modo emergência ativado (desktop desligado para economizar bateria; portal, Wikipédia, mapa e chat continuam ativos)."})
                return
            if acao == "normal":
                subprocess.Popen(["/usr/local/sbin/lemos-normal"])
                _cache["ts"] = 0.0
                self.send_json(200, {"ok": True, "mensagem": "Modo normal reativado (desktop LXDE restaurado)."})
                return
            if acao == "radio":
                try:
                    mhz = float(body.get("mhz", 0))
                except (ValueError, TypeError):
                    self.send_json(400, {"erro": "frequencia invalida"})
                    return
                if not 76.0 <= mhz <= 108.0:
                    self.send_json(400, {"erro": "use FM entre 76 e 108 MHz"})
                    return
                subprocess.Popen(["/usr/local/sbin/lemos-radio", f"{mhz:.1f}"])
                self.send_json(200, {"ok": True, "mensagem": f"Sintonizando FM {mhz:.1f} MHz no receptor RTL-SDR."})
                return
            if acao == "radio-parar":
                subprocess.Popen(["/usr/local/sbin/lemos-radio", "--parar"])
                self.send_json(200, {"ok": True, "mensagem": "Rádio FM parado."})
                return
            if acao == "reiniciar":
                self.send_json(200, {"ok": True, "mensagem": "Reiniciando o Raspberry Pi com segurança..."})
                delayed_cmd(["systemctl", "reboot"])
                return
            if acao == "desligar":
                self.send_json(200, {"ok": True, "mensagem": "Desligando o Raspberry Pi com segurança (aguarde 15s antes de tirar da energia)..."})
                delayed_cmd(["systemctl", "poweroff"])
                return
            if acao == "alterar-pin":
                novo = str(body.get("novo_pin", "")).strip()
                if not re.fullmatch(r"[0-9]{4,8}", novo):
                    self.send_json(400, {"erro": "use um PIN numérico de 4 a 8 dígitos"})
                    return
                PIN_PATH.write_text(novo + "\n", encoding="utf-8")
                os.chmod(PIN_PATH, 0o600)
                self.send_json(200, {"ok": True, "mensagem": "PIN atualizado com sucesso!"})
                return
            self.send_json(400, {"erro": "acao desconhecida"})
            return

        self.send_json(404, {"erro": "nao encontrado"})


def main():
    ensure_data_files()
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    server.serve_forever()


if __name__ == "__main__":
    main()
