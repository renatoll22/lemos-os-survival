#!/bin/bash
# Lemos OS Survival Edition v3.0 — Instalador Completo (Raspberry Pi OS Bookworm/Trixie / Debian)
# Uso: sudo ./install.sh
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Execute como root: sudo ./install.sh" >&2
  exit 1
fi

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
LEMOS_USER="${SUDO_USER:-pi}"
if ! id "$LEMOS_USER" >/dev/null 2>&1; then
  LEMOS_USER="root"
fi

echo "╔══════════════════════════════════════════════════════════════╗"
echo "║       LEMOS OS // SURVIVAL EDITION v3.0 — INSTALADOR         ║"
echo "╚══════════════════════════════════════════════════════════════╝"

# 1. Configuracao local (preserva se ja existir)
install -d -m 0755 /etc/lemos-os /var/lib/lemos-os /var/www/lemos-os /srv/lemos/Biblioteca/zim /srv/lemos/Mapas /opt/lemos-os/scripts
if [ ! -f /etc/lemos-os/config.env ]; then
  cp "$REPO_DIR/config.env.example" /etc/lemos-os/config.env
  sed -i "s/^LEMOS_USER=.*/LEMOS_USER=\"${LEMOS_USER}\"/" /etc/lemos-os/config.env
  echo "[+] Criado /etc/lemos-os/config.env — edite suas coordenadas, SSID e senha do AP depois!"
fi
# shellcheck disable=SC1091
. /etc/lemos-os/config.env

if [ ! -f /etc/lemos-os/pin ]; then
  printf '%s\n' "${CONTROL_PIN:-1234}" > /etc/lemos-os/pin
  chmod 0600 /etc/lemos-os/pin
fi

# 2. Pacotes essenciais (100% repositorios oficiais Debian/Raspbian)
echo "[1/7] Instalando pacotes essenciais..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends \
  nginx kiwix-tools python3 curl wget unzip iw chrony samba wsdd2 minidlna gpsd gpsd-clients

# 3. Instalar portal web e baixar bibliotecas JS locais (MapLibre GL + PMTiles)
echo "[2/7] Instalando portal web em ${WEB_ROOT:-/var/www/lemos-os}..."
WEB_DEST="${WEB_ROOT:-/var/www/lemos-os}"
install -d -m 0755 "$WEB_DEST" "$WEB_DEST/mapa" "$WEB_DEST/mapa/fontes"
cp -a "$REPO_DIR/web/." "$WEB_DEST/"

if [ ! -f "$WEB_DEST/mapa/maplibre-gl.js" ]; then
  echo "  -> Baixando MapLibre GL JS (offline)..."
  curl -fsSL "https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js" -o "$WEB_DEST/mapa/maplibre-gl.js"
  curl -fsSL "https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css" -o "$WEB_DEST/mapa/maplibre-gl.css"
fi
if [ ! -f "$WEB_DEST/mapa/pmtiles.js" ]; then
  echo "  -> Baixando PMTiles JS (offline)..."
  curl -fsSL "https://unpkg.com/pmtiles@3.2.1/dist/pmtiles.js" -o "$WEB_DEST/mapa/pmtiles.js"
fi
chmod -R a+rX "$WEB_DEST"

# 4. Instalar backend API, scripts administrativos e auxiliares
echo "[3/7] Instalando API Python e scripts em /usr/local/sbin e /opt/lemos-os..."
install -m 0755 "$REPO_DIR/backend/lemos-api.py" /usr/local/sbin/lemos-api.py
install -m 0755 "$REPO_DIR/system/sbin/"* /usr/local/sbin/
cp -a "$REPO_DIR/scripts/." /opt/lemos-os/scripts/
chmod +x /opt/lemos-os/scripts/*.sh /opt/lemos-os/scripts/*.py

# 5. Configurar Nginx
echo "[4/7] Configurando Nginx..."
install -m 0644 "$REPO_DIR/system/nginx/conf.d/99-lemos-perf.conf" /etc/nginx/conf.d/99-lemos-perf.conf
install -m 0644 "$REPO_DIR/system/nginx/snippets/"*.conf /etc/nginx/snippets/
sed "s|/var/www/lemos-os|${WEB_DEST}|g" "$REPO_DIR/system/nginx/sites-available/lemos-os" > /etc/nginx/sites-available/lemos-os
rm -f /etc/nginx/sites-enabled/default
ln -sfn /etc/nginx/sites-available/lemos-os /etc/nginx/sites-enabled/lemos-os
sed -i 's|^\(\s*\)access_log /var/log/nginx/access.log;|\1access_log off;|' /etc/nginx/nginx.conf || true
nginx -t

# 6. Otimizacoes de kernel (ZRAM + TCP BBR), microSD (journald), SSH, Wi-Fi, Portal Cativo e NTP
echo "[5/7] Aplicando otimizações de Raspberry Pi (ZRAM, BBR, microSD, SSH, Portal Cativo, NTP)..."
echo "tcp_bbr" > /etc/modules-load.d/bbr.conf
modprobe tcp_bbr 2>/dev/null || true
install -m 0644 "$REPO_DIR/system/sysctl/99-lemos-perf.conf" /etc/sysctl.d/99-lemos-perf.conf
sysctl --system >/dev/null 2>&1 || true

install -d -m 0755 /etc/systemd/journald.conf.d /etc/ssh/sshd_config.d /etc/NetworkManager/conf.d /etc/NetworkManager/dnsmasq-shared.d /etc/chrony/conf.d
install -m 0644 "$REPO_DIR/system/journald/99-lemos-sd.conf" /etc/systemd/journald.conf.d/99-lemos-sd.conf
install -m 0644 "$REPO_DIR/system/ssh/99-lemos-fast.conf" /etc/ssh/sshd_config.d/99-lemos-fast.conf
install -m 0644 "$REPO_DIR/system/networkmanager/conf.d/99-lemos-wifi-powersave-off.conf" /etc/NetworkManager/conf.d/99-lemos-wifi-powersave-off.conf
install -m 0644 "$REPO_DIR/system/networkmanager/dnsmasq-shared.d/99-lemos-portal.conf" /etc/NetworkManager/dnsmasq-shared.d/99-lemos-portal.conf
install -m 0644 "$REPO_DIR/system/chrony/99-lemos-ntp.conf" /etc/chrony/conf.d/99-lemos-ntp.conf
install -m 0755 "$REPO_DIR/system/motd/20-lemos-survival" /etc/update-motd.d/20-lemos-survival
: > /etc/motd

# Samba standalone limpo (somente se ainda nao configurado pelo usuario)
if [ ! -f /etc/samba/smb.conf.lemos-orig ] && [ -f /etc/samba/smb.conf ]; then
  cp -a /etc/samba/smb.conf /etc/samba/smb.conf.lemos-orig
  sed "s/__LEMOS_USER__/${LEMOS_USER}/g" "$REPO_DIR/system/samba/smb.conf.template" > /etc/samba/smb.conf
fi

# Desktop wallpaper + atalhos (se LXDE estiver presente)
if [ -d "/home/${LEMOS_USER}" ]; then
  install -d -m 0755 /usr/share/lemos-os
  if [ -f "$REPO_DIR/docs/wallpaper-preview.png" ]; then
    install -m 0644 "$REPO_DIR/docs/wallpaper-preview.png" /usr/share/lemos-os/wallpaper-survival.png
  fi
  install -d -o "$LEMOS_USER" -g "$LEMOS_USER" -m 0755 "/home/${LEMOS_USER}/Desktop"
  cp -a "$REPO_DIR/system/desktop/"*.desktop "/home/${LEMOS_USER}/Desktop/"
  chmod 0755 "/home/${LEMOS_USER}/Desktop/"*.desktop
  chown -R "${LEMOS_USER}:${LEMOS_USER}" "/home/${LEMOS_USER}/Desktop"
fi

# 7. Ativar servicos systemd
echo "[6/7] Ativando serviços systemd..."
install -m 0644 "$REPO_DIR/system/systemd/"* /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now nginx lemos-api.service chrony smbd wsdd2 lemos-ap-usb.timer lemos-midia.timer
systemctl enable lemos-kiwix.service
systemctl restart systemd-journald
sshd -t && systemctl reload ssh.service 2>/dev/null || true

echo "[7/7] Instalação base concluída!"
echo ""
echo "Próximos passos recomendados:"
echo "  1. Edite suas coordenadas e senha do AP:  sudo nano /etc/lemos-os/config.env"
echo "  2. Baixe o mapa do Brasil + Wikipédia:    sudo /opt/lemos-os/scripts/download-assets.sh"
echo "  3. Gere a malha de rotas da sua região:   sudo python3 /opt/lemos-os/scripts/build-road-graph.py --help"
echo "  4. Acesse pelo navegador:                 http://$(hostname -I | awk '{print $1}')/"
