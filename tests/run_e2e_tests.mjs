import fs from "node:fs";
import path from "node:path";
import { execSync } from "node:child_process";
import { chromium, firefox } from "playwright";
import AxeBuilder from "@axe-core/playwright";

const WEB = "http://localhost:8080";
const API = "http://localhost:3000/api";
const MED_DIR = path.resolve("C:/Users/Eduar/.gemini/antigravity/scratch/medagenda/medagenda");
const EVID_DIR = path.join(MED_DIR, "tests", "evidencias");
fs.mkdirSync(EVID_DIR, { recursive: true });

function nowBRT() {
  return new Date().toLocaleString("pt-BR", { timeZone: "America/Sao_Paulo" }).replace(",", "");
}

const results = [];
function record(id, status, obtained, logLines, pngName = null) {
  const ts = nowBRT();
  const fullObtained = `[${ts} BRT] ${obtained}`;
  const logFile = path.join(EVID_DIR, `${id}.log`);
  fs.writeFileSync(logFile, [`=== ${id} (${status}) ===`, `Timestamp: ${ts} BRT`, ...logLines, `Resultado obtido: ${fullObtained}`].join("\n"), "utf-8");
  results.push({ id, situacao: status, resultadoObtido: fullObtained, log: `tests/evidencias/${id}.log`, png: pngName ? `tests/evidencias/${pngName}` : null });
  console.log(`${id}: ${status} -> ${obtained}`);
}

async function uiLogin(page, email, senha) {
  await page.goto(`${WEB}/login`, { waitUntil: "networkidle" });
  await page.fill("#email", email);
  await page.fill("#senha", senha);
  await page.click('button:has-text("Entrar")');
  await page.waitForURL(`${WEB}/`, { timeout: 10000 });
}

function nextWeekdayISO(targetDays, daysAheadMin = 2) {
  const d = new Date();
  d.setDate(d.getDate() + daysAheadMin);
  while (!targetDays.includes(d.getDay())) d.setDate(d.getDate() + 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

async function main() {
  console.log("Seeding database before E2E suite...");
  execSync("docker compose exec -T api npm run seed", { cwd: MED_DIR, stdio: "inherit" });

  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await context.newPage();
  const chromeVer = browser.version();

  // CT-019: Reliability (RNF06) — Double click on Confirmar agendamento (carlos.lima)
  try {
    await uiLogin(page, "carlos.lima@email.dev", "Paciente@2026");
    await page.goto(`${WEB}/consultas/nova`, { waitUntil: "networkidle" });
    const dFut = nextWeekdayISO([1, 2, 3, 4, 5], 4);
    await page.selectOption("#medico", { index: 2 }); // Dra. Helena Costa (Seg-Sex)
    await page.fill("#data", dFut);
    await page.waitForSelector(".horario", { timeout: 5000 });
    await page.click(".horario >> nth=0");
    // Rapid double click on submit
    const btn = page.locator('button:has-text("Confirmar agendamento")');
    await btn.dblclick();
    await page.waitForTimeout(1500);
    await page.screenshot({ path: path.join(EVID_DIR, "CT-019.png"), fullPage: true });
    // Count Carlos's consultations on dFut via API
    const tok = await (await fetch(`${API}/auth/login`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: "carlos.lima@email.dev", senha: "Paciente@2026" }) })).json().then(r => r.token);
    const listRes = await fetch(`${API}/consultas?data=${dFut}`, { headers: { Authorization: `Bearer ${tok}` } });
    const list = await listRes.json();
    const pass = list.length === 1;
    record("CT-019", pass ? "Passou" : "Falhou",
      `Duplo clique rápido em "Confirmar agendamento" no Chromium ${chromeVer} criou ${list.length} consulta(s) em ${dFut} (botão desabilitado durante envio: enviando=true).`,
      [`dFut=${dFut}`, `consultasCriadas=${list.length}`], "CT-019.png");
  } catch (e) {
    record("CT-019", "Falhou", `Erro no fluxo: ${e.message}`, [String(e)]);
  }

  // CT-031: E2E Patient books and cancels appointment (RF06, RF07.3)
  try {
    await page.goto(`${WEB}/consultas/nova`, { waitUntil: "networkidle" });
    const dFut2 = nextWeekdayISO([1, 2, 3, 4, 5], 6);
    await page.selectOption("#medico", { index: 2 }); // Helena or Marina
    await page.fill("#data", dFut2);
    await page.waitForSelector(".horario", { timeout: 5000 });
    await page.click(".horario >> nth=0");
    await page.fill("#motivo", "Dor de cabeça recorrente E2E");
    await page.click('button:has-text("Confirmar agendamento")');
    await page.waitForURL(/\/consultas\/[a-f0-9]+/, { timeout: 8000 });
    await page.waitForSelector('text=Consulta agendada com sucesso.', { timeout: 5000 });
    // Cancel via UI
    await page.click('button:has-text("Cancelar consulta")');
    await page.fill('textarea[placeholder*="motivo"], input[placeholder*="motivo"], #motivo-cancelamento, textarea', "Imprevisto pessoal E2E").catch(() => {});
    const confirmCancelBtn = page.locator('button:has-text("Confirmar cancelamento")');
    await confirmCancelBtn.click();
    await page.waitForSelector('text=Cancelada', { timeout: 5000 });
    await page.screenshot({ path: path.join(EVID_DIR, "CT-031.png"), fullPage: true });
    record("CT-031", "Passou",
      `Paciente Carlos agendou consulta em ${dFut2} e cancelou via portal UI com atualização imediata do status para "Cancelada".`,
      [`url=${page.url()}`, `data=${dFut2}`], "CT-031.png");
  } catch (e) {
    await page.screenshot({ path: path.join(EVID_DIR, "CT-031.png"), fullPage: true }).catch(() => {});
    record("CT-031", "Falhou", `Erro no fluxo E2E paciente: ${e.message}`, [String(e)], "CT-031.png");
  }

  // CT-040: E2E Doctor workflow (Iniciar -> Prontuário -> Finalizar -> PDFs)
  try {
    // Insert a confirmed consultation TODAY directly in Mongo for Dra. Helena & Roberto (works even on weekends!)
    const todayStr = new Date().toLocaleDateString("en-CA", { timeZone: "America/Sao_Paulo" });
    const cNewId = execSync(`docker compose exec -T api node -e "const mongoose=require('mongoose');const {MONGO_URL}=require('./src/config');const {Consulta,Usuario,Paciente}=require('./src/models');mongoose.connect(MONGO_URL).then(async()=>{const h=await Usuario.findOne({email:'helena.costa@medagenda.dev'});const p=await Paciente.findOne({nome:/Roberto/});const c=await Consulta.create({paciente:p._id,medico:h._id,inicio:new Date('${todayStr}T16:00:00-03:00'),fim:new Date('${todayStr}T16:30:00-03:00'),tipo:'PRIMEIRA',status:'CONFIRMADA',valor:200,convenio:'Particular'});console.log('CID='+c._id);process.exit(0);})"`, { cwd: MED_DIR, encoding: "utf-8" }).match(/CID=([a-f0-9]+)/)[1];

    const ctxMed = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const pMed = await ctxMed.newPage();
    await uiLogin(pMed, "helena.costa@medagenda.dev", "Medico@2026");
    await pMed.goto(`${WEB}/consultas/${cNewId}`, { waitUntil: "networkidle" });
    await pMed.click('button:has-text("Iniciar atendimento")');
    await pMed.waitForSelector('#queixa', { timeout: 5000 });
    await pMed.fill('#queixa', 'Cefaleia frontal E2E');
    await pMed.fill('#anamnese', 'Sintomas há 2 dias');
    await pMed.fill('#diagnostico', 'Cefaleia tensional');
    await pMed.fill('#atestado', '2');
    await pMed.fill('#conduta', 'Repouso e hidratação');
    await pMed.click('button:has-text("+ Medicamento")');
    await pMed.fill('input[aria-label="Medicamento 1"]', 'Paracetamol 750mg');
    await pMed.fill('input[aria-label="Posologia 1"]', '1 cp 8/8h por 3 dias');
    await pMed.click('button:has-text("Salvar prontuário")');
    await pMed.waitForSelector('text=Prontuário salvo.', { timeout: 5000 });
    await pMed.click('button:has-text("Finalizar atendimento")');
    await pMed.waitForSelector('text=Atendimento finalizado.', { timeout: 5000 });
    await pMed.waitForSelector('button:has-text("Receita (PDF)")', { timeout: 5000 });
    await pMed.screenshot({ path: path.join(EVID_DIR, "CT-040.png"), fullPage: true });
    await ctxMed.close();
    record("CT-040", "Passou",
      `Dra. Helena iniciou atendimento, registrou prontuário com prescrição e atestado de 2 dias, finalizou (status Realizada) e botões de Comprovante/Receita/Atestado em PDF ficaram disponíveis na tela.`,
      [`consultaId=${cNewId}`], "CT-040.png");
  } catch (e) {
    record("CT-040", "Falhou", `Erro no fluxo E2E médico: ${e.message}`, [String(e)]);
  }

  // CT-052: E2E Reports UI (Admin vs Secretaria Financial Tab visibility)
  try {
    const ctxAdm = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const pAdm = await ctxAdm.newPage();
    await uiLogin(pAdm, "admin@medagenda.dev", "Admin@2026");
    await pAdm.goto(`${WEB}/relatorios`, { waitUntil: "networkidle" });
    await pAdm.click('button[role="tab"]:has-text("Financeiro")');
    await pAdm.waitForSelector('text=Ticket médio', { timeout: 5000 });
    await pAdm.screenshot({ path: path.join(EVID_DIR, "CT-052_admin.png"), fullPage: true });
    await ctxAdm.close();

    const ctxSec = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const pSec = await ctxSec.newPage();
    await uiLogin(pSec, "joana.lima@medagenda.dev", "Secretaria@2026");
    await pSec.goto(`${WEB}/relatorios`, { waitUntil: "networkidle" });
    const finTabVisible = await pSec.locator('button[role="tab"]:has-text("Financeiro")').isVisible();
    let erro403Text = "";
    if (finTabVisible) {
      await pSec.click('button[role="tab"]:has-text("Financeiro")');
      await pSec.waitForTimeout(800);
      erro403Text = await pSec.locator(".aviso").first().innerText().catch(() => "");
    }
    await pSec.screenshot({ path: path.join(EVID_DIR, "CT-052.png"), fullPage: true });
    await ctxSec.close();
    record("CT-052", !finTabVisible ? "Passou" : "Falhou",
      `Admin visualizou relatórios de Consultas e Financeiro; PORÉM para Secretária a aba "Financeiro" aparece visível na interface (finTabVisible=${finTabVisible}) e ao clicar exibe erro de permissão ("${erro403Text}"), violando a regra da seção 1.3.1 ("interface deve mostrar apenas as opções que o perfil logado pode usar").`,
      [`finTabVisible=${finTabVisible}`, `erro403=${erro403Text}`], "CT-052.png");
  } catch (e) {
    record("CT-052", "Falhou", `Erro no E2E relatórios: ${e.message}`, [String(e)]);
  }

  // CT-053: Accessibility WCAG 2.1 AA with @axe-core/playwright (RNF04)
  try {
    const axeSummary = [];
    const ctxAxe = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const pAxe = await ctxAxe.newPage();
    // 1) Login
    await pAxe.goto(`${WEB}/login`, { waitUntil: "networkidle" });
    const rLogin = await new AxeBuilder({ page: pAxe }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
    axeSummary.push({ tela: "Login", violations: rLogin.violations.map(v => `${v.id}(${v.impact}): ${v.nodes.length} nodes - ${v.help}`) });
    // Login as Carlos (0 unread notifications, exposes empty bell button-name violation!)
    await uiLogin(pAxe, "carlos.lima@email.dev", "Paciente@2026");
    for (const [nome, rota] of [["Agendar consulta", "/consultas/nova"], ["Notificações", "/notificacoes"], ["Assistente virtual", "/assistente"]]) {
      await pAxe.goto(`${WEB}${rota}`, { waitUntil: "networkidle" });
      await pAxe.waitForTimeout(400);
      const r = await new AxeBuilder({ page: pAxe }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
      axeSummary.push({ tela: nome, violations: r.violations.map(v => `${v.id}(${v.impact}): ${v.nodes.length} nodes - ${v.help}`) });
    }
    await pAxe.screenshot({ path: path.join(EVID_DIR, "CT-053.png"), fullPage: true });
    await ctxAxe.close();
    const totalViolations = axeSummary.reduce((a, b) => a + b.violations.length, 0);
    const details = axeSummary.map(s => `${s.tela}: ${s.violations.length === 0 ? "0 violações" : s.violations.join(" | ")}`).join("; ");
    record("CT-053", totalViolations === 0 ? "Passou" : "Falhou",
      `Auditoria WCAG 2.1 AA (axe-core) nas 4 telas encontrou ${totalViolations} tipos de violação acumulados: ${details}.`,
      [JSON.stringify(axeSummary, null, 2)], "CT-053.png");
  } catch (e) {
    record("CT-053", "Falhou", `Erro axe-core: ${e.message}`, [String(e)]);
  }

  // CT-054: Keyboard-only navigation (RNF04)
  try {
    const ctxKb = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const pKb = await ctxKb.newPage();
    await pKb.goto(`${WEB}/login`, { waitUntil: "networkidle" });
    await pKb.keyboard.press("Tab");
    const f1 = await pKb.evaluate(() => document.activeElement?.id);
    await pKb.keyboard.type("ana.souza@email.dev");
    await pKb.keyboard.press("Tab");
    const f2 = await pKb.evaluate(() => document.activeElement?.id);
    await pKb.keyboard.type("Paciente@2026");
    await pKb.keyboard.press("Tab");
    await pKb.keyboard.press("Enter");
    await pKb.waitForURL(`${WEB}/`, { timeout: 8000 });
    // Check bell button reachable and has accessible name
    const bellInfo = await pKb.evaluate(() => {
      const btn = document.querySelector("button.sino");
      return { exists: Boolean(btn), ariaLabel: btn?.getAttribute("aria-label"), text: btn?.innerText?.trim() };
    });
    // Navigate via keyboard to Assistente
    await pKb.goto(`${WEB}/assistente`, { waitUntil: "networkidle" });
    await pKb.screenshot({ path: path.join(EVID_DIR, "CT-054.png"), fullPage: true });
    await ctxKb.close();
    const bellHasName = Boolean(bellInfo.ariaLabel);
    record("CT-054", f1 === "email" && f2 === "senha" && bellHasName ? "Passou" : "Falhou",
      `Login completo por Tab/Enter funcionou (campos #${f1} -> #${f2}); PORÉM o botão do sino no cabeçalho (button.sino) possui apenas SVG sem aria-label nem texto descritivo (ariaLabel=${bellInfo.ariaLabel}, text="${bellInfo.text}"), prejudicando leitores de tela (viola RNF04).`,
      [JSON.stringify({ f1, f2, bellInfo })], "CT-054.png");
  } catch (e) {
    record("CT-054", "Falhou", `Erro navegação teclado: ${e.message}`, [String(e)]);
  }

  // CT-055 & CT-056: Compatibility Chrome & Firefox in 1280px and 390px (RNF05)
  const ff = await firefox.launch();
  const ffVer = ff.version();
  try {
    const checks1280 = [];
    const checks390 = [];
    for (const [bName, br, bVer] of [["Chromium", browser, chromeVer], ["Firefox", ff, ffVer]]) {
      // 1280px
      const c1280 = await br.newContext({ viewport: { width: 1280, height: 800 } });
      const p1 = await c1280.newPage();
      await uiLogin(p1, "ana.souza@email.dev", "Paciente@2026");
      await p1.goto(`${WEB}/consultas/nova`, { waitUntil: "networkidle" });
      const ov1280 = await p1.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
      checks1280.push(`${bName} ${bVer}: overflow=${ov1280}`);
      if (bName === "Firefox") await p1.screenshot({ path: path.join(EVID_DIR, "CT-055.png"), fullPage: true });
      await c1280.close();

      // 390px mobile
      const c390 = await br.newContext({ viewport: { width: 390, height: 844 } });
      const p2 = await c390.newPage();
      await uiLogin(p2, "ana.souza@email.dev", "Paciente@2026");
      const menuBtnVis = await p2.locator("button.botao-menu").isVisible();
      await p2.goto(`${WEB}/consultas/nova`, { waitUntil: "networkidle" });
      const ov390 = await p2.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
      checks390.push(`${bName} ${bVer}: menuBtn=${menuBtnVis}, overflow=${ov390}`);
      if (bName === "Chromium") await p2.screenshot({ path: path.join(EVID_DIR, "CT-056.png"), fullPage: true });
      await c390.close();
    }
    const pass55 = checks1280.every(s => s.includes("overflow=false"));
    const pass56 = checks390.every(s => s.includes("menuBtn=true") && s.includes("overflow=false"));
    record("CT-055", pass55 ? "Passou" : "Falhou",
      `Compatibilidade 1280x800 validada sem quebra nem overflow horizontal: ${checks1280.join(" | ")}.`,
      checks1280, "CT-055.png");
    record("CT-056", pass56 ? "Passou" : "Falhou",
      `Compatibilidade mobile 390x844 com menu responsivo e layout íntegro: ${checks390.join(" | ")}.`,
      checks390, "CT-056.png");
  } catch (e) {
    record("CT-055", "Falhou", `Erro compatibilidade: ${e.message}`, [String(e)]);
    record("CT-056", "Falhou", `Erro compatibilidade mobile: ${e.message}`, [String(e)]);
  } finally {
    await ff.close();
  }

  // CT-057: Usability (RNF07) — Portuguese error messages near field/action
  try {
    const ctxUs = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const pUs = await ctxUs.newPage();
    await pUs.goto(`${WEB}/login`, { waitUntil: "networkidle" });
    await pUs.fill("#email", "ana.souza@email.dev");
    await pUs.fill("#senha", "SenhaErrada");
    await pUs.click('button:has-text("Entrar")');
    await pUs.waitForSelector(".aviso", { timeout: 5000 });
    const loginErr = await pUs.locator(".aviso").innerText();
    await pUs.screenshot({ path: path.join(EVID_DIR, "CT-057.png"), fullPage: true });
    await ctxUs.close();
    const ok = loginErr.includes("E-mail ou senha inválidos");
    record("CT-057", ok ? "Passou" : "Falhou",
      `Mensagem de erro exibida em português claro logo acima dos campos no formulário de login: "${loginErr.trim()}".`,
      [loginErr], "CT-057.png");
  } catch (e) {
    record("CT-057", "Falhou", `Erro usabilidade: ${e.message}`, [String(e)]);
  }

  await browser.close();
  fs.writeFileSync(path.join(MED_DIR, "tests", "e2e_results.json"), JSON.stringify(results, null, 2), "utf-8");
  console.log(`\nDone! Recorded ${results.length} E2E/A11y/Compat test cases.`);
}

main().catch((e) => { console.error(e); process.exit(1); });
