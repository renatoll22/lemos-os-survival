#!/usr/bin/env python3
"""Gera o papel de parede tático 1280x720 do Lemos OS Survival Edition v3.0 (requer Pillow)."""
import argparse
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def load_font(candidates, size):
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def build_wallpaper(out_path: Path, ssid="LEMOS-SURVIVAL", ap_ip="192.168.50.1", base_label="Configurável em /etc/lemos-os/config.env"):
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), (10, 12, 9))
    draw = ImageDraw.Draw(img, "RGBA")

    for r in range(500, 0, -10):
        alpha = int(7 * (1 - r / 500) ** 2)
        draw.ellipse((860 - r, 260 - r, 860 + r, 260 + r), fill=(240, 168, 48, alpha))

    for x in range(0, W, 40):
        draw.line([(x, 0), (x, H)], fill=(140, 165, 120, 14 if x % 160 else 28), width=1)
    for y in range(0, H, 40):
        draw.line([(0, y), (W, y)], fill=(140, 165, 120, 14 if y % 160 else 28), width=1)

    cx, cy = 830, 310
    for i in range(1, 10):
        pts = []
        base_r = 65 + i * 44
        for deg in range(0, 360, 4):
            rad = math.radians(deg)
            wobble = 14 * math.sin(rad * 3 + i * 0.7) + 9 * math.cos(rad * 5 - i * 0.4) + 6 * math.sin(rad * 2 + 1.1)
            rr = base_r + wobble
            pts.append((cx + rr * math.cos(rad) * 1.25, cy + rr * math.sin(rad) * 0.85))
        pts.append(pts[0])
        draw.line(pts, fill=(170, 185, 145, max(12, 42 - i * 3)), width=1)

    m, b = 28, 26
    amber = (240, 168, 48, 190)
    for x0, y0, dx, dy in [(m, m, 1, 1), (W - m, m, -1, 1), (m, H - m - 28, 1, -1), (W - m, H - m - 28, -1, -1)]:
        draw.line([(x0, y0), (x0 + dx * b, y0)], fill=amber, width=2)
        draw.line([(x0, y0), (x0, y0 + dy * b)], fill=amber, width=2)

    f_bold = load_font(["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", r"C:\Windows\Fonts\segoeuib.ttf"], 54)
    f_sub = load_font(["/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", r"C:\Windows\Fonts\consolab.ttf"], 18)
    f_mono = load_font(["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", r"C:\Windows\Fonts\consola.ttf"], 17)
    f_mono_b = load_font(["/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", r"C:\Windows\Fonts\consolab.ttf"], 17)
    f_small = load_font(["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", r"C:\Windows\Fonts\consola.ttf"], 13)

    ex, ey = 520, 195
    draw.rounded_rectangle((ex, ey, ex + 64, ey + 64), radius=14, fill=(240, 168, 48, 32), outline=(240, 168, 48, 220), width=2)
    sx, sy = ex + 32, ey + 32
    shield = [(sx, sy - 18), (sx + 15, sy - 11), (sx + 13, sy + 5), (sx, sy + 18), (sx - 13, sy + 5), (sx - 15, sy - 11)]
    draw.polygon(shield, outline=(240, 168, 48, 255), width=2)
    draw.line([(sx, sy - 8), (sx, sy + 8)], fill=(240, 168, 48, 255), width=2)
    draw.line([(sx - 8, sy), (sx + 8, sy)], fill=(240, 168, 48, 255), width=2)

    draw.text((ex + 82, ey + 2), "SURVIVAL EDITION // v3.0", font=f_sub, fill=(240, 168, 48, 255))
    draw.text((ex + 80, ey + 22), "Lemos OS", font=f_bold, fill=(243, 239, 230, 255))
    draw.line([(ex, ey + 92), (1180, ey + 92)], fill=(240, 168, 48, 120), width=1)
    draw.text((ex, ey + 104), "CENTRAL AUTÔNOMA DE SOBREVIVÊNCIA · OPERAÇÃO 100% OFFLINE", font=f_small, fill=(166, 173, 159, 220))

    card_x, card_y, card_w, card_h = ex, ey + 144, 660, 240
    draw.rounded_rectangle((card_x, card_y, card_x + card_w, card_y + card_h), radius=14, fill=(18, 21, 16, 228), outline=(55, 66, 50, 255), width=1)
    draw.rectangle((card_x + 14, card_y, card_x + 220, card_y + 3), fill=(240, 168, 48, 255))

    rows = [
        ("REDE OFFLINE", f"{ssid}  (Wi-Fi AP · Portal Cativo)"),
        ("PORTAL LOCAL", f"http://{ap_ip}  |  http://lemos.local"),
        ("WIKIPÉDIA", f"http://{ap_ip}/wiki/  (Kiwix 100% Offline)"),
        ("MAPA & ROTAS", f"http://{ap_ip}/mapa.html  (PMTiles + A*)"),
        ("EMERGÊNCIA", f"http://{ap_ip}/emergencia.html  (RCP 110bpm)"),
        ("BASE LOCAL", base_label),
    ]
    ry = card_y + 22
    for lbl, val in rows:
        draw.text((card_x + 22, ry), lbl, font=f_mono_b, fill=(240, 168, 48, 240))
        draw.text((card_x + 168, ry), val, font=f_mono, fill=(243, 239, 230, 240))
        ry += 34

    draw.text((66, H - 68), "SYS://LEMOS-SURVIVAL  ·  OPEN-SOURCE  ·  ZRAM-ZSTD  ·  BBR  ·  OFFLINE-READY", font=f_small, fill=(130, 145, 120, 185))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG", optimize=True)
    print(f"Wallpaper salvo em {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/wallpaper-preview.png")
    ap.add_argument("--ssid", default="LEMOS-SURVIVAL")
    ap.add_argument("--ip", default="192.168.50.1")
    ap.add_argument("--base", default="Configurável em /etc/lemos-os/config.env")
    a = ap.parse_args()
    build_wallpaper(Path(a.out), a.ssid, a.ip, a.base)
