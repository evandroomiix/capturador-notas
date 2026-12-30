/* Capturador de Notas e DANFE — Lojas Nordestina (v2.0 Web UI) */
const fmtBRL = (v) => Number(v || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
let tipoAtual = "FORNECEDOR";
let notas = [];
let notaSel = null;
let updateInfo = null;
let updatePollTimer = null;

document.addEventListener("DOMContentLoaded", () => {
  if (window.lucide) lucide.createIcons();
  initThemeToggle();
  carregarInit();

  document.getElementById("tab-fornec").addEventListener("click", () => trocarModo("FORNECEDOR"));
  document.getElementById("tab-cliente").addEventListener("click", () => trocarModo("CLIENTE"));
  document.getElementById("tab-danfe").addEventListener("click", () => {
    if (notaSel) visualizarDanfe();
    else showMsg("Selecione uma nota primeiro.");
  });
  document.getElementById("btnVoltarNotas").addEventListener("click", () => mostrarPainel("panel-notas"));

  document.getElementById("selDias").addEventListener("change", (e) => {
    const custom = e.target.value === "CUSTOM";
    document.getElementById("dtInicio").hidden = !custom;
    document.getElementById("dtFim").hidden = !custom;
    if (!custom) buscarNotas();
  });
  document.getElementById("selFilial").addEventListener("change", buscarNotas);
  document.getElementById("selOperacao").addEventListener("change", buscarNotas);

  const inp = document.getElementById("buscaNota");
  let t = null;
  document.getElementById("btnBuscar").addEventListener("click", () => { clearTimeout(t); buscarNotas(); });
  inp.addEventListener("input", () => { clearTimeout(t); t = setTimeout(buscarNotas, 220); });
  inp.addEventListener("keydown", (e) => { if (e.key === "Enter") { clearTimeout(t); buscarNotas(); } });

  document.getElementById("btnVisualizar").addEventListener("click", visualizarDanfe);
  document.getElementById("btnBaixar").addEventListener("click", baixarDanfe);
  document.getElementById("btnBaixarDanfeTab").addEventListener("click", baixarDanfe);
  document.getElementById("btnCopiar").addEventListener("click", copiarChave);
  document.getElementById("btnExcel").addEventListener("click", exportarExcel);

  initUpdater();
});

function initThemeToggle() {
  const meta = document.querySelector('meta[name="color-scheme"]');
  document.getElementById("btnThemeToggle")?.addEventListener("click", () => {
    const sysDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    const current = meta.content === "light dark" ? (sysDark ? "dark" : "light") : meta.content;
    const target = current === "dark" ? "light" : "dark";
    const sysScheme = sysDark ? "dark" : "light";
    try {
      if (target === sysScheme) { localStorage.removeItem("color-scheme"); meta.content = "light dark"; }
      else { localStorage.setItem("color-scheme", target); meta.content = target; }
    } catch (e) { meta.content = target; }
  });
}

function showMsg(msg, isErr = true) {
  const el = document.getElementById("statusBanner");
  el.style.display = msg ? "block" : "none";
  el.textContent = msg || "";
  el.style.borderColor = isErr ? "" : "var(--success)";
  el.style.color = isErr ? "" : "var(--success)";
  el.style.background = isErr ? "" : "var(--success-bg)";
}

function mostrarPainel(id) {
  document.getElementById("panel-notas").hidden = id !== "panel-notas";
  document.getElementById("panel-danfe").hidden = id !== "panel-danfe";
}

function trocarModo(tipo) {
  tipoAtual = tipo;
  document.getElementById("tab-fornec").setAttribute("aria-selected", tipo === "FORNECEDOR" ? "true" : "false");
  document.getElementById("tab-cliente").setAttribute("aria-selected", tipo === "CLIENTE" ? "true" : "false");
  document.getElementById("tab-danfe").setAttribute("aria-selected", "false");
  document.getElementById("selOperacao").hidden = tipo !== "FORNECEDOR";
  document.getElementById("colParte").textContent = tipo === "FORNECEDOR" ? "Fornecedor / Razão Social" : "Cliente / Razão Social";
  document.getElementById("lblTituloLista").textContent =
    tipo === "FORNECEDOR"
      ? "Notas de Fornecedores (Compras) — clique para selecionar, duplo clique para abrir DANFE"
      : "Notas de Clientes (Vendas) — clique para selecionar, duplo clique para abrir DANFE";
  mostrarPainel("panel-notas");
  buscarNotas();
}

async function carregarInit() {
  try {
    const res = await fetch("/api/init");
    const d = await res.json();
    if (d.app_version) {
      const lblVer = document.getElementById("lblAppVersion");
      if (lblVer) lblVer.textContent = `v${d.app_version}`;
    }
    const selF = document.getElementById("selFilial");
    selF.innerHTML = `<option value="">TODAS AS FILIAIS</option>` + (d.filiais || []).map((f) => `<option value="${f.id}">${f.nome}</option>`).join("");
    const selO = document.getElementById("selOperacao");
    selO.innerHTML = `<option value="">Todas Operações</option>` + (d.operacoes || []).map((o) => `<option value="${o.id}">${o.nome}</option>`).join("");
    if (d.usuario && d.usuario.filial_padrao) {
      selF.value = d.usuario.filial_padrao;
    }
    buscarNotas();
  } catch (e) {}
}

async function buscarNotas() {
  showMsg("");
  notaSel = null;
  ["btnVisualizar", "btnBaixar", "btnCopiar"].forEach((id) => { document.getElementById(id).disabled = true; });
  const filial = document.getElementById("selFilial").value;
  const op = document.getElementById("selOperacao").value;
  const diasVal = document.getElementById("selDias").value;
  const q = document.getElementById("buscaNota").value;
  let qs = `tipo=${tipoAtual}&filial=${encodeURIComponent(filial)}&operacao=${encodeURIComponent(op)}&q=${encodeURIComponent(q)}`;
  if (diasVal === "CUSTOM") {
    qs += `&inicio=${encodeURIComponent(document.getElementById("dtInicio").value)}&fim=${encodeURIComponent(document.getElementById("dtFim").value)}`;
  } else {
    qs += `&dias=${encodeURIComponent(diasVal)}`;
  }
  try {
    const res = await fetch(`/api/notas?${qs}`);
    const d = await res.json();
    if (!d.ok) throw new Error(d.error);
    notas = d.notas || [];
    document.getElementById("lblQtdNotas").textContent = `${notas.length} nota(s)`;
    document.getElementById("tbodyNotas").innerHTML = notas.map((n, idx) => {
      const filial = n.filial_nome || n.filial_cod || n.filial || "";
      const emissao = n.data_emissao || n.emissao || "";
      const numero = n.numero_nota || n.numero || "";
      const op = n.operacao_cod ? `${n.operacao_cod}${n.operacao_desc ? " - " + n.operacao_desc : ""}` : (n.operacao || "");
      const nome = n.nome_parceiro || n.fornecedor || n.cliente || n.razao_social || "";
      const doc = n.documento_parceiro || n.cnpj || n.cpf || n.cnpj_cpf || "";
      const val = n.valor_total ?? n.valor ?? 0;
      const chave = n.chave_nfe || n.chave_acesso || n.chave || "";
      return `
        <tr style="cursor:pointer;" onclick="selecionarNota(${idx}, this)" ondblclick="selecionarNota(${idx}, this); visualizarDanfe();">
          <td class="tabular">${filial}</td>
          <td class="tabular">${emissao}</td>
          <td class="tabular"><strong>${numero}</strong></td>
          <td class="tabular">${op}</td>
          <td><strong>${nome}</strong></td>
          <td class="tabular">${doc}</td>
          <td class="num"><strong>${fmtBRL(val)}</strong></td>
          <td class="tabular" style="font-size:11px;">${chave}</td>
        </tr>`;
    }).join("");
  } catch (e) { showMsg(e.message); }
}

window.selecionarNota = function (idx, tr) {
  notaSel = notas[idx] || null;
  document.querySelectorAll("#tbodyNotas tr").forEach((r) => { r.style.background = ""; });
  if (tr) tr.style.background = "var(--primary-soft)";
  ["btnVisualizar", "btnBaixar", "btnCopiar"].forEach((id) => { document.getElementById(id).disabled = !notaSel; });
};

function getChaveInterna(n) {
  return n.chave_interna || n.c_chave || n.id || n.chave_acesso || "";
}

window.visualizarDanfe = function () {
  if (!notaSel) return;
  const ci = getChaveInterna(notaSel);
  document.getElementById("lblDanfeTitulo").textContent = `DANFE — Nota ${notaSel.numero || notaSel.numero_nota || ci}`;
  document.getElementById("iframeDanfe").src = `/api/danfe/pdf?chave_interna=${encodeURIComponent(ci)}&tipo=${tipoAtual}&t=${Date.now()}`;
  mostrarPainel("panel-danfe");
};

async function baixarDanfe() {
  if (!notaSel) return;
  const ci = getChaveInterna(notaSel);
  lnShowExportOverlay("Gerando DANFE em PDF...", "Aguarde enquanto preparamos o documento.");
  try {
    const res = await fetch(`/api/danfe/pdf?chave_interna=${encodeURIComponent(ci)}&tipo=${tipoAtual}&download=1`);
    if (!res.ok) {
      let msg = `Falha ao gerar DANFE (${res.status}).`;
      try { const d = await res.json(); if (d?.error) msg = d.error; } catch {}
      throw new Error(msg);
    }
    await lnDownloadResponse(res, `DANFE_${ci}.pdf`);
  } catch (e) { showMsg(e.message); }
  finally { lnHideExportOverlay(); }
}

async function copiarChave() {
  if (!notaSel) return;
  const chave = notaSel.chave_acesso || notaSel.chave_nfe || notaSel.chave || "";
  if (!chave) return showMsg("Nota sem chave de acesso.");
  try {
    await navigator.clipboard.writeText(chave);
    showMsg(`Chave copiada: ${chave}`, false);
  } catch (e) { showMsg("Não foi possível copiar para a área de transferência."); }
}

async function exportarExcel() {
  if (!notas.length) return showMsg("Nenhuma nota listada para exportar.");
  lnShowExportOverlay("Gerando Excel...", "Aguarde enquanto preparamos a planilha.");
  try {
    const res = await fetch("/api/excel", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notas, tipo: tipoAtual }),
    });
    if (!res.ok) throw new Error((await res.json()).error || "Erro ao exportar Excel");
    await lnDownloadResponse(res, `Notas_${tipoAtual}.xlsx`);
  } catch (e) { showMsg(e.message); }
  finally { lnHideExportOverlay(); }
}

/* ==========================================================================
   AUTO-UPDATER (GitHub Releases)
   ========================================================================== */
function initUpdater() {
  const btnCheck = document.getElementById("btnCheckUpdate");
  const btnPill = document.getElementById("btnUpdatePill");
  const btnClose = document.getElementById("btnCloseUpdateDlg");
  const btnLater = document.getElementById("btnUpdateLater");
  const btnNow = document.getElementById("btnUpdateNow");
  const dlg = document.getElementById("dlgUpdate");

  btnCheck?.addEventListener("click", () => verificarAtualizacao(true));
  btnPill?.addEventListener("click", () => abrirModalAtualizacao());
  btnClose?.addEventListener("click", () => dlg?.close());
  btnLater?.addEventListener("click", () => dlg?.close());
  btnNow?.addEventListener("click", iniciarAtualizacao);

  // Checa automaticamente ao abrir e depois a cada 30 minutos
  setTimeout(() => verificarAtualizacao(false), 1800);
  setInterval(() => verificarAtualizacao(false), 30 * 60 * 1000);
}

async function verificarAtualizacao(manual = false) {
  try {
    const res = await fetch("/api/update/check");
    const d = await res.json();
    if (d.current_version) {
      const lblVer = document.getElementById("lblAppVersion");
      if (lblVer) lblVer.textContent = `v${d.current_version}`;
    }
    if (!d.ok) {
      if (manual) showMsg(d.error || "Não foi possível verificar atualizações.");
      return;
    }
    if (d.has_update) {
      updateInfo = d;
      const pill = document.getElementById("btnUpdatePill");
      const lblPill = document.getElementById("lblUpdatePill");
      if (pill && lblPill) {
        lblPill.textContent = `Atualizar p/ v${d.latest_version}`;
        pill.hidden = false;
      }
      abrirModalAtualizacao();
    } else if (manual) {
      showMsg(`Você já está na versão mais recente (v${d.current_version}).`, false);
    }
  } catch (e) {
    if (manual) showMsg("Erro ao consultar servidor de atualizações.");
  }
}

function abrirModalAtualizacao() {
  if (!updateInfo) return;
  const dlg = document.getElementById("dlgUpdate");
  if (!dlg) return;

  document.getElementById("lblUpdateCurrent").textContent = `v${updateInfo.current_version}`;
  document.getElementById("lblUpdateNew").textContent = `v${updateInfo.latest_version}`;

  const notesBox = document.getElementById("boxUpdateNotes");
  const notesText = document.getElementById("lblUpdateNotes");
  if (updateInfo.notes) {
    notesText.textContent = updateInfo.notes;
    notesBox.hidden = false;
  } else {
    notesBox.hidden = true;
  }

  document.getElementById("boxUpdateError").hidden = true;
  document.getElementById("boxUpdateError").textContent = "";
  if (window.lucide) lucide.createIcons();

  if (!dlg.open) dlg.showModal();
}

async function iniciarAtualizacao() {
  if (!updateInfo) return;
  const btnNow = document.getElementById("btnUpdateNow");
  const btnLater = document.getElementById("btnUpdateLater");
  const errBox = document.getElementById("boxUpdateError");
  const progBox = document.getElementById("boxUpdateProgress");

  btnNow.disabled = true;
  btnLater.disabled = true;
  errBox.hidden = true;
  progBox.hidden = false;
  document.getElementById("lblUpdateStatus").textContent = "Iniciando download...";
  document.getElementById("lblUpdatePct").textContent = "0%";
  document.getElementById("barUpdateProgress").style.width = "0%";

  try {
    const res = await fetch("/api/update/install", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        download_url: updateInfo.download_url,
        target_version: updateInfo.latest_version,
      }),
    });
    const d = await res.json();
    if (!d.ok) throw new Error(d.error || "Não foi possível iniciar a atualização.");
    iniciarPollingAtualizacao();
  } catch (e) {
    errBox.textContent = e.message;
    errBox.hidden = false;
    btnNow.disabled = false;
    btnLater.disabled = false;
  }
}

function iniciarPollingAtualizacao() {
  if (updatePollTimer) clearInterval(updatePollTimer);
  const btnNow = document.getElementById("btnUpdateNow");
  const btnLater = document.getElementById("btnUpdateLater");
  const errBox = document.getElementById("boxUpdateError");

  updatePollTimer = setInterval(async () => {
    try {
      const res = await fetch("/api/update/status");
      const st = await res.json();
      const pct = Math.max(0, Math.min(100, Number(st.progress || 0)));
      document.getElementById("lblUpdatePct").textContent = `${pct}%`;
      document.getElementById("barUpdateProgress").style.width = `${pct}%`;
      if (st.message) {
        document.getElementById("lblUpdateStatus").textContent = st.message;
      }
      if (st.status === "ready_to_restart") {
        clearInterval(updatePollTimer);
        updatePollTimer = null;
        document.getElementById("lblUpdateStatus").textContent = "Atualização concluída! Reiniciando o aplicativo...";
      } else if (st.status === "error") {
        clearInterval(updatePollTimer);
        updatePollTimer = null;
        errBox.textContent = st.error || "Erro durante a atualização.";
        errBox.hidden = false;
        btnNow.disabled = false;
        btnLater.disabled = false;
      }
    } catch (e) {
      // Quando o app encerra para reiniciar, o fetch falha — comportamento esperado
    }
  }, 500);
}


/* === Helper Global de Animação de Exportação === */
function lnEnsureExportOverlay() {
  let el = document.getElementById("lnExportOverlay");
  if (!el) {
    el = document.createElement("div");
    el.id = "lnExportOverlay";
    el.className = "ln-export-overlay";
    el.setAttribute("role", "status");
    el.setAttribute("aria-live", "polite");
    el.innerHTML = `
      <div class="ln-export-card">
        <div class="ln-export-ring" aria-hidden="true"></div>
        <p class="ln-export-title" id="lnExportTitle">Gerando arquivo...</p>
        <p class="ln-export-sub" id="lnExportSub">Aguarde, isso pode levar alguns segundos.</p>
        <div class="ln-export-bar" aria-hidden="true"></div>
      </div>`;
    document.body.appendChild(el);
  }
  return el;
}
function lnShowExportOverlay(title, sub) {
  const el = lnEnsureExportOverlay();
  const t = el.querySelector("#lnExportTitle");
  const s = el.querySelector("#lnExportSub");
  if (t) t.textContent = title || "Gerando arquivo...";
  if (s) s.textContent = sub || "Aguarde, isso pode levar alguns segundos.";
  el.classList.add("is-visible");
}
function lnHideExportOverlay() {
  const el = document.getElementById("lnExportOverlay");
  if (el) el.classList.remove("is-visible");
}
function lnExtractFilename(res, fallback) {
  const disp = res.headers.get("Content-Disposition") || "";
  const mUtf = disp.match(/filename\*=UTF-8''([^;]+)/i);
  if (mUtf) return decodeURIComponent(mUtf[1]);
  const mPlain = disp.match(/filename="?([^";]+)"?/i);
  if (mPlain) return mPlain[1];
  return fallback;
}
async function lnDownloadResponse(res, fallbackName) {
  const filename = lnExtractFilename(res, fallbackName);
  const blob = await res.blob();
  const blobUrl = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = blobUrl;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(blobUrl), 2000);
}