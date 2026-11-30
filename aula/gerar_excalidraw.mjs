// Gera aula/aula-otimizacao.excalidraw  ->  node aula/gerar_excalidraw.mjs
// Abra o arquivo gerado em https://excalidraw.com (menu > Abrir).
import { writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

// Números do benchmark (atualize após rodar: docker compose run --rm simulador benchmark --mes 2026-10)
const NUM = {
  linhasNf: "~50 milhões",
  linhasFat: "~4,2 milhões",
  lenta: "1 min 04 s",
  consolida: "55,6 s",
  classifica: "4,1 s",
  ganhoClass: "16x",
  ganho12: "8x",
};

const els = [];
let seq = 1;
const rnd = () => Math.floor(Math.random() * 2 ** 31);
const COR = {
  azul: "#a5d8ff", verde: "#b2f2bb", vermelho: "#ffc9c9", amarelo: "#ffec99",
  roxo: "#d0bfff", laranja: "#ffd8a8", cinza: "#e9ecef", branco: "#ffffff", ciano: "#99e9f2",
};

function base(type, x, y, w, h, extra = {}) {
  return {
    id: `el${seq++}`, type, x, y, width: w, height: h, angle: 0,
    strokeColor: "#1e1e1e", backgroundColor: "transparent", fillStyle: "solid",
    strokeWidth: 2, strokeStyle: "solid", roughness: 1, opacity: 100,
    groupIds: [], frameId: null, roundness: null, seed: rnd(), version: 1,
    versionNonce: rnd(), isDeleted: false, boundElements: null,
    updated: 1764518400000, link: null, locked: false, ...extra,
  };
}

function medir(txt, size) {
  const linhas = txt.split("\n");
  const w = Math.max(...linhas.map((l) => l.length)) * size * 0.56;
  return { w, h: linhas.length * size * 1.25 };
}

function texto(x, y, txt, size = 20, extra = {}) {
  const { w, h } = medir(txt, size);
  const t = base("text", x, y, w, h, {
    text: txt, originalText: txt, fontSize: size, fontFamily: 1,
    textAlign: "left", verticalAlign: "top", containerId: null,
    lineHeight: 1.25, autoResize: true, ...extra,
  });
  els.push(t);
  return t;
}

function caixa(x, y, w, h, txt, { cor = COR.branco, size = 18, tipo = "rectangle", tracejado = false } = {}) {
  const r = base(tipo, x, y, w, h, {
    backgroundColor: cor, roundness: tipo === "rectangle" ? { type: 3 } : { type: 2 },
    strokeStyle: tracejado ? "dashed" : "solid",
  });
  els.push(r);
  if (txt) {
    const m = medir(txt, size);
    const t = base("text", x + (w - m.w) / 2, y + (h - m.h) / 2, m.w, m.h, {
      text: txt, originalText: txt, fontSize: size, fontFamily: 1,
      textAlign: "center", verticalAlign: "middle", containerId: r.id,
      lineHeight: 1.25, autoResize: true,
    });
    r.boundElements = [{ type: "text", id: t.id }];
    els.push(t);
  }
  return r;
}

function seta(x1, y1, x2, y2, { cor = "#1e1e1e", tracejado = false, rotulo = null } = {}) {
  const a = base("arrow", x1, y1, Math.abs(x2 - x1), Math.abs(y2 - y1), {
    strokeColor: cor, strokeStyle: tracejado ? "dashed" : "solid", roundness: { type: 2 },
    points: [[0, 0], [x2 - x1, y2 - y1]], lastCommittedPoint: null,
    startBinding: null, endBinding: null, startArrowhead: null, endArrowhead: "arrow", elbowed: false,
  });
  els.push(a);
  if (rotulo) texto((x1 + x2) / 2 + 8, (y1 + y2) / 2 - 22, rotulo, 16, { strokeColor: cor });
  return a;
}

function secao(y, numero, titulo, cor) {
  caixa(0, y, 70, 70, String(numero), { cor, size: 36, tipo: "ellipse" });
  texto(90, y + 14, titulo, 36);
}

// ---------------------------------------------------------------- título
texto(0, -40, "Otimização de Consulta SQL – Classificação de Clientes", 48);
texto(0, 30, "Case real: Novos, Recorrentes e Perdidos (churn) em uma base com milhões de notas fiscais", 24,
  { strokeColor: "#495057" });

// ---------------------------------------------------------------- 1. problema
let Y = 140;
secao(Y, 1, "O problema", COR.vermelho);
caixa(0, Y + 100, 460, 150, "Análise TRIMESTRAL de clientes\nbaseada no mês analisado\n(negócio: comercial / CRM)", { cor: COR.cinza });
seta(470, Y + 175, 560, Y + 175);
caixa(570, Y + 100, 460, 150, `Consulta aplicava as regras\ndireto no DETALHE\n(${NUM.linhasNf} de itens de NF)`, { cor: COR.laranja });
seta(1040, Y + 175, 1130, Y + 175, { cor: "#e03131" });
caixa(1140, Y + 100, 400, 150, "Mais de 1 HORA\npara rodar 😱", { cor: COR.vermelho, size: 28 });

// ---------------------------------------------------------------- 2. tipos de cliente
Y = 480;
secao(Y, 2, "Os tipos de cliente (M = mês analisado)", COR.amarelo);
// linha do tempo de meses M-14 ... M
const X0 = 0, LARG = 100, YT = Y + 110;
for (let i = 0; i < 15; i++) {
  const k = 14 - i;
  caixa(X0 + i * LARG, YT, LARG - 6, 50, k === 0 ? "M" : `M-${k}`, { cor: COR.branco, size: 18 });
}
const faixa = (iIni, iFim, linha, rot, cor) => {
  caixa(X0 + iIni * LARG, YT + 70 + linha * 60, (iFim - iIni + 1) * LARG - 6, 45, rot, { cor, size: 17 });
};
faixa(12, 14, 0, "TA – trimestre de análise", COR.verde);
faixa(9, 11, 0, "TP – trimestre anterior", COR.azul);
faixa(0, 11, 1, "12M – 12 meses antes do TA", COR.roxo);
faixa(3, 14, 2, "SEQ – janela de 12 meses p/ recorrência", COR.amarelo);
texto(0, YT + 260, "\"Comprou no mês\" = (notas – devoluções) do cliente no mês > 0", 20, { strokeColor: "#495057" });

const tipos = [
  ["PERDIDO", "Comprou no TP\ne NÃO comprou no TA", COR.vermelho],
  ["NOVO", "Comprou no TA\ne nada nos 12 meses\nantes do TA", COR.verde],
  ["REATIVADO", "Comprou no TA,\nnão no TP, mas\ncomprou nos 12M", COR.laranja],
  ["RECORRENTE", "Comprou no TA e TP\ne ≥ 10 meses seguidos\nna janela de 12", COR.azul],
  ["ATIVO", "Comprou no TA e TP\nsem 10 meses\nseguidos", COR.cinza],
];
tipos.forEach(([nome, desc, cor], i) => {
  caixa(i * 305, YT + 310, 290, 60, nome, { cor, size: 26 });
  caixa(i * 305, YT + 375, 290, 120, desc, { cor: COR.branco, size: 18 });
});
texto(0, YT + 510, "Ordem de avaliação: PERDIDO → NOVO → REATIVADO → RECORRENTE → ATIVO", 20, { strokeColor: "#495057" });

// ---------------------------------------------------------------- 3. stack
Y = 1150;
secao(Y, 3, "Ferramentas / stack", COR.azul);
caixa(0, Y + 100, 1120, 300, "", { cor: COR.ciano, tracejado: true });
texto(20, Y + 110, "🐳 Docker Compose", 24);
caixa(40, Y + 170, 420, 200, "🐍 Simulador Python\n(numpy + pandas + psycopg)\n\ncarga-inicial: ~50 M itens\n(carga completa, sem incremental)", { cor: COR.amarelo, size: 18 });
seta(470, Y + 270, 640, Y + 270, { rotulo: "COPY" });
caixa(650, Y + 170, 440, 200, "🐘 PostgreSQL 16\n\nnf · nf_dev · cliente · produto\ntabelas · procedures", { cor: COR.azul, size: 18 });
caixa(1180, Y + 170, 360, 200, "📄 SQL\n01 schema\n02 consulta lenta\n03/04 procedures\n05 índices", { cor: COR.branco, size: 18 });
seta(1170, Y + 270, 1100, Y + 270);

// ---------------------------------------------------------------- 4. antes
Y = 1620;
secao(Y, 4, "ANTES – consulta SQL com regras direto no detalhe", COR.vermelho);
caixa(0, Y + 110, 300, 110, `nf\n${NUM.linhasNf} itens`, { cor: COR.cinza, size: 20 });
caixa(0, Y + 250, 300, 90, "nf_dev\ndevoluções", { cor: COR.cinza, size: 20 });
const leituras = ["leitura 1: TA", "leitura 2: TP", "leitura 3: 12M", "leitura 4: SEQ"];
leituras.forEach((l, i) => {
  seta(310, Y + 160 + i * 30, 640, Y + 120 + i * 75, { cor: "#e03131" });
  texto(380, Y + 105 + i * 72, l, 16, { strokeColor: "#e03131" });
});
caixa(650, Y + 100, 470, 260, "02_consulta_lenta.sql\n(consulta SQL pura)\n\nagrega cliente × mês\n4 VEZES sobre milhões de linhas\n+ gaps and islands", { cor: COR.vermelho, size: 19 });
seta(1130, Y + 230, 1220, Y + 230);
caixa(1230, Y + 160, 310, 140, `⏱ ${NUM.lenta}`, { cor: COR.vermelho, size: 30 });

// ---------------------------------------------------------------- 5. depois
Y = 2080;
secao(Y, 5, "DEPOIS – tabela intermediária + procedures", COR.verde);
caixa(0, Y + 110, 260, 110, `nf\n${NUM.linhasNf}`, { cor: COR.cinza, size: 20 });
caixa(0, Y + 250, 260, 90, "nf_dev", { cor: COR.cinza, size: 20 });
seta(270, Y + 165, 340, Y + 210);
seta(270, Y + 295, 340, Y + 240);
caixa(350, Y + 150, 300, 130, "sp_gera_fat_\ncliente_mes()\n(recria tudo, 1 leitura)", { cor: COR.amarelo, size: 18 });
seta(660, Y + 215, 720, Y + 215);
caixa(730, Y + 140, 300, 150, `fat_cliente_mes\ncliente × mês\n${NUM.linhasFat} linhas`, { cor: COR.verde, size: 20 });
seta(1040, Y + 215, 1100, Y + 215);
caixa(1110, Y + 150, 230, 130, "sp_classifica_\nclientes\n(1 passada)", { cor: COR.amarelo, size: 18 });
seta(1350, Y + 215, 1400, Y + 215);
caixa(1410, Y + 140, 250, 150, "classificacao_\ncliente\n(gravada por mês)", { cor: COR.verde, size: 18 });
texto(350, Y + 320, `⏱ consolidação: ${NUM.consolida}  +  classificação: ${NUM.classifica}`, 24, { strokeColor: "#2f9e44" });

// ---------------------------------------------------------------- 6. prova
Y = 2520;
secao(Y, 6, "Prova: mesma regra, muito mais rápido", COR.roxo);
caixa(0, Y + 100, 700, 170, "comando validar --mes\n\nconsulta lenta EXCEPT procedure = 0\nprocedure EXCEPT consulta lenta = 0  ✅", { cor: COR.verde, size: 20 });
caixa(760, Y + 100, 780, 170, `Benchmark\n\nconsulta lenta: ${NUM.lenta} por mês\nclassificação: ${NUM.classifica} (${NUM.ganhoClass} mais rápida) 🚀\n12 meses (tabela 1x + 12 classificações): ${NUM.ganho12} mais rápido`, { cor: COR.amarelo, size: 22 });
texto(0, Y + 300, "Lição: não aplique regra de negócio no grão mais fino se a regra é mensal — consolide uma vez, classifique quantas vezes precisar.", 22, { strokeColor: "#495057" });

const arquivo = {
  type: "excalidraw", version: 2, source: "https://excalidraw.com",
  elements: els, appState: { viewBackgroundColor: "#ffffff", gridSize: null }, files: {},
};
const destino = join(dirname(fileURLToPath(import.meta.url)), "aula-otimizacao.excalidraw");
writeFileSync(destino, JSON.stringify(arquivo, null, 2));
console.log(`OK: ${els.length} elementos -> ${destino}`);
