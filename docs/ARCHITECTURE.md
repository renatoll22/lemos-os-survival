# Arquitetura Técnica — Lemos OS Survival Edition v3.0

## Visão Geral dos Componentes

```text
[Celular / PC na rede LEMOS-SURVIVAL (192.168.50.1) ou LAN]
        │
        ▼ (Porta 80 HTTP — gzip, cache estáticos, zero access_log no SD)
     [Nginx]
        ├── /                  ──► Portal estático HTML/CSS/JS (/var/www/lemos-os)
        ├── /mapa/brasil.pmtiles ► HTTP 206 Partial Content (streaming sob demanda de tiles)
        ├── /wiki/             ──► Proxy 127.0.0.1:8081 [kiwix-serve] + sub_filter (tema escuro)
        ├── /api/              ──► Proxy 127.0.0.1:8765 [lemos-api.py] (Python stdlib)
        │                            ├── Telemetria ao vivo (cache 3s)
        │                            ├── Motor A* Offline (/var/lib/lemos-os/road_graph.json.gz)
        │                            ├── Chat + Áudio / Checklist / Waypoints / Rotas / Família (JSON atômico)
        │                            ├── Cofre de Arquivos & Estante PDF (/mnt/externo)
        │                            └── Controle do sistema protegido por PIN (/etc/lemos-os/pin)
        └── /filmes/ /videos/  ──► Streaming HTTP do HD Externo (restrito a redes RFC1918)
```

## Orçamento de Memória (Medido em Raspberry Pi 3B — 868 MiB + ZRAM 867 MiB)
- **Nginx:** ~15 MB
- **Kiwix (`kiwix-serve`, 6 arquivos ZIM / 1,76 GB):** ~95–130 MB (`MemoryMax=220M`)
- **Backend `lemos-api.py` (com grafo OSM de 115 mil cruzamentos carregado sob demanda):** ~73 MB (`MemoryMax=140M`)
- **Samba (`smbd`) + MiniDLNA (`minidlnad`):** ~48 MB
- **Uso total com Desktop LXDE ativo:** ~300–390 MB (~480–575 MB livres)
- **Uso total em Modo Emergência (`sudo lemos-emergencia`, sem LXDE):** ~160–220 MB

## Otimizações para Cartão microSD e Rede
- **ZRAM (`zstd`) + sysctl:** `vm.swappiness=100`, `vm.page-cluster=0`, `vm.vfs_cache_pressure=50`, `vm.dirty_writeback_centisecs=1500`.
- **Rede:** TCP `bbr` + `fq`, Wi-Fi `power_save=off`, `IPQoS none` no `sshd` (previne congelamento de pacotes SSH em APs com WMM).
- **Logs mínimos:** `journald` limitado a 20 MB com sincronização a cada 5 min; Nginx sem `access_log`.
- **Timers sem desgaste:** `lemos-ap-usb` faz saída imediata sem regravar perfis do NetworkManager quando o AP já está ativo; `lemos-midia` checa apenas `/dev/disk/by-label/LEMOS-DATA`.
