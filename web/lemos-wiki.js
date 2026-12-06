/* Lemos OS Survival Edition v2.0 — Barra de Navegacao e Tema para /wiki/ */
(function () {
  const root = document.documentElement;

  function applyModes() {
    if (localStorage.getItem("lemos_noturno") === "1") {
      root.classList.add("modo-noturno");
    } else {
      root.classList.remove("modo-noturno");
    }
    if (localStorage.getItem("lemos_wiki_claro") === "1") {
      root.classList.add("wiki-claro");
    } else {
      root.classList.remove("wiki-claro");
    }
  }
  applyModes();

  function buildBar() {
    if (document.getElementById("lemos-wiki-bar")) return;
    const bar = document.createElement("div");
    bar.id = "lemos-wiki-bar";
    bar.innerHTML =
      '<div class="lwb-inner">' +
        '<a class="lwb-btn lwb-primary" href="/">← Lemos OS</a>' +
        '<a class="lwb-btn" href="/biblioteca.html">Biblioteca</a>' +
        '<a class="lwb-btn" href="/wiki/">Bases ZIM</a>' +
        '<form class="lwb-search" action="/wiki/search" method="get">' +
          '<input class="lwb-input" type="search" name="pattern" placeholder="Buscar na Wikipédia offline..." required>' +
          '<button class="lwb-btn" type="submit">Buscar</button>' +
        '</form>' +
        '<button type="button" class="lwb-btn" id="lwb-tema">TEMA CLARO</button>' +
        '<button type="button" class="lwb-btn" id="lwb-noturno">VISÃO NOTURNA</button>' +
      '</div>';

    document.body.prepend(bar);

    const btnTema = document.getElementById("lwb-tema");
    const btnNot = document.getElementById("lwb-noturno");

    function syncLabels() {
      const claro = root.classList.contains("wiki-claro");
      const not = root.classList.contains("modo-noturno");
      btnTema.textContent = claro ? "TEMA ESCURO" : "TEMA CLARO";
      btnNot.textContent = not ? "MODO NORMAL" : "VISÃO NOTURNA";
    }
    syncLabels();

    btnTema.addEventListener("click", () => {
      const next = !root.classList.contains("wiki-claro");
      localStorage.setItem("lemos_wiki_claro", next ? "1" : "0");
      if (next) localStorage.setItem("lemos_noturno", "0");
      applyModes();
      syncLabels();
    });

    btnNot.addEventListener("click", () => {
      const next = !root.classList.contains("modo-noturno");
      localStorage.setItem("lemos_noturno", next ? "1" : "0");
      if (next) localStorage.setItem("lemos_wiki_claro", "0");
      applyModes();
      syncLabels();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", buildBar);
  } else {
    buildBar();
  }
})();
