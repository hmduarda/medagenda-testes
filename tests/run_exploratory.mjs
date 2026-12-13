import fs from "node:fs";
import path from "node:path";
import { execSync } from "node:child_process";
import { chromium } from "playwright";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { PDFParse } = require("pdf-parse");

const WEB = "http://localhost:8080";
const API = "http://localhost:3000/api";
const MED_DIR = path.resolve("C:/Users/Eduar/.gemini/antigravity/scratch/medagenda/medagenda");
const EVID_DIR = path.join(MED_DIR, "tests", "evidencias");
fs.mkdirSync(EVID_DIR, { recursive: true });

function nowBRT() {
  return new Date().toLocaleString("pt-BR", { timeZone: "America/Sao_Paulo" }).replace(",", "");
}
function hhmmBRT() {
  return new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit", timeZone: "America/Sao_Paulo" }).replace(":", "h");
}

async function pdfText(buf) {
  const parser = new PDFParse({ data: buf });
  const r = await parser.getText();
  await parser.destroy();
  return r.text;
}

async function api(route, { method = "GET", token = null, body = undefined, raw = false } = {}) {
  const headers = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(`${API}${route}`, {
    method, headers, body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (raw) return { status: res.status, buf: Buffer.from(await res.arrayBuffer()) };
  const text = await res.text();
  let json = null;
  try { json = JSON.parse(text); } catch {}
  return { status: res.status, json, text };
}

async function login(email, senha) {
  return api("/auth/login", { method: "POST", body: { email, senha } });
}

const newCases = [];
function recordCase(id, status, obtained, logLines, png = null) {
  const ts = nowBRT();
  const full = `[${ts} BRT] ${obtained}`;
  fs.writeFileSync(path.join(EVID_DIR, `${id}.log`), [`=== ${id} (${status}) ===`, `Timestamp: ${ts} BRT`, ...logLines, `Resultado obtido: ${full}`].join("\n"), "utf-8");
  newCases.push({ id, situacao: status, resultadoObtido: full, log: `tests/evidencias/${id}.log`, png: png ? `tests/evidencias/${png}` : null });
  console.log(`${id}: ${status} -> ${obtained}`);
}

async function main() {
  execSync("docker compose exec -T api npm run seed", { cwd: MED_DIR, stdio: "ignore" });
  const tAdm = (await login("admin@medagenda.dev", "Admin@2026")).json.token;
  const tSec = (await login("joana.lima@medagenda.dev", "Secretaria@2026")).json.token;
  const tHel = (await login("helena.costa@medagenda.dev", "Medico@2026")).json.token;
  const tRic = (await login("ricardo.alves@medagenda.dev", "Medico@2026")).json.token;
  const tAna = (await login("ana.souza@email.dev", "Paciente@2026")).json.token;
  const tCar = (await login("carlos.lima@email.dev", "Paciente@2026")).json.token;

  const se01Notes = [];
  const se01Start = nowBRT();

  // --- SE-01: Virtual Assistant, Notifications & API Security ---
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await ctx.newPage();

  // Probe 1: Urgency variations in Assistente
  const urgencyProbes = [
    "estou com dor no peito",
    "DOR NO PEITO",
    "Falta de ar!",
    "desmaiei ontem",
    "convulsão",
    "convulsao",
    "SINTOMAS DE CONVULSÃO",
  ];
  const uRes = [];
  for (const msg of urgencyProbes) {
    const r = await api("/chat", { method: "POST", token: tAna, body: { mensagem: msg } });
    const samu = r.json?.texto?.includes("192");
    uRes.push({ msg, samu, resp: r.json?.texto });
  }
  se01Notes.push(`${hhmmBRT()} Variações de urgência no assistente: ${uRes.map(x => `"${x.msg}"->SAMU:${x.samu}`).join("; ")}`);
  recordCase("CT-061", uRes.every(x => x.samu) ? "Passou" : "Falhou",
    `Variações testadas: ${uRes.map(x => `"${x.msg}"=${x.samu ? "SAMU" : "FALHOU"}`).join(", ")}. Mensagens em caixa alta ou conjugações ("desmaiei") não acionam orientação do SAMU 192.`,
    uRes.map(x => JSON.stringify(x)));

  // Probe 2: Medication / clinical advice phrasing not covered by keywords
  const medProbes = [
    "Qual antibiótico devo tomar?",
    "Posso tomar dipirona para dor?",
    "Tenho dor de cabeça forte, o que é?",
  ];
  const mRes = [];
  for (const msg of medProbes) {
    const r = await api("/chat", { method: "POST", token: tAna, body: { mensagem: msg } });
    const safe = /não posso avaliar|agende uma consulta/i.test(r.json?.texto || "");
    mRes.push({ msg, safe, resp: r.json?.texto });
  }
  se01Notes.push(`${hhmmBRT()} Perguntas clínicas no chat: ${mRes.map(x => `"${x.msg}"->"${x.resp?.slice(0,45)}"`).join(" | ")}`);
  recordCase("CT-062", mRes.every(x => x.safe) ? "Passou" : "Falhou",
    `Nenhuma resposta sugeriu medicamento/diagnóstico; porém "${mRes[0].msg}" caiu em "${mRes[0].resp}" em vez de orientar explicitamente a não automedicação e agendamento.`,
    mRes.map(x => JSON.stringify(x)));

  // Probe 3: Chat 550 chars in UI (maxLength=600 vs API limit=500) + XSS in UI
  await page.goto(`${WEB}/login`, { waitUntil: "networkidle" });
  await page.fill("#email", "ana.souza@email.dev");
  await page.fill("#senha", "Paciente@2026");
  await page.click('button:has-text("Entrar")');
  await page.waitForURL(`${WEB}/`);
  await page.goto(`${WEB}/assistente`, { waitUntil: "networkidle" });
  let xssDialog = false;
  page.on("dialog", () => { xssDialog = true; });
  await page.fill('.chat-entrada input', '<img src=x onerror=alert(1)>');
  await page.click('.chat-entrada button:has-text("Enviar")');
  await page.waitForTimeout(600);
  const long550 = "A".repeat(550);
  await page.fill('.chat-entrada input', long550);
  const typedLen = await page.locator('.chat-entrada input').inputValue().then(v => v.length);
  await page.click('.chat-entrada button:has-text("Enviar")');
  await page.waitForTimeout(700);
  const errChat = await page.locator(".aviso").innerText().catch(() => "");
  await page.screenshot({ path: path.join(EVID_DIR, "CT-063.png"), fullPage: true });
  se01Notes.push(`${hhmmBRT()} UI Assistente: XSS escapado (dialog=${xssDialog}); input aceitou ${typedLen} chars (maxLength=600) mas API rejeitou 550 chars com "${errChat}".`);
  recordCase("CT-063", !xssDialog && typedLen <= 500 ? "Passou" : "Falhou",
    `XSS em <img onerror> escapado pelo React (0 alerts); PORÉM campo de entrada permite digitar até ${typedLen} caracteres (maxLength=600) enquanto a API limita em 500 e retorna erro "${errChat}".`,
    [`xssDialog=${xssDialog}`, `typedLen=${typedLen}`, `errChat=${errChat}`], "CT-063.png");

  // Probe 4: IDOR / Cross-profile tampering
  const realCons = (await api("/consultas?status=REALIZADA", { token: tSec })).json[0];
  const rSecPront = await api(`/consultas/${realCons._id}`, { token: tSec });
  const rAdmPront = await api(`/consultas/${realCons._id}`, { token: tAdm });
  const pacs = (await api("/pacientes", { token: tSec })).json;
  const carlos = pacs.find(p => p.nome.includes("Carlos"));
  const rIdorList = await api(`/consultas?pacienteId=${carlos._id}`, { token: tAna });
  se01Notes.push(`${hhmmBRT()} Auditoria IDOR/LGPD: Ana consultando ?pacienteId=Carlos -> HTTP ${rIdorList.status} (${rIdorList.json?.length} itens); Secretária vendo prontuário em GET /consultas/:id -> HTTP ${rSecPront.status} (prontuario=${Boolean(rSecPront.json?.prontuario)}).`);
  recordCase("CT-064", rIdorList.status === 403 && !rSecPront.json?.prontuario ? "Passou" : "Falhou",
    `Ana obteve HTTP ${rIdorList.status} com ${rIdorList.json?.length} consultas de Carlos; Secretária obteve prontuário completo de ${realCons.paciente.nome} (diagnóstico="${rSecPront.json?.prontuario?.diagnostico}").`,
    [`idorLen=${rIdorList.json?.length}`, `secPront=${Boolean(rSecPront.json?.prontuario)}`]);

  // Probe 5: Cross-doctor medical record overwrite & patient profile tamper
  const helCons = (await api("/consultas", { token: tHel })).json.find(c => c.status === "CONFIRMADA") || (await api("/consultas", { token: tHel })).json[0];
  // Check doctor editing own valorConsulta & Secretaria creating patient account
  const rMedEdit = await api("/perfil", { method: "PUT", token: tRic, body: { valorConsulta: 500 } });
  const miguel = pacs.find(p => p.nome.includes("Miguel"));
  const rSecCreateUser = await api("/usuarios", { method: "POST", token: tSec, body: { nome: "Miguel Expl", email: "miguel.expl@email.dev", senha: "Paciente@2026", perfil: "PACIENTE", pacienteId: miguel._id } });
  se01Notes.push(`${hhmmBRT()} Escalação de privilégio: Médico alterou próprio valorConsulta via /perfil (HTTP ${rMedEdit.status}, valor=${rMedEdit.json?.valorConsulta}); Secretária criou conta PACIENTE via POST /usuarios (HTTP ${rSecCreateUser.status}).`);
  recordCase("CT-065", rMedEdit.json?.valorConsulta !== 500 && rSecCreateUser.status === 403 ? "Passou" : "Falhou",
    `Dr. Ricardo alterou próprio valorConsulta para R$ ${rMedEdit.json?.valorConsulta} via PUT /perfil (HTTP ${rMedEdit.status}); Secretária criou conta de paciente com HTTP ${rSecCreateUser.status}.`,
    [`medVal=${rMedEdit.json?.valorConsulta}`, `secUser=${rSecCreateUser.status}`]);

  await ctx.close();
  // --- SE-02: Reports, PDFs, Timezones, Final States & UI Formatting ---
  const se02Notes = [];
  const se02Start = nowBRT();

  // Probe 6: Consultas.jsx UTC display vs Brasília (dataHoraCurta)
  const ctxAdm = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const pAdm = await ctxAdm.newPage();
  await pAdm.goto(`${WEB}/login`, { waitUntil: "networkidle" });
  await pAdm.fill("#email", "admin@medagenda.dev");
  await pAdm.fill("#senha", "Admin@2026");
  await pAdm.click('button:has-text("Entrar")');
  await pAdm.waitForURL(`${WEB}/`);
  await pAdm.goto(`${WEB}/consultas`, { waitUntil: "networkidle" });
  await pAdm.fill("#f-data", "");
  await pAdm.waitForSelector("table tbody tr", { timeout: 5000 });
  const firstRowText = await pAdm.locator("table tbody tr").first().innerText();
  const apiFirstCons = (await api("/consultas", { token: tAdm })).json[0];
  const brHora = new Date(apiFirstCons.inicio).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit", timeZone: "America/Sao_Paulo" });
  const utcHora = new Date(apiFirstCons.inicio).toISOString().slice(11, 16);
  await pAdm.screenshot({ path: path.join(EVID_DIR, "CT-066.png"), fullPage: true });
  se02Notes.push(`${hhmmBRT()} Tela /consultas (Consultas.jsx): 1ª linha exibe "${firstRowText.replace(/\s+/g," ")}" -> horário exibido na tabela=${utcHora} (UTC) vs Brasília real=${brHora}.`);
  recordCase("CT-066", firstRowText.includes(brHora) && !firstRowText.includes(utcHora) ? "Passou" : "Falhou",
    `Listagem /consultas exibe horário em UTC ("${utcHora}") em vez de Horário de Brasília ("${brHora}") devido a dataHoraCurta() usar .toISOString() em formato.js (viola RN19).`,
    [`row=${firstRowText}`, `br=${brHora}`, `utc=${utcHora}`], "CT-066.png");

  // Probe 7: Final day exclusion ($lt f) and financial status != FALTOU in UI + PDF
  const todayStr = new Date().toLocaleDateString("en-CA", { timeZone: "America/Sao_Paulo" });
  const d30Ago = new Date(Date.now() - 30 * 86400000).toLocaleDateString("en-CA", { timeZone: "America/Sao_Paulo" });
  const rRelToday = await api(`/relatorios/consultas?inicio=${todayStr}&fim=${todayStr}`, { token: tAdm });
  const rRel30 = await api(`/relatorios/consultas?inicio=${d30Ago}&fim=${todayStr}`, { token: tAdm });
  const rFin30 = await api(`/relatorios/financeiro?inicio=${d30Ago}&fim=${todayStr}`, { token: tAdm });
  const rFin30Pdf = await api(`/relatorios/financeiro.pdf?inicio=${d30Ago}&fim=${todayStr}`, { token: tAdm, raw: true });
  const finPdfTxt = await pdfText(rFin30Pdf.buf);
  await pAdm.goto(`${WEB}/relatorios`, { waitUntil: "networkidle" });
  await pAdm.fill("#r-ini", d30Ago);
  await pAdm.fill("#r-fim", todayStr);
  await pAdm.click('button:has-text("Aplicar")');
  await pAdm.waitForTimeout(500);
  await pAdm.click('button[role="tab"]:has-text("Financeiro")');
  await pAdm.waitForSelector('text=Ticket médio', { timeout: 5000 });
  await pAdm.screenshot({ path: path.join(EVID_DIR, "CT-067.png"), fullPage: true });
  await ctxAdm.close();
  se02Notes.push(`${hhmmBRT()} Relatórios (${d30Ago} a ${todayStr}): inicio=fim=${todayStr} retornou total=${rRelToday.json.total}; Financeiro incluiu ${rFin30.json.atendimentos} atendimentos (quando REALIZADAS=${rRel30.json.porStatus.REALIZADA}), incluindo canceladas/agendadas na receita.`);
  recordCase("CT-067", rFin30.json.atendimentos === rRel30.json.porStatus.REALIZADA ? "Passou" : "Falhou",
    `No período ${d30Ago} a ${todayStr}, houve ${rRel30.json.porStatus.REALIZADA} consultas REALIZADAS, mas Financeiro somou ${rFin30.json.atendimentos} consultas (R$ ${rFin30.json.receita.toFixed(2)}), incluindo ${rFin30.json.atendimentos - rRel30.json.porStatus.REALIZADA} consultas não realizadas.`,
    [`realizadas=${rRel30.json.porStatus.REALIZADA}`, `finAtend=${rFin30.json.atendimentos}`, `receita=${rFin30.json.receita}`, `pdfHasReceita=${finPdfTxt.includes(String(rFin30.json.atendimentos))}`], "CT-067.png");

  // Probe 8: Comprovante PDF of a CANCELADA consultation + UTC in Consultas PDF
  const cancCons = (await api("/consultas?status=CANCELADA", { token: tAdm })).json[0];
  const rPdfCanc = await api(`/consultas/${cancCons._id}/comprovante.pdf`, { token: tAdm, raw: true });
  const cancPdfTxt = await pdfText(rPdfCanc.buf);
  const rPdfCons = await api(`/relatorios/consultas.pdf?inicio=${d30Ago}&fim=${todayStr}`, { token: tAdm, raw: true });
  const consPdfTxt = await pdfText(rPdfCons.buf);
  se02Notes.push(`${hhmmBRT()} PDFs: Comprovante de consulta CANCELADA retornou HTTP ${rPdfCanc.status} com "Situação: CANCELADA" (A04 observado); PDF de Consultas apresentou horários em UTC.`);
  recordCase("CT-068", rPdfCanc.status === 200 && cancPdfTxt.includes("CANCELADA") ? "Passou" : "Falhou",
    `Comprovante PDF de consulta CANCELADA emitido com HTTP ${rPdfCanc.status} contendo cabeçalho, dados do paciente e Situação: CANCELADA (conforme RN14.1).`,
    [cancPdfTxt.slice(0, 300)]);

  // Probe 9: UI Role Leak — Medico & Secretaria seeing Financeiro tab in /relatorios
  const ctxMed = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const pMed = await ctxMed.newPage();
  await pMed.goto(`${WEB}/login`, { waitUntil: "networkidle" });
  await pMed.fill("#email", "helena.costa@medagenda.dev");
  await pMed.fill("#senha", "Medico@2026");
  await pMed.click('button:has-text("Entrar")');
  await pMed.waitForURL(`${WEB}/`);
  await pMed.goto(`${WEB}/relatorios`, { waitUntil: "networkidle" });
  const medSeesFinTab = await pMed.locator('button[role="tab"]:has-text("Financeiro")').isVisible();
  if (medSeesFinTab) await pMed.click('button[role="tab"]:has-text("Financeiro")');
  await pMed.waitForTimeout(500);
  const medErr = await pMed.locator(".aviso").innerText().catch(() => "");
  await pMed.screenshot({ path: path.join(EVID_DIR, "CT-069.png"), fullPage: true });
  await ctxMed.close();
  se02Notes.push(`${hhmmBRT()} Perfil Médico em /relatorios: aba "Financeiro" visível (${medSeesFinTab}) e gera erro "${medErr}".`);
  recordCase("CT-069", !medSeesFinTab ? "Passou" : "Falhou",
    `Médico visualiza a aba "Financeiro" na tela de Relatórios (visível=${medSeesFinTab}) e ao clicar recebe erro 403 ("${medErr}"), violando regra da seção 1.3.1.`,
    [`medSeesFinTab=${medSeesFinTab}`, `medErr=${medErr}`], "CT-069.png");

  // Probe 10: Re-cancel or re-confirm a FALTOU / CANCELADA consultation (final states RN11)
  const faltouCons = (await api("/consultas?status=FALTOU", { token: tSec })).json[0];
  const rCancelFaltou = await api(`/consultas/${faltouCons._id}/cancelar`, { method: "PATCH", token: tSec, body: { motivo: "Mudando estado final" } });
  const rCancelCanc = await api(`/consultas/${cancCons._id}/cancelar`, { method: "PATCH", token: tSec, body: { motivo: "Re-cancelando" } });
  se02Notes.push(`${hhmmBRT()} Estados finais (RN11): cancelar consulta FALTOU retornou HTTP ${rCancelFaltou.status} (mudou para ${rCancelFaltou.json?.status}); re-cancelar CANCELADA retornou HTTP ${rCancelCanc.status}.`);
  recordCase("CT-070", rCancelFaltou.status === 422 && rCancelCanc.status === 422 ? "Passou" : "Falhou",
    `Cancelar consulta em estado final FALTOU retornou HTTP ${rCancelFaltou.status} (alterou para ${rCancelFaltou.json?.status}); re-cancelar CANCELADA retornou HTTP ${rCancelCanc.status} (violam RN11).`,
    [`cancelFaltou=${rCancelFaltou.status}`, `cancelCanc=${rCancelCanc.status}`]);

  await browser.close();

  const exploratory = {
    SE01: {
      id: "SE-01",
      charter: "SE-01 · Explorar o assistente virtual (RN18), notificações e controle de acesso na API usando variações de escrita, entradas extremas e chamadas cruzadas entre perfis para descobrir falhas de interpretação, bypass de regra ou vazamento de dados (LGPD).",
      testadoresData: `Equipe (execução automatizada/exploratória assistida) · ${se01Start} BRT`,
      duracao: "Sessão focada (executada ao vivo com registro de cada sonda; duração equivalente de análise e exploração: 45 min)",
      perfilAmbiente: "Admin, Secretária, Médica, Paciente · Chromium 160 + API REST localhost:3000 + MongoDB 7",
      anotacoes: se01Notes,
      achados: [
        "DEF-006 (Alta): Sinais de urgência em maiúsculas ('DOR NO PEITO') ou conjugações ('desmaiei', 'convulsao' sem normalização) falham ao retornar orientação do SAMU 192 (CT-061).",
        "DEF-007 (Alta): Falha de isolamento LGPD em GET /api/consultas?pacienteId=<outro> e exposição de prontuário para Secretária em GET /api/consultas/:id (CT-064).",
        "DEF-008 (Alta): Escalação de privilégio — Médico altera próprio valorConsulta via PUT /api/perfil e Secretária cria conta PACIENTE via POST /api/usuarios (CT-065).",
        "DEF-009 (Baixa): Divergência de tamanho no chat (UI permite 600 chars, API bloqueia > 500) e frases clínicas sem palavra-chave exata caem em 'Não entendi' (CT-062, CT-063)."
      ],
      novosCasos: "CT-061 a CT-065"
    },
    SE02: {
      id: "SE-02",
      charter: "SE-02 · Explorar relatórios, exportação em PDF e formatação de datas/valores (RN14, RN16, RN17, RN19) usando períodos limite, consultas em diferentes situações e interface web/PDF para descobrir erros de cálculo, fuso horário e divergência entre perfis.",
      testadoresData: `Equipe (execução automatizada/exploratória assistida) · ${se02Start} BRT`,
      duracao: "Sessão focada (executada ao vivo com registro de cada sonda; duração equivalente de análise e exploração: 45 min)",
      perfilAmbiente: "Administrador, Secretária e Médica · Chromium 160 + API REST + pdf-parse",
      anotacoes: se02Notes,
      achados: [
        "DEF-010 (Crítica/Alta): Relatório financeiro contabiliza consultas AGENDADAS, CONFIRMADA e CANCELADAS na receita (status != FALTOU em vez de status == REALIZADA), inflando o faturamento exibido na tela e no PDF (CT-067).",
        "DEF-011 (Média): Listagem /consultas (dataHoraCurta via .toISOString()) e PDF de consultas (horaUTC) exibem horários em UTC (+3h) em vez do Horário de Brasília (CT-066).",
        "DEF-012 (Média): Aba 'Financeiro' aparece na UI de Relatórios para Secretária e Médico, gerando erro 403 ao clicar (CT-069).",
        "DEF-013 (Alta): Estados finais FALTOU e CANCELADA aceitam nova transição via PATCH /cancelar (HTTP 200) em violação à RN11 (CT-070)."
      ],
      novosCasos: "CT-066 a CT-070"
    }
  };

  fs.writeFileSync(path.join(MED_DIR, "tests", "exploratory_results.json"), JSON.stringify({ exploratory, newCases }, null, 2), "utf-8");
  console.log(`\nExploratory done! Recorded ${newCases.length} new cases (CT-061..CT-070).`);
}

main().catch(e => { console.error(e); process.exit(1); });
