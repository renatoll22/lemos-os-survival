/* Lemos OS Survival Edition v2.0 — Runtime Offline Compartilhado */
(function () {
  const root = document.documentElement;
  if (localStorage.getItem("lemos_noturno") === "1") {
    root.classList.add("modo-noturno");
  }

  function syncNightBtn() {
    const btn = document.getElementById("btn-noturno");
    if (!btn) return;
    const on = root.classList.contains("modo-noturno");
    btn.textContent = on ? "MODO NORMAL" : "VISÃO NOTURNA";
    btn.setAttribute("aria-pressed", on ? "true" : "false");
  }

  function tickClock() {
    const el = document.getElementById("relogio-topo");
    if (!el) return;
    const d = new Date();
    const loc = d.toLocaleTimeString("pt-BR", { hour12: false });
    const utc = d.toISOString().slice(11, 16) + "Z";
    el.textContent = loc + " · " + utc;
  }

  function applyHostLinks() {
    const host = location.hostname || "192.168.50.1";
    document.querySelectorAll("[data-host-text]").forEach((el) => {
      el.textContent = el.getAttribute("data-host-text").replaceAll("{HOST}", host);
    });
    document.querySelectorAll("[data-host-href]").forEach((el) => {
      el.setAttribute("href", el.getAttribute("data-host-href").replaceAll("{HOST}", host));
    });
  }

  async function refreshTelemetry() {
    try {
      const r = await fetch("/api/status", { cache: "no-store" });
      if (!r.ok) return;
      const d = await r.json();
      window.LEMOS_STATUS = d;

      const dotNet = document.getElementById("dot-rede");
      const lblNet = document.getElementById("lbl-rede");
      if (dotNet && lblNet) {
        if (d.rede.internet_online) {
          dotNet.className = "dot";
          lblNet.textContent = "LINK EXT OK · AP " + d.rede.ap_clientes + " CLI";
        } else {
          dotNet.className = "dot warn";
          lblNet.textContent = "OFFLINE · AP " + d.rede.ap_clientes + " CLI";
        }
      }

      const map = {
        temp: d.cpu_temp_c.toFixed(1) + " °C",
        load: "Load " + d.load_1m + " · " + d.cpu_freq_mhz + " MHz",
        ram: d.ram.used_mb + " / " + d.ram.total_mb + " MB",
        ram_sub: d.ram.avail_mb + " MB livres · ZRAM " + d.ram.zram_used_mb + " MB",
        sd: d.discos.sd.avail_gb + " GB livres",
        sd_sub: d.discos.sd.used_gb + " / " + d.discos.sd.total_gb + " GB (" + d.discos.sd.pct + "%)",
        hd: d.discos.externo.montado ? d.discos.externo.avail_gb + " GB livres" : "Desconectado",
        hd_sub: d.discos.externo.montado
          ? d.discos.externo.used_gb + " / " + d.discos.externo.total_gb + " GB (" + d.discos.externo.pct + "%)"
          : "Conecte o HD externo na USB",
        ap: d.rede.ap_clientes + " conectado(s)",
        ap_sub: d.rede.wlan1_ssid + " · Ch " + d.rede.wlan1_canal + " · " + d.rede.wlan1_ip,
        energia: d.energia.ok ? "5V Nominal" : "Subtensão (" + d.energia.throttled + ")",
        energia_sub: d.energia.mensagem,
        wiki: d.servicos.kiwix ? d.acervo.zims.length + " bases (" + d.acervo.zims_total_mb + " MB)" : "Offline",
        filmes: d.acervo.filmes_count + " títulos",
        uptime: "Uptime " + d.uptime,
        chat: d.chat_count + " recado(s)",
        checklist: d.checklist_done + "/" + d.checklist_total + " prontos",
        gps_texto: d.hardware.gps.texto,
        gps_coords: d.hardware.gps.lat + ", " + d.hardware.gps.lon,
        gps_fonte: d.hardware.gps.fonte,
        sdr: d.hardware.sdr.texto,
        casa_ip: d.rede.wlan0_ip || "sem Wi-Fi casa",
        casa_ssid: d.rede.wlan0_ssid || "desconectado",
      };

      document.querySelectorAll("[data-stat]").forEach((el) => {
        const key = el.getAttribute("data-stat");
        if (key in map) el.textContent = map[key];
      });

      const barRam = document.getElementById("bar-ram");
      if (barRam) barRam.style.width = Math.min(100, d.ram.pct) + "%";
      const barHd = document.getElementById("bar-hd");
      if (barHd) barHd.style.width = Math.min(100, d.discos.externo.pct) + "%";
      const barSd = document.getElementById("bar-sd");
      if (barSd) barSd.style.width = Math.min(100, d.discos.sd.pct) + "%";

      document.dispatchEvent(new CustomEvent("lemos:status", { detail: d }));
    } catch (_) {
      // Silencioso se API ainda estiver reiniciando
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const btn = document.getElementById("btn-noturno");
    if (btn) {
      btn.addEventListener("click", () => {
        root.classList.toggle("modo-noturno");
        localStorage.setItem("lemos_noturno", root.classList.contains("modo-noturno") ? "1" : "0");
        syncNightBtn();
      });
    }
    syncNightBtn();
    tickClock();
    setInterval(tickClock, 1000);
    applyHostLinks();
    refreshTelemetry();
    setInterval(refreshTelemetry, 10000);
  });
})();
