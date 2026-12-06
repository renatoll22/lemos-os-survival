# Lemos OS // Survival Edition v3.0

[![License: MIT](https://img.shields.io/badge/License-MIT-f0a830.svg)](LICENSE)
[![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-3B%20%7C%204%20%7C%205%20%7C%20Zero%202W-4ade80.svg)](#hardware-recomendado)
[![100% Offline](https://img.shields.io/badge/Modo-100%25%20Offline-60a5fa.svg)](#principais-recursos-100-offline)
[![Release](https://img.shields.io/badge/Vers%C3%A3o-v3.0.0-f0a830.svg)](https://github.com/renatoll22/lemos-os-survival/releases)

![Lemos OS Survival Edition Wallpaper](docs/wallpaper-preview.png)

> **Central autônoma de sobrevivência 100% offline para Raspberry Pi** — projetada para manter conhecimento humano, mapas vetoriais com cálculo real de rotas de deslocamento, triagem médica, comunicação local por texto e voz, cofre de documentos e acervo de mídia funcionando **mesmo em queda global da internet e da telefonia celular**.

*(English summary below — scroll down for quick overview.)*

---

## Por que este projeto existe?

Em uma pane prolongada de energia, internet ou operadoras celulares, um **Raspberry Pi 3/4/5** ligado a um power bank, bateria 12V ou pequeno painel solar cria sua própria rede Wi-Fi (`LEMOS-SURVIVAL`) com **portal cativo automático**. Qualquer celular ou notebook que se conecta recebe acesso imediato, direto pelo navegador — sem instalar nenhum aplicativo e sem gastar 1 byte de internet — a toda uma infraestrutura de sobrevivência.

---

## Principais Recursos (100% Offline)

### 1. Mapa Vetorial Completo & Roteamento Real de Deslocamento (`/mapa.html`)
- **Mapa completo do Brasil offline** (2,0 GB *PMTiles Shortbread*, zoom 0–14 com 26 camadas: rodovias BR/estaduais, ruas locais, ferrovias, rios, represas, prédios, hospitais, farmácias, postos de combustível, polícia, bombeiros e aeroportos).
- **Motor de Rotas A\* Offline (OpenStreetMap):** calcula rotas reais pelas rodovias e avenidas em milissegundos no próprio Raspberry Pi 3 (~8–650 ms, sem depender de servidores pesados):
  - **4 modos:** *Mais Rápida (BR/Estaduais)*, *Evitar Grandes Rodovias (Secundárias / Desvio)*, *Mais Curta* e *Desenho de Trilha / Desvio Manual*.
  - **Desvio automático de bloqueios:** qualquer ponto marcado como **Perigo / Bloqueio** é evitado automaticamente no traçado.
  - **Logística automática:** distância real (`km`), lista das rodovias do trajeto, tempo estimado (carro, bicicleta e a pé), combustível estimado (`L`), água recomendada a pé (`L`), azimute, **salvar rotas no Pi** e **exportar `.GPX`**.
  - Inclui `scripts/build-road-graph.py` para qualquer pessoa gerar a malha rodoviária da **sua própria cidade/estado/país**.
- **Busca offline dos 5.570 municípios do Brasil** (IBGE).
- **Pontos Táticos Compartilhados (Waypoints):** marque *Ponto de Encontro*, *Hospital*, *Água/Nascente*, *Abrigo*, *Suprimentos* ou *Perigo/Bloqueio* sincronizados entre todos os celulares da rede.
- **Efemérides Solares & Lunares (100% matemático offline):** nascer do sol, meio-dia solar, pôr do sol, horas de luz (planejamento de marcha e carga solar) e fase/iluminação da lua.

### 2. Emergência & Primeiros Socorros Interativos (`/emergencia.html`)
- **Triagem rápida pensada para uso sob estresse:** abas grandes passo a passo para *Parada Cardíaca (RCP)*, *Hemorragia / Torniquete*, *Queimadura*, *Engasgo (Adulto e Bebê)*, *Desidratação / Soro Caseiro OMS*, *Picadas Peçonhentas* e *Hipotermia / Insolação*.
- **Metrônomo de RCP (110 bpm):** pulso sonoro + visual em tempo real com contador de ciclos de 30 compressões.
- **Cronômetro de Torniquete** (grava o horário exato de aplicação) e **Timer de 20 minutos** para resfriamento de queimaduras.
- **5 Nós Essenciais de Campo** e **Sinais Terra-Ar Internacionais** desenhados em SVG leve (zero dependências externas).

### 3. Enciclopédia e Biblioteca Offline (`/wiki/` e `/biblioteca.html`)
- **Servidor Kiwix integrado** com injeção automática de **tema escuro tático de alto contraste + barra do Lemos OS** (compatível com tema claro e Modo Visão Noturna).
- Script pronto (`scripts/download-assets.sh`) para baixar acervos em português:
  - **Wikipédia Medicina c/ imagens** (~281 MB)
  - **Wikipédia Principal PT** (~1,0 GB — ciência, química, física, elétrica, mecânica, engenharia)
  - **Wikilivros c/ imagens** (~162 MB) e **Wikiversidade c/ imagens** (~97 MB)
  - **Wikipédia História** (~132 MB) e **Geografia** (~40 MB)
  - **Opcional:** **iFixit Reparos em Português** (~3,4 GB)
- **8 Manuais Rápidos gravados direto no cartão:** Primeiros Socorros, Água Potável, Abrigo, Energia & Solar, Comunicação RF, Agricultura & Sementes, Eletrônica Básica e Manutenção.

### 4. Comunicação Local, Documentos & Contingência Familiar
- **Chat & Recados de Voz (`/chat.html`):** mensagens, alertas urgentes (`URGENTE`, `RECURSOS`, `CHECK-IN`) e **recados de voz curtos** entre celulares na rede local sem operadora.
- **Kit de Sobrevivência (`/ferramentas.html`):** Sinalizador **S.O.S & Código Morse** (áudio 700 Hz + flash na tela), Calculadora de **Purificação de Água** (cloro padrão Brasil 2%–2,5% e 5%–6% + fervura por altitude), Calculadora de **Autonomia de Bateria/Solar**, **Checklist Sincronizado** na rede, tabela de **Frequências de Emergência** (PX Canal 9, VHF Marítimo Canal 16, Aviação 121,5 MHz, Radioamador, FRS), **Alfabeto Fonético NATO** e conversor de unidades.
- **Cofre de Arquivos & Estante de Livros PDF (`/cofre.html`):** envie e baixe fotos, receitas médicas, documentos e manuais PDF (até 60 MB/arquivo) direto pelo navegador.
- **Ficha da Família (`/familia.html`):** tipo sanguíneo, alergias, medicamentos contínuos e **Pontos de Encontro (A, B e C)** integrados ao roteador do mapa.
- **Mídia Local & DLNA (`/midia.html`):** filmes/vídeos do HD externo no navegador, Smart TV (`minidlna`) e Windows (`smbd` + `wsdd2`).

### 5. Design Tático & Engenharia para Raspberry Pi
- **Modo Visão Noturna (filtro vermelho):** um clique no topo de qualquer página preserva a visão noturna e reduz consumo em telas OLED durante apagões.
- **Painel de Controle Protegido por PIN (`/sistema.html`):** alterne entre **Modo Emergência** (desliga o desktop gráfico para economizar bateria e ~215 MB de RAM mantendo todos os serviços offline ativos) e **Modo Normal**, sintonize rádio FM via **RTL-SDR USB** ou desligue com segurança.
- **Portal Cativo + NTP Local (`dnsmasq` + `chrony`):** ao conectar no Wi-Fi `LEMOS-SURVIVAL`, o celular abre o portal automaticamente (`http://192.168.50.1` ou `http://lemos.local`) e mantém o relógio sincronizado mesmo sem internet.
- **Otimizado para longevidade do cartão microSD e baixa RAM:** roda completo em **~290–390 MB de RAM** em um **Raspberry Pi 3B (1 GB)** com `zram-zstd`, **TCP BBR**, `IPQoS none` no SSH (evita travamentos WMM no Wi-Fi), `journald` limitado a 20 MB, Nginx com gzip + `access_log off` e timers inteligentes sem escritas repetidas no SD.

---

## Hardware Recomendado

| Item | Mínimo | Recomendado |
|---|---|---|
| **Placa** | Raspberry Pi 3B / Zero 2 W (1 GB RAM) | Raspberry Pi 3B+ / 4 / 5 |
| **Cartão microSD** | 16 GB (Classe 10 / A1) | 32 GB ou 64 GB (A2 / High Endurance) |
| **Alimentação** | Fonte 5V 2,5A | Fonte 5V 3A + Hub USB alimentado (se usar HD externo) |
| **Wi-Fi Secundário (opcional)** | — | Adaptador Wi-Fi USB (mantém Wi-Fi da casa + AP `LEMOS-SURVIVAL` juntos) |
| **Extras opcionais** | — | HD externo USB, GPS USB (`gpsd`), RTL-SDR USB (`rtl_fm`), RTC DS3231 |

---

## Instalação Rápida (Raspberry Pi OS Bookworm / Trixie)

```bash
# 1. Clone o repositório no Raspberry Pi
git clone https://github.com/renatoll22/lemos-os-survival.git
cd lemos-os-survival

# 2. Instale o sistema base, Nginx, Kiwix, API e otimizações
sudo chmod +x install.sh scripts/*.sh
sudo ./install.sh

# 3. Configure sua cidade, coordenadas da base, nome/senha do AP e PIN
sudo nano /etc/lemos-os/config.env
sudo systemctl restart lemos-api.service

# 4. Baixe o mapa completo do Brasil (2,0 GB) + Wikipédia/Wikilivros offline (~1,8 GB)
sudo /opt/lemos-os/scripts/download-assets.sh --all
# Opções separadas: --map | --wiki-core | --wiki-full | --ifixit

# 5. Gere a malha rodoviária A* offline centrada na sua cidade
sudo python3 /opt/lemos-os/scripts/build-road-graph.py
sudo systemctl restart lemos-api.service
```

> **Segurança:** após a instalação, altere `AP_PASS` em `/etc/lemos-os/config.env` e o `PIN` padrão (`1234`) diretamente em `/sistema.html`!

---

## Estrutura do Projeto

```text
├── install.sh                 # Instalador completo para Raspberry Pi OS / Debian
├── config.env.example         # Modelo de configuração local (base, AP Wi-Fi, PIN)
├── backend/lemos-api.py       # API Python (stdlib) — telemetria, A* routing, chat, cofre, família
├── web/                       # Portal tático 100% offline (HTML/CSS/JS + 5.570 cidades IBGE)
├── scripts/
│   ├── download-assets.sh     # Baixa PMTiles Brasil, fontes offline e pacotes Kiwix ZIM
│   ├── build-road-graph.py    # Gera grafo rodoviário A* offline para qualquer região do OSM
│   ├── generate-media-catalog.py  # Indexa filmes do HD externo em catalogo-filmes.html
│   └── generate-wallpaper.py  # Gera papel de parede tático personalizado
├── system/                    # Serviços systemd, Nginx, sysctl, journald, SSH, Portal Cativo, NTP, MOTD
└── docs/ARCHITECTURE.md       # Arquitetura detalhada, orçamento de RAM e modelo de segurança
```

---

## English Summary

**Lemos OS Survival Edition v3.0** is an open-source, 100% offline-ready survival operating environment designed for Raspberry Pi (runs smoothly even on a 1 GB Pi 3B). In the event of a global internet or cellular outage, it broadcasts a captive-portal Wi-Fi hotspot (`LEMOS-SURVIVAL`) serving:
- Full **offline vector maps** (PMTiles + MapLibre GL) with a **custom Python A\* highway router** (`<15 MB` graph, obstacle avoidance, GPX export) and **offline solar/lunar ephemeris**.
- **Interactive First Aid Triage** with a **110 BPM CPR metronome**, tourniquet timer, WHO ORS calculator, and inline SVG survival knots & ground-to-air rescue signals.
- **Offline Wikipedia, Wikibooks & Wikiversity** via Kiwix with an injected high-contrast dark Survival theme & Night-Vision Red Mode.
- **Offline LAN Text + Voice Chat**, **Browser File Vault & PDF Bookshelf**, **Family Emergency Profiles**, **Morse S.O.S Audio/Flash**, **Water & Battery Calculators**, **PIN-protected Low-Power/SDR controls**, and **local Chrony NTP**.

---

## Licença & Aviso Importante

Distribuído sob licença **MIT** (veja [LICENSE](LICENSE)).

*Aviso: Os guias médicos e ferramentas de sobrevivência têm caráter estritamente informativo para contingência offline e não substituem atendimento médico profissional ou serviços oficiais de emergência sempre que disponíveis.*
""",Overwrite:true,Path: