/* Capturador de Notas e DANFE — Lojas Nordestina (v2.0 Web UI) */
const fmtBRL = (v) => Number(v || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
let tipoAtual = "FORNECEDOR";
let notas = [];
let notaSel = null;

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

function baixarDanfe() {
  if (!notaSel) return;
  const ci = getChaveInterna(notaSel);
  window.location.href = `/api/danfe/pdf?chave_interna=${encodeURIComponent(ci)}&tipo=${tipoAtual}&download=1`;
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
  try {
    const res = await fetch("/api/excel", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notas, tipo: tipoAtual }),
    });
    if (!res.ok) throw new Error((await res.json()).error || "Erro ao exportar Excel");
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `Notas_${tipoAtual}.xlsx`;
    a.click();
  } catch (e) { showMsg(e.message); }
}
