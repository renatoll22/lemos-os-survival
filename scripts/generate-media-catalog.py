#!/usr/bin/env python3
"""Escaneia /mnt/externo/Filmes e gera /var/www/lemos-os/catalogo-filmes.html pesquisável com filtros por formato."""
from html import escape
from pathlib import Path
from urllib.parse import quote
import re

WEB_ROOT = Path("/var/www/lemos-os")
FILMES_DIR = Path("/mnt/externo/Filmes")
CFG = Path("/etc/lemos-os/config.env")
if CFG.exists():
    for line in CFG.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith("WEB_ROOT="):
            WEB_ROOT = Path(line.split("=", 1)[1].strip().strip('"'))
        elif line.startswith("MEDIA_MOUNT="):
            FILMES_DIR = Path(line.split("=", 1)[1].strip().strip('"')) / "Filmes"

EXTS = {".mp4", ".mkv", ".avi", ".m4v", ".webm", ".mpg", ".mpeg"}
itens = []
if FILMES_DIR.exists():
    for p in FILMES_DIR.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in EXTS:
            continue
        if "trailer" in p.name.lower():
            continue
        rel = p.relative_to(FILMES_DIR).as_posix()
        itens.append((p.parent.name, p.stem, "/filmes/" + quote(rel), p.suffix.lower(), p.stat().st_size))

itens.sort(key=lambda x: (x[0].lower(), x[1].lower()))
cards = []
for pasta, nome, url, ext, size in itens:
    gb = size / (1024 ** 3)
    cards.append(
        f'<a class="bloco" href="{escape(url, quote=True)}"><em>{escape(pasta)}</em>'
        f'<h2>{escape(nome)}</h2><p>{escape(ext[1:].upper())} · {gb:.1f} GB</p><b>Abrir</b></a>'
    )

idx = (WEB_ROOT / "index.html").read_text(encoding="utf-8")
head_part = re.search(r"^(.*?)<main>", idx, re.S).group(1)
head_part = re.sub(r"<title>.*?</title>", "<title>Catálogo de Filmes — Lemos OS Survival</title>", head_part)
head_part = head_part.replace('class="ativo" href="/"', 'href="/"').replace('href="/midia.html"', 'class="ativo" href="/midia.html"')

body = f"""<main>
  <section class="hero">
    <div class="hero-box">
      <div class="kicker">HD EXTERNO · STREAMING LOCAL</div>
      <h1>{len(itens)} vídeos no acervo</h1>
      <p class="lede">MP4 reproduz direto no navegador. MKV e AVI abrem no VLC, celular ou Smart TV (DLNA).</p>
    </div>
    <aside class="lugar"><span>EXIBINDO</span><strong id="cat-count">{len(itens)} títulos</strong><p><a href="/midia.html" style="color:var(--accent);text-decoration:underline">← Voltar para Mídia</a></p></aside>
  </section>
  <div class="filtros">
    <input id="busca" type="search" placeholder="Procurar filme ou série..." style="max-width:420px">
    <button type="button" class="chip-btn ativo" data-ext="">Todos</button>
    <button type="button" class="chip-btn" data-ext="MP4">MP4</button>
    <button type="button" class="chip-btn" data-ext="MKV">MKV</button>
    <button type="button" class="chip-btn" data-ext="AVI">AVI</button>
  </div>
  <section class="grade" id="lista">
{chr(10).join(cards)}
  </section>
  <footer><span>Lemos OS Survival Edition v3.0 · Acervo Local</span><span class="mono" data-stat="uptime">Uptime --</span></footer>
</main>
<script src="/lemos-ui.js"></script>
<script>
const busca = document.getElementById("busca"), counter = document.getElementById("cat-count");
const cards = Array.from(document.querySelectorAll("#lista .bloco"));
let extFiltro = "";
function filtrar() {{
  const q = busca.value.toLocaleLowerCase("pt-BR").trim();
  let vis = 0;
  for (const el of cards) {{
    const t = el.innerText.toLocaleLowerCase("pt-BR");
    const show = (!q || t.includes(q)) && (!extFiltro || t.includes(extFiltro.toLowerCase() + " ·"));
    el.style.display = show ? "" : "none";
    if (show) vis++;
  }}
  counter.textContent = vis + " título(s)";
}}
busca.addEventListener("input", filtrar);
document.querySelectorAll(".chip-btn").forEach((b) => b.addEventListener("click", () => {{
  document.querySelectorAll(".chip-btn").forEach((x) => x.classList.remove("ativo"));
  b.classList.add("ativo"); extFiltro = b.dataset.ext; filtrar();
}}));
</script></body></html>"""

(WEB_ROOT / "catalogo-filmes.html").write_text(head_part + body, encoding="utf-8")
print(f"Catálogo gerado com {len(itens)} vídeos em {WEB_ROOT / 'catalogo-filmes.html'}")
