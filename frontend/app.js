/* Sistema de Escalas — frontend (vanilla JS, servido pelo FastAPI). */

const API = "/api";
const DIAS_SEMANA = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"];

const $ = (sel) => document.querySelector(sel);

/* ------------------------------------------------------------------ utils */

async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let msg = `Erro ${res.status}`;
    try {
      const body = await res.json();
      msg = body.detail || msg;
    } catch { /* ignore */ }
    throw new Error(msg);
  }
  return res.status === 204 ? null : res.json();
}

let toastTimer;
function toast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (el.hidden = true), 3500);
}

function jornadaClass(nome) {
  const n = nome.toLowerCase();
  if (n.includes("12x36") && n.includes("noite")) return "n12";
  if (n.includes("12x36") || n.includes("dia")) return "d12";
  if (n.includes("manh")) return "manha";
  if (n.includes("tard")) return "tarde";
  return "noite";
}

/* -------------------------------------------------------------- navegação */

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b === btn));
    const view = btn.dataset.view;
    document.querySelectorAll("main").forEach((m) => (m.hidden = m.id !== `view-${view}`));
    if (view === "calendario") carregarCalendario();
    if (view === "colaboradores") carregarColaboradores();
    if (view === "funcoes") carregarFuncoes();
    if (view === "jornadas") carregarJornadas();
    if (view === "dias") carregarDias();
  });
});

/* ------------------------------------------------------------- calendário */

function periodoDoCalendario() {
  // Segunda-feira da semana atual + semanas escolhidas (3 = atual + 2).
  const semanas = Number($("#gerar-semanas").value || 3);
  const hoje = new Date();
  const inicio = new Date(hoje);
  inicio.setDate(hoje.getDate() - ((hoje.getDay() + 6) % 7)); // segunda
  const fim = new Date(inicio);
  fim.setDate(inicio.getDate() + semanas * 7 - 1);
  return { inicio, fim, semanas };
}

function fmt(d) {
  // Aceita Date ou string "YYYY-MM-DD".
  if (typeof d === "string") return d;
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

async function carregarCalendario() {
  const { inicio, fim } = periodoDoCalendario();
  const data = await api(`/calendario?semanas=${$("#gerar-semanas").value || 3}`);

  $("#cal-periodo").textContent =
    `${fmt(data.inicio).split("-").reverse().join("/")} – ${fmt(data.fim).split("-").reverse().join("/")}`;

  // Alertas de cobertura.
  const box = $("#alertas");
  if (data.alertas.length === 0) {
    box.innerHTML = `<div class="alerta ok">✅ Cobertura completa: todas as funções têm escala nos dias úteis.</div>`;
  } else {
    const porFuncao = {};
    data.alertas.forEach((a) => {
      (porFuncao[a.funcao] ||= []).push(a.data.split("-").reverse().join("/"));
    });
    box.innerHTML = Object.entries(porFuncao)
      .map(
        ([funcao, datas]) =>
          `<div class="alerta">⚠️ <b>${funcao}</b> sem cobertura: ${datas.join(", ")}</div>`
      )
      .join("");
  }

  // Grades por data.
  const porData = {};
  data.escalas.forEach((e) => (porData[e.data] ||= []).push(e));

  const grade = $("#calendario");
  grade.innerHTML = DIAS_SEMANA.map((d) => `<div class="dia-header">${d}</div>`).join("");

  const hojeStr = fmt(new Date());
  const cursor = new Date(data.inicio + "T00:00:00");
  const fimCursor = new Date(data.fim + "T00:00:00");

  while (cursor <= fimCursor) {
    const key = fmt(cursor);
    const blocos = (porData[key] || []).map(
      (e) => `<span class="bloco ${jornadaClass(e.jornada)}" title="${e.funcao}">
                <b>${e.jornada}</b><span>${e.colaborador} · ${e.funcao}</span>
              </span>`
    );
    grade.insertAdjacentHTML(
      "beforeend",
      `<div class="celula${key === hojeStr ? " hoje" : ""}">
         <div class="num">${String(cursor.getDate()).padStart(2, "0")}</div>
         ${blocos.join("") || '<span class="bloco" style="opacity:.4">—</span>'}
       </div>`
    );
    cursor.setDate(cursor.getDate() + 1);
  }
}

$("#form-gerar").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const { inicio, fim, semanas } = periodoDoCalendario();
  try {
    const r = await api("/escalas/gerar", {
      method: "POST",
      body: JSON.stringify({ template: $("#gerar-template").value, data_inicio: fmt(inicio), data_fim: fmt(fim) }),
    });
    toast(`✅ ${r.criadas} blocos de escala gerados (${semanas} semanas).`);
    carregarCalendario();
  } catch (e) {
    toast(`❌ ${e.message}`);
  }
});

$("#gerar-semanas").addEventListener("change", carregarCalendario);

$("#btn-limpar").addEventListener("click", async () => {
  const { inicio, fim } = periodoDoCalendario();
  try {
    const r = await api(`/escalas?data_inicio=${fmt(inicio)}&data_fim=${fmt(fim)}`, { method: "DELETE" });
    toast(`🧹 ${r.removidas} escalas removidas.`);
    carregarCalendario();
  } catch (e) {
    toast(`❌ ${e.message}`);
  }
});

/* ----------------------------------------------------------- colaboradores */

async function carregarColaboradores() {
  const [colabs, funcoes] = await Promise.all([api("/colaboradores"), api("/funcoes")]);
  $("#colab-funcao").innerHTML = funcoes
    .map((f) => `<option value="${f.id}">${f.nome}</option>`)
    .join("");
  $("#tabela-colaboradores").innerHTML = colabs
    .map(
      (c) => `<tr>
        <td>${c.nome}</td>
        <td>${c.funcao.nome}</td>
        <td><button class="btn-del" data-id="${c.id}" title="Excluir">🗑</button></td>
      </tr>`
    )
    .join("");
  $("#tabela-colaboradores").querySelectorAll(".btn-del").forEach((btn) =>
    btn.addEventListener("click", async () => {
      try {
        await api(`/colaboradores/${btn.dataset.id}`, { method: "DELETE" });
        carregarColaboradores();
      } catch (e) {
        toast(`❌ ${e.message}`);
      }
    })
  );
}

$("#form-colaborador").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    await api("/colaboradores", {
      method: "POST",
      body: JSON.stringify({ nome: $("#colab-nome").value, funcao_id: Number($("#colab-funcao").value) }),
    });
    $("#colab-nome").value = "";
    carregarColaboradores();
  } catch (e) {
    toast(`❌ ${e.message}`);
  }
});

/* ----------------------------------------------------------------- funções */

async function carregarFuncoes() {
  const funcoes = await api("/funcoes");
  $("#tabela-funcoes").innerHTML = funcoes
    .map(
      (f) => `<tr>
        <td>${f.nome}</td>
        <td><button class="btn-del" data-id="${f.id}" title="Excluir">🗑</button></td>
      </tr>`
    )
    .join("");
  $("#tabela-funcoes").querySelectorAll(".btn-del").forEach((btn) =>
    btn.addEventListener("click", async () => {
      try {
        await api(`/funcoes/${btn.dataset.id}`, { method: "DELETE" });
        carregarFuncoes();
      } catch (e) {
        toast(`❌ ${e.message}`);
      }
    })
  );
}

$("#form-funcao").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    await api("/funcoes", { method: "POST", body: JSON.stringify({ nome: $("#funcao-nome").value }) });
    $("#funcao-nome").value = "";
    carregarFuncoes();
  } catch (e) {
    toast(`❌ ${e.message}`);
  }
});

/* ---------------------------------------------------------------- jornadas */

async function carregarJornadas() {
  const jornadas = await api("/jornadas");
  $("#tabela-jornadas").innerHTML = jornadas
    .map(
      (j) => `<tr>
        <td>${j.nome}</td>
        <td>${j.hora_inicio}</td>
        <td>${j.hora_fim}</td>
        <td>${j.horas_diaria}h</td>
      </tr>`
    )
    .join("");
}

$("#form-jornada").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    await api("/jornadas", {
      method: "POST",
      body: JSON.stringify({
        nome: $("#jornada-nome").value,
        hora_inicio: $("#jornada-inicio").value,
        hora_fim: $("#jornada-fim").value,
        horas_diaria: Number($("#jornada-horas").value),
      }),
    });
    $("#jornada-nome").value = "";
    carregarJornadas();
  } catch (e) {
    toast(`❌ ${e.message}`);
  }
});

/* -------------------------------------------------------------------- dias */

async function carregarDias() {
  const dias = await api("/dias");
  $("#tabela-dias").innerHTML = dias
    .map(
      (d) => `<tr>
        <td>${d.nome}</td>
        <td>${d.numero}</td>
        <td>${d.util ? "✔ útil" : "✖ fim de semana"}</td>
      </tr>`
    )
    .join("");
}

$("#form-dia").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    await api("/dias", {
      method: "POST",
      body: JSON.stringify({
        nome: $("#dia-nome").value,
        numero: Number($("#dia-numero").value),
        util: $("#dia-util").checked,
      }),
    });
    $("#dia-nome").value = "";
    carregarDias();
  } catch (e) {
    toast(`❌ ${e.message}`);
  }
});

/* ------------------------------------------------------------------ start */

carregarCalendario();
