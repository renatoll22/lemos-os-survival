#!/bin/bash
# Lemos OS Survival Edition v3.0 — Downloader de Acervos 100% Offline
# Baixa: Mapa vetorial completo do Brasil (PMTiles ~1.9 GB), fontes Noto Sans e acervos Kiwix em português.
# Uso: sudo ./scripts/download-assets.sh [--all | --map | --wiki-core | --wiki-full | --ifixit]
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Execute como root: sudo $0" >&2
  exit 1
fi

[ -f /etc/lemos-os/config.env ] && . /etc/lemos-os/config.env
WEB_DEST="${WEB_ROOT:-/var/www/lemos-os}"
ZIM_DIR="/srv/lemos/Biblioteca/zim"
MAP_DIR="/srv/lemos/Mapas"
install -d -m 0755 "$ZIM_DIR" "$MAP_DIR" "$WEB_DEST/mapa/fontes"

download_file() {
  local url="$1"
  local dest="$2"
  if [ -f "$dest" ]; then
    echo "  [OK] Já existe: $(basename "$dest")"
    return 0
  fi
  echo "  [↓] Baixando $(basename "$dest")..."
  curl -fSL -C - --retry 15 --retry-delay 5 --connect-timeout 20 -o "${dest}.part" "$url"
  mv -f "${dest}.part" "$dest"
  chmod 0644 "$dest"
}

download_map() {
  echo "=== Baixando Fontes Vetoriais Offline (Noto Sans) ==="
  for style in "Noto Sans Regular" "Noto Sans Medium"; do
    local dir="$WEB_DEST/mapa/fontes/${style}"
    local enc="${style// /%20}"
    install -d -m 0755 "$dir"
    for faixa in 0-255 256-511 512-767 768-1023 7680-7935 8192-8447; do
      curl -fsSL --retry 5 --max-time 30 -o "$dir/${faixa}.pbf" \
        "https://protomaps.github.io/basemaps-assets/fonts/${enc}/${faixa}.pbf" || true
    done
  done

  echo "=== Baixando Mapa Completo do Brasil PMTiles (~1,9 GB) ==="
  cd "$MAP_DIR"
  local url="https://data.bbbike.org/osm/pmtiles/region/south-america/brazil/brazil.osm.pmtiles-shortbread.zip"
  curl -fSL -C - --retry 15 --retry-delay 5 --connect-timeout 20 -o brasil.pmtiles.zip "$url"
  unzip -o brasil.pmtiles.zip
  local found
  found=$(find "$MAP_DIR" -maxdepth 2 -name '*.pmtiles' -type f | head -n 1)
  if [ -n "$found" ]; then
    mv -f "$found" "$WEB_DEST/mapa/brasil.pmtiles"
    ln -sfn "$WEB_DEST/mapa/brasil.pmtiles" "$MAP_DIR/brasil.pmtiles"
  fi
  rm -rf "$MAP_DIR/brasil.pmtiles.zip" "$MAP_DIR/brazil-pmtiles-shortbread"
  chmod -R a+rX "$WEB_DEST/mapa"
  echo "[OK] Mapa offline do Brasil pronto em $WEB_DEST/mapa/brasil.pmtiles"
}

download_wiki_core() {
  echo "=== Baixando Pacote Essencial Kiwix PT (~455 MB: Medicina c/ imagens + História + Geografia) ==="
  download_file "https://download.kiwix.org/zim/wikipedia/wikipedia_pt_medicine_maxi_2026-10.zim" "$ZIM_DIR/wikipedia_pt_medicine_maxi_2026-10.zim"
  download_file "https://download.kiwix.org/zim/wikipedia/wikipedia_pt_history_nopic_2026-10.zim" "$ZIM_DIR/wikipedia_pt_history_nopic_2026-10.zim"
  download_file "https://download.kiwix.org/zim/wikipedia/wikipedia_pt_geography_nopic_2026-10.zim" "$ZIM_DIR/wikipedia_pt_geography_nopic_2026-10.zim"
}

download_wiki_full() {
  download_wiki_core
  echo "=== Baixando Pacote Expandido Kiwix PT (+1,3 GB: Wikipédia Principal + Wikilivros + Wikiversidade) ==="
  download_file "https://download.kiwix.org/zim/wikipedia/wikipedia_pt_top_nopic_2026-10.zim" "$ZIM_DIR/wikipedia_pt_top_nopic_2026-10.zim"
  download_file "https://download.kiwix.org/zim/wikibooks/wikibooks_pt_all_maxi_2026-10.zim" "$ZIM_DIR/wikibooks_pt_all_maxi_2026-10.zim"
  download_file "https://download.kiwix.org/zim/wikiversity/wikiversity_pt_all_maxi_2026-10.zim" "$ZIM_DIR/wikiversity_pt_all_maxi_2026-10.zim"
}

download_ifixit() {
  echo "=== Baixando iFixit Reparos em Português (~3,4 GB) ==="
  download_file "https://download.kiwix.org/zim/ifixit/ifixit_pt_all_2026-03.zim" "$ZIM_DIR/ifixit_pt_all_2026-03.zim"
}

MODE="${1:---all}"
case "$MODE" in
  --map) download_map ;;
  --wiki-core) download_wiki_core ;;
  --wiki-full) download_wiki_full ;;
  --ifixit) download_ifixit ;;
  --all)
    download_map
    download_wiki_full
    ;;
  *)
    echo "Uso: sudo $0 [--all | --map | --wiki-core | --wiki-full | --ifixit]"
    exit 2
    ;;
esac

systemctl restart lemos-kiwix.service lemos-api.service 2>/dev/null || true
echo "Concluído! Verifique os acervos em http://127.0.0.1/biblioteca.html"
