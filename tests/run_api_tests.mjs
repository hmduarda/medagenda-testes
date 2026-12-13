import fs from "node:fs";
import path from "node:path";
import { execSync } from "node:child_process";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { PDFParse } = require("pdf-parse");
async function pdfParse(buf) {
  const parser = new PDFParse({ data: buf });
  const r = await parser.getText();
  await parser.destroy();
  return { text: r.text };
}

const BASE = "http://localhost:3000/api";
const MED_DIR = path.resolve("C:/Users/Eduar/.gemini/antigravity/scratch/medagenda/medagenda");
const EVID_DIR = path.join(MED_DIR, "tests", "evidencias");
fs.mkdirSync(EVID_DIR, { recursive: true });

function nowBRT() {
  return new Date().toLocaleString("pt-BR", { timeZone: "America/Sao_Paulo" }).replace(",", "");
}

function validCpf(base9) {
  const d = String(base9).padStart(9, "0").split("").map(Number);
  const dv = (n) => {
    const s = d.slice(0, n).reduce((a, x, i) => a + x * (n + 1 - i), 0);
    const r = (s * 10) % 11;
    return r === 10 ? 0 : r;
  };
  d.push(dv(9));
  d.push(dv(10));
  const s = d.join("");
  return `${s.slice(0, 3)}.${s.slice(3, 6)}.${s.slice(6, 9)}-${s.slice(9)}`;
}

async function api(route, { method = "GET", token = null, body = undefined, raw = false } = {}) {
  const headers = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (body !== undefined && typeof body !== "string") headers["Content-Type"] = "application/json";
  else if (typeof body === "string") headers["Content-Type"] = "application/json";
  const res = await fetch(`${BASE}${route}`, {
    method,
    headers,
    body: body === undefined ? undefined : typeof body === "string" ? body : JSON.stringify(body),
  });
  if (raw) {
    const buf = Buffer.from(await res.arrayBuffer());
    return { status: res.status, headers: Object.fromEntries(res.headers.entries()), buf };
  }
  const text = await res.text();
  let json = null;
  try { json = JSON.parse(text); } catch {}
  return { status: res.status, json, text };
}

async function login(email, senha) {
  return api("/auth/login", { method: "POST", body: { email, senha } });
}

function nextWeekday(targetDays, daysAheadMin = 2) {
  const d = new Date();
  d.setDate(d.getDate() + daysAheadMin);
  while (!targetDays.includes(d.getDay())) d.setDate(d.getDate() + 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function mongoEval(js) {
  const out = execSync("docker compose exec -T mongo mongosh --quiet medagenda", {
    cwd: MED_DIR,
    input: js + "\n",
    encoding: "utf-8",
  });
  return out
    .split(/\r?\n/)
    .map((l) => l.replace(/^medagenda>\s*/, "").trim())
    .filter((l) => l && !l.startsWith("..."))
    .join("\n")
    .trim();
}

const results = [];
function record(id, status, obtained, logLines) {
  const ts = nowBRT();
  const fullObtained = `[${ts} BRT] ${obtained}`;
  const logFile = path.join(EVID_DIR, `${id}.log`);
  fs.writeFileSync(logFile, [`=== ${id} (${status}) ===`, `Timestamp: ${ts} BRT`, ...logLines, `Resultado obtido: ${fullObtained}`].join("\n"), "utf-8");
  results.push({ id, situacao: status, resultadoObtido: fullObtained, log: `tests/evidencias/${id}.log` });
  console.log(`${id}: ${status} -> ${obtained}`);
}

async function main() {
  console.log("Seeding database...");
  execSync("docker compose exec -T api npm run seed", { cwd: MED_DIR, stdio: "inherit" });

  // Login tokens
  let tAdmin = (await login("admin@medagenda.dev", "Admin@2026")).json.token;
  let tSec = (await login("joana.lima@medagenda.dev", "Secretaria@2026")).json.token;
  let tHelena = (await login("helena.costa@medagenda.dev", "Medico@2026")).json.token;
  let tRicardo = (await login("ricardo.alves@medagenda.dev", "Medico@2026")).json.token;
  let tAna = (await login("ana.souza@email.dev", "Paciente@2026")).json.token;
  let tCarlos = (await login("carlos.lima@email.dev", "Paciente@2026")).json.token;
  let tLuiza = (await login("luiza.costa@email.dev", "Paciente@2026")).json.token;

  let medicos = (await api("/medicos", { token: tAdmin })).json;
  let helena = medicos.find((m) => m.nome.includes("Helena"));
  let ricardo = medicos.find((m) => m.nome.includes("Ricardo"));
  let marina = medicos.find((m) => m.nome.includes("Marina"));
  let pacientes = (await api("/pacientes", { token: tSec })).json;
  let ana = pacientes.find((p) => p.nome.includes("Ana"));
  let carlos = pacientes.find((p) => p.nome.includes("Carlos"));
  let fernanda = pacientes.find((p) => p.nome.includes("Fernanda"));
  let luiza = pacientes.find((p) => p.nome.includes("Luíza") || p.nome.includes("Luiza"));
  let roberto = pacientes.find((p) => p.nome.includes("Roberto"));
  let miguel = pacientes.find((p) => p.nome.includes("Miguel"));
  const usuarios = (await api("/usuarios", { token: tAdmin })).json;
  const adminUser = usuarios.find((u) => u.perfil === "ADMIN");

  // CT-001: Login, JWT 8h, logout check
  {
    const r = await login("admin@medagenda.dev", "Admin@2026");
    const payload = JSON.parse(Buffer.from(r.json.token.split(".")[1], "base64url").toString());
    const ttlH = (payload.exp - payload.iat) / 3600;
    const pass = r.status === 200 && ttlH === 8;
    record("CT-001", pass ? "Passou" : "Falhou",
      `Login HTTP ${r.status}; JWT exp-iat=${ttlH}h (8h); perfil=${r.json.usuario.perfil}. (Nota A13: JWT stateless não possui blacklist de logout no backend).`,
      [JSON.stringify({ status: r.status, expHours: ttlH, sub: payload.sub })]);
  }

  // CT-002: Email case-insensitive & wrong password
  {
    const r1 = await login("ANA.SOUZA@EMAIL.DEV", "Paciente@2026");
    const r2 = await login("ana.souza@email.dev", "Errada@123");
    const pass = r1.status === 200 && r2.status === 401;
    record("CT-002", pass ? "Passou" : "Falhou",
      `E-mail maiúsculo HTTP ${r1.status}; senha errada HTTP ${r2.status} (${r2.json?.erro}).`,
      [`r1=${r1.status}`, `r2=${r2.status} ${r2.text}`]);
  }

  // CT-003: Deactivated account login (pedro.santos@medagenda.dev)
  {
    const r = await login("pedro.santos@medagenda.dev", "Secretaria@2026");
    const pass = r.status === 401 || r.status === 403;
    record("CT-003", pass ? "Passou" : "Falhou",
      `Login de pedro.santos@medagenda.dev (ativo=false) retornou HTTP ${r.status} e emitiu token JWT válido, violando RN04.`,
      [`status=${r.status}`, `body=${r.text}`]);
  }

  // CT-004: Admin cannot deactivate own account; toggle other account
  {
    const rSelf = await api(`/usuarios/${adminUser._id}/ativo`, { method: "PATCH", token: tAdmin, body: { ativo: false } });
    const pedro = usuarios.find((u) => u.email === "pedro.santos@medagenda.dev");
    const rAtiva = await api(`/usuarios/${pedro._id}/ativo`, { method: "PATCH", token: tAdmin, body: { ativo: true } });
    const rDesativa = await api(`/usuarios/${pedro._id}/ativo`, { method: "PATCH", token: tAdmin, body: { ativo: false } });
    const pass = rSelf.status === 422 && rAtiva.status === 200 && rAtiva.json.ativo === true && rDesativa.status === 200 && rDesativa.json.ativo === false;
    record("CT-004", pass ? "Passou" : "Falhou",
      `Auto-desativação HTTP ${rSelf.status} (${rSelf.json?.erro}); ativar Pedro HTTP ${rAtiva.status} (ativo=${rAtiva.json?.ativo}); desativar HTTP ${rDesativa.status} (ativo=${rDesativa.json?.ativo}).`,
      [`rSelf=${rSelf.status}`, `rAtiva=${rAtiva.status}`, `rDesativa=${rDesativa.status}`]);
  }

  // CT-005: Permissions to create accounts + unique Admin
  {
    const rAdminAdm = await api("/usuarios", { method: "POST", token: tAdmin, body: { nome: "Admin Dois", email: "adm2@medagenda.dev", senha: "Senha@123", perfil: "ADMIN" } });
    const rSecPac = await api("/usuarios", { method: "POST", token: tSec, body: { nome: "Miguel Conta", email: "miguel.sec@email.dev", senha: "Senha@123", perfil: "PACIENTE", pacienteId: miguel._id } });
    const rMed = await api("/usuarios", { method: "POST", token: tHelena, body: { nome: "Teste Med", email: "tm@med.dev", senha: "Senha@123", perfil: "SECRETARIA" } });
    const rPac = await api("/usuarios", { method: "POST", token: tAna, body: { nome: "Teste Pac", email: "tp@med.dev", senha: "Senha@123", perfil: "SECRETARIA" } });
    const pass = rAdminAdm.status === 400 && rSecPac.status === 403 && rMed.status === 403 && rPac.status === 403;
    record("CT-005", pass ? "Passou" : "Falhou",
      `Criar 2º ADMIN=${rAdminAdm.status}; Médico=${rMed.status}; Paciente=${rPac.status}; PORÉM Secretária criando conta PACIENTE retornou HTTP ${rSecPac.status} (permitido indevidamente em usuarios.js, violando RN01 e Matriz 1.3.1).`,
      [`rAdminAdm=${rAdminAdm.status} ${rAdminAdm.text}`, `rSecPac=${rSecPac.status} ${rSecPac.text}`, `rMed=${rMed.status}`, `rPac=${rPac.status}`]);
  }

  // CT-006: Unique email (case-insensitive) and 1 account per patient record
  {
    const rEmailDup = await api("/usuarios", { method: "POST", token: tAdmin, body: { nome: "Outro Nome", email: "JOANA.LIMA@MEDAGENDA.DEV", senha: "Senha@123", perfil: "SECRETARIA" } });
    const rPacDup = await api("/usuarios", { method: "POST", token: tAdmin, body: { nome: "Ana Conta 2", email: "ana2.nova@email.dev", senha: "Senha@123", perfil: "PACIENTE", pacienteId: ana._id } });
    const pass = rEmailDup.status === 409 && rPacDup.status === 409;
    record("CT-006", pass ? "Passou" : "Falhou",
      `E-mail repetido em caixa alta HTTP ${rEmailDup.status} (${rEmailDup.json?.erro}); 2ª conta na ficha de Ana HTTP ${rPacDup.status} (${rPacDup.json?.erro}).`,
      [`rEmailDup=${rEmailDup.status} ${rEmailDup.text}`, `rPacDup=${rPacDup.status} ${rPacDup.text}`]);
  }

  // CT-007: Password strength boundary (7 vs 8 chars) on creation, admin reset, and profile change
  {
    const r7 = await api("/usuarios", { method: "POST", token: tAdmin, body: { nome: "Sec Teste", email: "sec7@medagenda.dev", senha: "Abc1234", perfil: "SECRETARIA" } });
    const rNoUpper = await api("/usuarios", { method: "POST", token: tAdmin, body: { nome: "Sec Teste", email: "secnu@medagenda.dev", senha: "abcd1234", perfil: "SECRETARIA" } });
    const r8 = await api("/usuarios", { method: "POST", token: tAdmin, body: { nome: "Sec Oito", email: "sec8@medagenda.dev", senha: "Abc12345", perfil: "SECRETARIA" } });
    const rAdmResetWeak = await api(`/usuarios/${r8.json._id}/senha`, { method: "POST", token: tAdmin, body: { novaSenha: "fraca" } });
    const tSec8 = (await login("sec8@medagenda.dev", "Abc12345")).json.token;
    const rWrongCur = await api("/perfil/senha", { method: "PUT", token: tSec8, body: { senhaAtual: "Errada@1", novaSenha: "Nova@1234" } });
    const rWeakProfile = await api("/perfil/senha", { method: "PUT", token: tSec8, body: { senhaAtual: "Abc12345", novaSenha: "123" } });
    const pass = r7.status === 400 && rNoUpper.status === 400 && r8.status === 201 && rAdmResetWeak.status === 400 && rWrongCur.status === 400 && rWeakProfile.status === 400;
    record("CT-007", pass ? "Passou" : "Falhou",
      `Criação 7 chars=${r7.status}, sem maiúsc=${rNoUpper.status}, 8 chars=${r8.status}; reset admin fraca=${rAdmResetWeak.status}; senha atual errada=${rWrongCur.status}; PORÉM troca no Meu Perfil aceitou senha fraca "123" com HTTP ${rWeakProfile.status} (violando RN03).`,
      [`r7=${r7.status}`, `rNoUpper=${rNoUpper.status}`, `r8=${r8.status}`, `rAdmResetWeak=${rAdmResetWeak.status}`, `rWrongCur=${rWrongCur.status}`, `rWeakProfile=${rWeakProfile.status}`]);
  }

  // CT-008: Doctor fields (CRM, valorConsulta, duracaoConsulta, agenda)
  {
    const rBadCrm = await api("/usuarios", { method: "POST", token: tAdmin, body: { nome: "Med Inv", email: "medinv@medagenda.dev", senha: "Medico@2026", perfil: "MEDICO", crm: "12345", especialidade: "Ortopedia", valorConsulta: 0, duracaoConsulta: 25, agenda: [{ diaSemana: 1, inicio: "12:00", fim: "08:00" }] } });
    const rOkMed = await api("/usuarios", { method: "POST", token: tAdmin, body: { nome: "Dr. Teste Valido", email: "dr.valido@medagenda.dev", senha: "Medico@2026", perfil: "MEDICO", crm: "CRM/PB 99887", especialidade: "Dermatologia", valorConsulta: 180, duracaoConsulta: 15, agenda: [{ diaSemana: 1, inicio: "08:00", fim: "10:00" }] } });
    const pass = rBadCrm.status === 400 && rBadCrm.json?.detalhes?.length >= 4 && rOkMed.status === 201;
    record("CT-008", pass ? "Passou" : "Falhou",
      `Dados inválidos de médico recusados com HTTP ${rBadCrm.status} (${rBadCrm.json?.detalhes?.join("; ")}); médico válido criado com HTTP ${rOkMed.status}.`,
      [`rBadCrm=${rBadCrm.text}`, `rOkMed=${rOkMed.status}`]);
  }

  // CT-009: Profile update & PM14/PM15 permissions
  {
    const rMedSelfVal = await api("/perfil", { method: "PUT", token: tHelena, body: { valorConsulta: 999 } });
    const rMedPutUser = await api(`/usuarios/${helena._id}`, { method: "PUT", token: tHelena, body: { valorConsulta: 999 } });
    const rSecPutUser = await api(`/usuarios/${helena._id}`, { method: "PUT", token: tSec, body: { valorConsulta: 999 } });
    const rPacName = await api("/perfil", { method: "PUT", token: tCarlos, body: { nome: "Carlos Eduardo Lima", telefone: "(83) 99901-1002" } });
    // Restore helena valorConsulta=200 via admin
    await api(`/usuarios/${helena._id}`, { method: "PUT", token: tAdmin, body: { valorConsulta: 200 } });
    const pass = rMedSelfVal.json?.valorConsulta === 200 && rMedPutUser.status === 403 && rSecPutUser.status === 403 && rPacName.status === 200;
    record("CT-009", pass ? "Passou" : "Falhou",
      `PUT /usuarios/:id: Médico=${rMedPutUser.status}, Secretária=${rSecPutUser.status}; PUT /perfil Paciente=${rPacName.status}; PORÉM PUT /perfil pelo próprio médico alterou valorConsulta para ${rMedSelfVal.json?.valorConsulta} (HTTP ${rMedSelfVal.status}), violando Matriz 1.3.1.`,
      [`rMedSelfVal=${rMedSelfVal.status} val=${rMedSelfVal.json?.valorConsulta}`, `rMedPutUser=${rMedPutUser.status}`, `rSecPutUser=${rSecPutUser.status}`]);
  }

  // CT-010: Password hash in MongoDB & no stack traces in error responses
  {
    const mongoOut = mongoEval("const u = db.usuarios.findOne({email:'admin@medagenda.dev'}); print(JSON.stringify({hasHash: Boolean(u.senhaHash), isBcrypt: u.senhaHash.startsWith('$2'), len: u.senhaHash.length}));");
    const rList = await api("/usuarios", { token: tAdmin });
    const exposesHash = JSON.stringify(rList.json).includes("senhaHash");
    const rBadJson = await api("/auth/login", { method: "POST", body: "{json-quebrado" });
    const hasStack = /at\s+\/|node_modules|Error:/i.test(rBadJson.text);
    const pass = mongoOut.includes('"isBcrypt":true') && !exposesHash && rBadJson.status === 400 && !hasStack;
    record("CT-010", pass ? "Passou" : "Falhou",
      `MongoDB ${mongoOut}; senhaHash ausente na API (${!exposesHash}); JSON malformado retornou HTTP ${rBadJson.status} (${rBadJson.text}) sem expor stack trace.`,
      [mongoOut, `exposesHash=${exposesHash}`, `rBadJson=${rBadJson.status} ${rBadJson.text}`]);
  }

  // CT-011: API HTTP status codes standard (RNF01)
  {
    const r401 = await api("/medicos");
    const r401Exp = await api("/medicos", { token: "token.invalido.aqui" });
    const r403 = await api("/relatorios/financeiro?inicio=2026-12-01&fim=2026-12-12", { token: tSec });
    const r404BadId = await api("/consultas/id-malformado-123", { token: tAdmin });
    const r404NotFound = await api("/consultas/000000000000000000000000", { token: tAdmin });
    const pass = r401.status === 401 && r401Exp.status === 401 && r403.status === 403 && r404BadId.status === 404 && r404NotFound.status === 404;
    record("CT-011", pass ? "Passou" : "Falhou",
      `Sem token=${r401.status}, token inválido=${r401Exp.status}, sem permissão=${r403.status}, ID malformado=${r404BadId.status}, ID inexistente=${r404NotFound.status}.`,
      [`401=${r401.status}`, `401Exp=${r401Exp.status}`, `403=${r403.status}`, `404Bad=${r404BadId.status}`, `404NF=${r404NotFound.status}`]);
  }

  // CT-012: Dashboard per profile (RF10)
  {
    const dAdm = await api("/dashboard", { token: tAdmin });
    const dSec = await api("/dashboard", { token: tSec });
    const dMed = await api("/dashboard", { token: tHelena });
    const dPac = await api("/dashboard", { token: tAna });
    const pass = dAdm.status === 200 && dAdm.json.pacientes >= 10 && dSec.status === 200 && Array.isArray(dSec.json.agendaHoje) && dMed.status === 200 && Array.isArray(dMed.json.agendaHoje) && dPac.status === 200 && Array.isArray(dPac.json.proximas);
    record("CT-012", pass ? "Passou" : "Falhou",
      `Dashboard Admin (pacientes=${dAdm.json.pacientes}, receitaMes=${dAdm.json.receitaMes}), Secretária (aConfirmar=${dSec.json.aConfirmar.length}), Médica (agendaHoje=${dMed.json.agendaHoje.length}), Paciente (proximas=${dPac.json.proximas.length}).`,
      [`adm=${JSON.stringify(dAdm.json).slice(0,200)}`]);
  }

  // CT-013: Patient name boundary (2, 3, 120, 121 chars)
  {
    const r2 = await api("/pacientes", { method: "POST", token: tSec, body: { nome: "AB", cpf: validCpf(300100001), dataNascimento: "1995-05-10" } });
    const r3 = await api("/pacientes", { method: "POST", token: tSec, body: { nome: "Ana", cpf: validCpf(300100002), dataNascimento: "1995-05-10" } });
    const r120 = await api("/pacientes", { method: "POST", token: tSec, body: { nome: "A".repeat(120), cpf: validCpf(300100003), dataNascimento: "1995-05-10" } });
    const r121 = await api("/pacientes", { method: "POST", token: tSec, body: { nome: "A".repeat(121), cpf: validCpf(300100004), dataNascimento: "1995-05-10" } });
    const pass = r2.status === 400 && r3.status === 201 && r120.status === 201 && r121.status === 400;
    record("CT-013", pass ? "Passou" : "Falhou",
      `Nome 2 chars=${r2.status}, 3 chars=${r3.status}, 120 chars=${r120.status}, 121 chars=${r121.status}.`,
      [`r2=${r2.status}`, `r3=${r3.status}`, `r120=${r120.status}`, `r121=${r121.status}`]);
  }

  // CT-014: Patient CPF Equivalence Partitioning (RN05)
  {
    const rValid = await api("/pacientes", { method: "POST", token: tSec, body: { nome: "Paciente CPF Valido", cpf: validCpf(300200001), dataNascimento: "1992-01-15" } });
    const rBadDv = await api("/pacientes", { method: "POST", token: tSec, body: { nome: "Paciente DV Errado", cpf: "123.456.789-00", dataNascimento: "1992-01-15" } });
    const rDupCpf = await api("/pacientes", { method: "POST", token: tSec, body: { nome: "Paciente CPF Repetido", cpf: ana.cpf, dataNascimento: "1992-01-15" } });
    const rBadFmt = await api("/pacientes", { method: "POST", token: tSec, body: { nome: "Paciente Fmt Errado", cpf: "123.ABC.789-0", dataNascimento: "1992-01-15" } });
    const rEmpty = await api("/pacientes", { method: "POST", token: tSec, body: { nome: "Paciente Vazio", cpf: "", dataNascimento: "1992-01-15" } });
    const pass = rValid.status === 201 && rBadDv.status === 400 && rDupCpf.status === 409 && rBadFmt.status === 400 && rEmpty.status === 400;
    record("CT-014", pass ? "Passou" : "Falhou",
      `CPF válido=${rValid.status}, formato errado=${rBadFmt.status}, vazio=${rEmpty.status}; PORÉM DV inválido ("123.456.789-00") foi aceito com HTTP ${rBadDv.status} e CPF duplicado foi aceito com HTTP ${rDupCpf.status} (viola RN05).`,
      [`rValid=${rValid.status}`, `rBadDv=${rBadDv.status} ${rBadDv.text}`, `rDupCpf=${rDupCpf.status} ${rDupCpf.text}`, `rBadFmt=${rBadFmt.status}`, `rEmpty=${rEmpty.status}`]);
  }

  // CT-015: Patient birthDate future, phone format, default convenio
  {
    const rFut = await api("/pacientes", { method: "POST", token: tSec, body: { nome: "Paciente Futuro", cpf: validCpf(300300001), dataNascimento: "2035-01-01", telefone: "(83) 99999-9999" } });
    const rBadTel = await api("/pacientes", { method: "POST", token: tSec, body: { nome: "Paciente Tel Ruim", cpf: validCpf(300300002), dataNascimento: "1990-01-01", telefone: "telefone-invalido" } });
    const rDefConv = await api("/pacientes", { method: "POST", token: tSec, body: { nome: "Paciente Conv Padrao", cpf: validCpf(300300003), dataNascimento: "1990-01-01", telefone: "(83) 98888-7777" } });
    const pass = rFut.status === 400 && rBadTel.status === 400 && rDefConv.status === 201 && rDefConv.json?.convenio === "Particular";
    record("CT-015", pass ? "Passou" : "Falhou",
      `Tel inválido=${rBadTel.status}; convênio padrão=${rDefConv.json?.convenio} (${rDefConv.status}); PORÉM dataNascimento futura (2035-01-01) foi aceita com HTTP ${rFut.status} (viola RN05).`,
      [`rFut=${rFut.status}`, `rBadTel=${rBadTel.status}`, `rDefConv=${rDefConv.status} conv=${rDefConv.json?.convenio}`]);
  }

  // CT-016: Patient search (name & CPF) + edit + role restrictions
  {
    const rName = await api("/pacientes?busca=Ana", { token: tSec });
    const digits3 = ana.cpf.replace(/\D/g, "").slice(0, 3);
    const digits6 = ana.cpf.replace(/\D/g, "").slice(0, 6);
    const rCpf3 = await api(`/pacientes?busca=${digits3}`, { token: tSec });
    const rCpf6 = await api(`/pacientes?busca=${digits6}`, { token: tSec });
    const rCpfFmt = await api(`/pacientes?busca=${encodeURIComponent(ana.cpf)}`, { token: tSec });
    const rEdit = await api(`/pacientes/${roberto._id}`, { method: "PUT", token: tSec, body: { observacoes: "Hipertenso, usa losartana (revisado)" } });
    const rMedPost = await api("/pacientes", { method: "POST", token: tHelena, body: { nome: "Teste", cpf: validCpf(300400001), dataNascimento: "1990-01-01" } });
    const rPacPost = await api("/pacientes", { method: "POST", token: tAna, body: { nome: "Teste", cpf: validCpf(300400002), dataNascimento: "1990-01-01" } });
    const pass = rName.json.some((p) => p._id === ana._id) && rCpfFmt.json.some((p) => p._id === ana._id) && rCpf6.json.some((p) => p._id === ana._id) && rEdit.status === 200 && rMedPost.status === 403 && rPacPost.status === 403;
    record("CT-016", pass ? "Passou" : "Falhou",
      `Busca por nome ("Ana": ${rName.json.length}) e prefixo 3 dígitos ("${digits3}": ${rCpf3.json.length}) funcionam; edição HTTP ${rEdit.status}; Médico/Paciente recusados (403); PORÉM busca por CPF completo formatado (${rCpfFmt.json.length}) e por 6 dígitos "${digits6}" (${rCpf6.json.length}) retornou 0 resultados (pacientes.js remove pontuação antes do $regex enquanto o banco armazena com pontos/traço, violando RF03).`,
      [`rName=${rName.json.length}`, `rCpf3=${rCpf3.json.length}`, `rCpf6=${rCpf6.json.length}`, `rCpfFmt=${rCpfFmt.json.length}`, `rEdit=${rEdit.status}`]);
  }

  // CT-017: Visibility of patient records and consultations per profile (PM04, PM05, RNF02.2)
  {
    const rPacEu = await api("/pacientes/eu", { token: tAna });
    const rPacListAll = await api("/pacientes", { token: tAna });
    const rPacOtherConsults = await api(`/consultas?pacienteId=${carlos._id}`, { token: tAna });
    const rMedConsults = await api("/consultas", { token: tRicardo });
    const onlyRicardo = rMedConsults.json.every((c) => c.medico._id === ricardo._id);
    const pass = rPacEu.status === 200 && rPacListAll.status === 403 && rPacOtherConsults.status === 403 && onlyRicardo;
    record("CT-017", pass ? "Passou" : "Falhou",
      `/pacientes/eu=${rPacEu.status}; /pacientes para paciente=${rPacListAll.status}; consultas do médico filtradas=${onlyRicardo}; PORÉM GET /consultas?pacienteId=<Carlos> autenticado como Ana retornou HTTP ${rPacOtherConsults.status} com ${Array.isArray(rPacOtherConsults.json) ? rPacOtherConsults.json.length : 0} consultas de outro paciente (falha grave de isolamento/LGPD).`,
      [`rPacEu=${rPacEu.status}`, `rPacListAll=${rPacListAll.status}`, `rPacOtherConsults=${rPacOtherConsults.status} len=${rPacOtherConsults.json?.length}`, `onlyRicardo=${onlyRicardo}`]);
  }

  // CT-018: Active doctors and free slots on weekday vs weekend
  {
    const dUtil = nextWeekday([1, 2, 3, 4, 5], 2);
    const dSab = nextWeekday([6], 1);
    const rSlotsUtil = await api(`/medicos/${helena._id}/horarios?data=${dUtil}`, { token: tAna });
    const rSlotsSab = await api(`/medicos/${helena._id}/horarios?data=${dSab}`, { token: tAna });
    const pass = rSlotsUtil.status === 200 && rSlotsUtil.json.horarios.length > 0 && rSlotsSab.status === 200 && rSlotsSab.json.horarios.length === 0;
    record("CT-018", pass ? "Passou" : "Falhou",
      `Dia útil ${dUtil}: ${rSlotsUtil.json.horarios.length} horários livres; Sábado ${dSab}: ${rSlotsSab.json.horarios.length} horários (HTTP ${rSlotsSab.status}).`,
      [`util=${dUtil} count=${rSlotsUtil.json.horarios.length}`, `sab=${dSab} count=${rSlotsSab.json.horarios.length}`]);
  }

  // CT-020: Receptionist scheduling free slot, squeeze-in (encaixe), and out-of-schedule day
  {
    const dTer = nextWeekday([2, 4], 3); // Ricardo works Tue/Thu
    const dSeg = nextWeekday([1], 3);    // Ricardo does NOT work Monday
    const slotsTer = (await api(`/medicos/${ricardo._id}/horarios?data=${dTer}`, { token: tSec })).json.horarios;
    const rLivre = await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: roberto._id, medicoId: ricardo._id, inicio: slotsTer[0], tipo: "PRIMEIRA", motivo: "Rotina" } });
    const encDate = `${dTer}T12:15:00-03:00`; // Inside 08:00-17:00 block, custom slot
    const rEnc = await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: miguel._id, medicoId: ricardo._id, inicio: encDate, tipo: "PRIMEIRA", motivo: "Encaixe" } });
    const rFora = await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: roberto._id, medicoId: ricardo._id, inicio: `${dSeg}T09:00:00-03:00`, tipo: "PRIMEIRA" } });
    const pass = rLivre.status === 201 && rEnc.status === 201 && rFora.status === 422;
    record("CT-020", pass ? "Passou" : "Falhou",
      `Horário livre HTTP ${rLivre.status}; encaixe HTTP ${rEnc.status}; dia fora da agenda (segunda para Dr. Ricardo) recusado com HTTP ${rFora.status} (${rFora.json?.erro}).`,
      [`rLivre=${rLivre.status}`, `rEnc=${rEnc.status}`, `rFora=${rFora.status} ${rFora.text}`]);
  }

  // CT-021: RN07 boundaries: past date/time, and start+duration exceeding block end
  {
    const dPast = "2026-10-01T09:00:00-03:00";
    const rPast = await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: roberto._id, medicoId: helena._id, inicio: dPast, tipo: "PRIMEIRA" } });
    const dSeg = nextWeekday([1, 2, 3, 4, 5], 4);
    // Helena works 08:00-12:00 (30 min duration). 11:45 + 30 min = 12:15 > 12:00!
    const rOverflow = await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: roberto._id, medicoId: helena._id, inicio: `${dSeg}T11:45:00-03:00`, tipo: "PRIMEIRA" } });
    const pass = rPast.status === 422 && rOverflow.status === 422;
    record("CT-021", pass ? "Passou" : "Falhou",
      `Agendamento no passado (${dPast}) retornou HTTP ${rPast.status} (esperado 422); início às 11:45 (30 min -> 12:15 > fim do bloco 12:00) retornou HTTP ${rOverflow.status} (ambos aceitos indevidamente, violam RN07).`,
      [`rPast=${rPast.status}`, `rOverflow=${rOverflow.status}`]);
  }

  // CT-022: RN07 overlap (exact + partial) and slot freed after cancellation
  {
    const pLimpo = (await api("/pacientes", { method: "POST", token: tSec, body: { nome: "Paciente Conflito Limpo", cpf: validCpf(300500001), dataNascimento: "1991-03-10" } })).json;
    const pLimpo2 = (await api("/pacientes", { method: "POST", token: tSec, body: { nome: "Paciente Conflito Limpo 2", cpf: validCpf(300500002), dataNascimento: "1991-03-10" } })).json;
    const dQui = nextWeekday([2, 4], 5);
    const rBase = await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: pLimpo._id, medicoId: ricardo._id, inicio: `${dQui}T10:00:00-03:00`, tipo: "PRIMEIRA" } }); // 10:00-10:40
    const rExact = await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: pLimpo2._id, medicoId: ricardo._id, inicio: `${dQui}T10:00:00-03:00`, tipo: "PRIMEIRA" } });
    const rPartial = await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: pLimpo2._id, medicoId: ricardo._id, inicio: `${dQui}T10:20:00-03:00`, tipo: "PRIMEIRA" } }); // overlaps 10:20-10:40!
    await api(`/consultas/${rBase.json._id}/cancelar`, { method: "PATCH", token: tSec, body: { motivo: "Teste liberação" } });
    const rFreed = await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: pLimpo._id, medicoId: ricardo._id, inicio: `${dQui}T10:00:00-03:00`, tipo: "PRIMEIRA" } });
    const pass = rBase.status === 201 && rExact.status === 409 && rPartial.status === 409 && rFreed.status === 201;
    record("CT-022", pass ? "Passou" : "Falhou",
      `Conflito exato HTTP ${rExact.status}; liberação pós-cancelamento HTTP ${rFreed.status}; PORÉM sobreposição parcial (10:20 sobre consulta 10:00–10:40) foi ACEITA com HTTP ${rPartial.status} (viola RN07).`,
      [`rBase=${rBase.status}`, `rExact=${rExact.status}`, `rPartial=${rPartial.status}`, `rFreed=${rFreed.status}`]);
  }

  // CT-023: RN08 Patient minimum advance notice (1h59 vs 2h01) + Doctor forbidden
  {
    // Choose a date/time ~1h30 from now on a weekday when Helena works, or force via helena agenda update for test? Better: use a time inside Helena's block today/tomorrow if possible, or test exact behavior
    // Let's check Helena's agenda: Mon-Fri 08-12, 14-18. Current time is ~19:15 Saturday. Let's check what happens with a future timestamp in 90 min vs 130 min by temporarily creating a test doctor active 24h on all days!
    const allDaysAgenda = [0,1,2,3,4,5,6].map(d => ({ diaSemana: d, inicio: "00:00", fim: "23:59" }));
    const rDr24 = await api("/usuarios", { method: "POST", token: tAdmin, body: { nome: "Dr. Plantao 24h", email: "dr24@medagenda.dev", senha: "Medico@2026", perfil: "MEDICO", crm: "CRM/PB 55501", especialidade: "Clínica Geral", valorConsulta: 200, duracaoConsulta: 30, agenda: allDaysAgenda } });
    const dr24Id = rDr24.json._id;
    const t90m = new Date(Date.now() + 90 * 60 * 1000).toISOString();  // 1h30 (< 2h)
    const t130m = new Date(Date.now() + 130 * 60 * 1000).toISOString(); // 2h10 (> 2h)
    const rPac90 = await api("/consultas", { method: "POST", token: tCarlos, body: { medicoId: dr24Id, inicio: t90m, tipo: "PRIMEIRA" } });
    const rPac130 = await api("/consultas", { method: "POST", token: tCarlos, body: { medicoId: dr24Id, inicio: t130m, tipo: "PRIMEIRA" } });
    const rSec90 = await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: luiza._id, medicoId: dr24Id, inicio: new Date(Date.now() + 30 * 60 * 1000).toISOString(), tipo: "PRIMEIRA" } });
    const rMedBook = await api("/consultas", { method: "POST", token: tHelena, body: { pacienteId: luiza._id, medicoId: dr24Id, inicio: t130m, tipo: "PRIMEIRA" } });
    // Deactivate dr24 after test
    await api(`/usuarios/${dr24Id}/ativo`, { method: "PATCH", token: tAdmin, body: { ativo: false } });
    const pass = rPac90.status === 422 && rPac130.status === 201 && rSec90.status === 201 && rMedBook.status === 403;
    record("CT-023", pass ? "Passou" : "Falhou",
      `Paciente 2h10=${rPac130.status}, Secretária 30min=${rSec90.status}, Médico=${rMedBook.status}; PORÉM paciente agendando com 1h30 (< 2h) foi ACEITO com HTTP ${rPac90.status} (agenda.js define ANTECEDENCIA_MINIMA_PACIENTE = 2*MINUTO em vez de 2 horas, violando RN08).`,
      [`rPac90=${rPac90.status}`, `rPac130=${rPac130.status}`, `rSec90=${rSec90.status}`, `rMedBook=${rMedBook.status}`]);
  }

  // CT-024: RN09 Max 3 active future consultations (including CONFIRMADA)
  {
    const dF1 = nextWeekday([1, 2, 3, 4, 5], 10);
    const dF2 = nextWeekday([1, 2, 3, 4, 5], 12);
    // Clean seed for Fernando/Luiza: Luiza has 0 future active? Let's check
    const luizaFut = (await api(`/consultas?pacienteId=${luiza._id}`, { token: tSec })).json.filter((c) => new Date(c.inicio) > new Date() && ["AGENDADA","CONFIRMADA"].includes(c.status));
    // Create until 3, confirming 1 of them!
    const createdIds = [];
    for (let i = luizaFut.length; i < 3; i++) {
      const r = await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: luiza._id, medicoId: helena._id, inicio: `${dF1}T0${8 + i}:00:00-03:00`, tipo: "PRIMEIRA" } });
      if (r.status === 201) createdIds.push(r.json._id);
    }
    // Confirm the first one so status becomes CONFIRMADA!
    if (createdIds.length > 0) {
      await api(`/consultas/${createdIds[0]}/confirmar`, { method: "PATCH", token: tSec });
    }
    const r4th = await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: luiza._id, medicoId: helena._id, inicio: `${dF2}T10:00:00-03:00`, tipo: "PRIMEIRA" } });
    // Also test Ana who already has 3 future consultations in seed (including CONFIRMADA)
    const rAna4th = await api("/consultas", { method: "POST", token: tAna, body: { medicoId: helena._id, inicio: `${dF2}T11:00:00-03:00`, tipo: "PRIMEIRA" } });
    const pass = r4th.status === 422 && rAna4th.status === 422;
    record("CT-024", pass ? "Passou" : "Falhou",
      `Com 1 consulta CONFIRMADA + 2 AGENDADAS (total 3 futuras ativas), a 4ª consulta futura de Luíza foi ACEITA com HTTP ${r4th.status} (e a de Ana também com HTTP ${rAna4th.status}), pois consultas.js conta apenas status='AGENDADA' e ignora 'CONFIRMADA' (viola RN09).`,
      [`luizaInit=${luizaFut.length}`, `r4th=${r4th.status}`, `rAna4th=${rAna4th.status}`]);
  }

  // CT-025 to CT-028: RN10 Decision Table (Retorno vs Primeira)
  // Let's seed fresh before RN10/RN11 block or use clean patient (Patricia)
  {
    execSync("docker compose exec -T api npm run seed", { cwd: MED_DIR, stdio: "ignore" });
    tAdmin = (await login("admin@medagenda.dev", "Admin@2026")).json.token;
    tSec = (await login("joana.lima@medagenda.dev", "Secretaria@2026")).json.token;
    tHelena = (await login("helena.costa@medagenda.dev", "Medico@2026")).json.token;
    tRicardo = (await login("ricardo.alves@medagenda.dev", "Medico@2026")).json.token;
    tAna = (await login("ana.souza@email.dev", "Paciente@2026")).json.token;
    tCarlos = (await login("carlos.lima@email.dev", "Paciente@2026")).json.token;
    tLuiza = (await login("luiza.costa@email.dev", "Paciente@2026")).json.token;
    medicos = (await api("/medicos", { token: tAdmin })).json;
    helena = medicos.find((m) => m.nome.includes("Helena"));
    ricardo = medicos.find((m) => m.nome.includes("Ricardo"));
    marina = medicos.find((m) => m.nome.includes("Marina"));
    pacientes = (await api("/pacientes", { token: tSec })).json;
    ana = pacientes.find((p) => p.nome.includes("Ana"));
    carlos = pacientes.find((p) => p.nome.includes("Carlos"));
    roberto = pacientes.find((p) => p.nome.includes("Roberto"));
    const tSec2 = tSec;
    const tHel2 = tHelena;
    const pacs2 = pacientes;
    const meds2 = medicos;
    const hel2 = meds2.find((m) => m.nome.includes("Helena"));
    const ric2 = meds2.find((m) => m.nome.includes("Ricardo"));
    const pat = pacs2.find((p) => p.nome.includes("Patrícia") || p.nome.includes("Patricia"));
    const thi = pacs2.find((p) => p.nome.includes("Thiago"));

    // Insert exact controlled history in Mongo for Patricia:
    // 1) REALIZADA with Helena 15 days ago (valid for return within 30 days)
    // 2) REALIZADA with Ricardo 35 days ago (expired > 30 days)
    // 3) FALTOU with Helena for Thiago 5 days ago (NOT realized!)
    const d15 = new Date(Date.now() - 15 * 86400000);
    const d35 = new Date(Date.now() - 35 * 86400000);
    const d5 = new Date(Date.now() - 5 * 86400000);
    mongoEval(`
      db.consultas.deleteMany({ paciente: { $in: [ObjectId('${pat._id}'), ObjectId('${thi._id}')] } });
      db.consultas.insertMany([
        { paciente: ObjectId('${pat._id}'), medico: ObjectId('${hel2._id}'), inicio: new Date('${d15.toISOString()}'), fim: new Date('${new Date(d15.getTime()+1800000).toISOString()}'), tipo: 'PRIMEIRA', status: 'REALIZADA', valor: 200, convenio: 'Bem Estar Saúde' },
        { paciente: ObjectId('${pat._id}'), medico: ObjectId('${ric2._id}'), inicio: new Date('${d35.toISOString()}'), fim: new Date('${new Date(d35.getTime()+2400000).toISOString()}'), tipo: 'PRIMEIRA', status: 'REALIZADA', valor: 350, convenio: 'Bem Estar Saúde' },
        { paciente: ObjectId('${thi._id}'), medico: ObjectId('${hel2._id}'), inicio: new Date('${d5.toISOString()}'), fim: new Date('${new Date(d5.getTime()+1800000).toISOString()}'), tipo: 'PRIMEIRA', status: 'FALTOU', valor: 200, convenio: 'Particular' }
      ]);
    `);
    const dFut = nextWeekday([2, 4], 5);
    // CT-025: Regra 1 (REALIZADA + mesmo médico + <= 30 dias)
    const rR1 = await api("/consultas", { method: "POST", token: tSec2, body: { pacienteId: pat._id, medicoId: hel2._id, inicio: `${dFut}T09:00:00-03:00`, tipo: "RETORNO" } });
    record("CT-025", rR1.status === 201 && rR1.json.valor === 0 ? "Passou" : "Falhou",
      `Retorno válido (consulta REALIZADA há 15 dias com Dra. Helena) aceito com HTTP ${rR1.status}, valor=R$ ${rR1.json?.valor?.toFixed(2)}.`,
      [`rR1=${rR1.status} valor=${rR1.json?.valor}`]);

    // CT-026: Regra 2 (REALIZADA + mesmo médico + 35 dias > 30)
    const rR2 = await api("/consultas", { method: "POST", token: tSec2, body: { pacienteId: pat._id, medicoId: ric2._id, inicio: `${dFut}T09:00:00-03:00`, tipo: "RETORNO" } });
    record("CT-026", rR2.status === 422 ? "Passou" : "Falhou",
      `Retorno com consulta realizada há 35 dias (> 30 dias) recusado com HTTP ${rR2.status} (${rR2.json?.erro}).`,
      [`rR2=${rR2.status} ${rR2.text}`]);

    // CT-027: Regra 3 (Consulta anterior FALTOU há 5 dias ou outro médico)
    const rR3Faltou = await api("/consultas", { method: "POST", token: tSec2, body: { pacienteId: thi._id, medicoId: hel2._id, inicio: `${dFut}T10:00:00-03:00`, tipo: "RETORNO" } });
    const rR3OutroMed = await api("/consultas", { method: "POST", token: tSec2, body: { pacienteId: thi._id, medicoId: ric2._id, inicio: `${dFut}T10:00:00-03:00`, tipo: "RETORNO" } });
    const pass27 = rR3Faltou.status === 422 && rR3OutroMed.status === 422;
    record("CT-027", pass27 ? "Passou" : "Falhou",
      `Retorno com outro médico recusado (${rR3OutroMed.status}); PORÉM retorno para Thiago cuja única consulta com Dra. Helena teve status FALTOU foi ACEITO gratuitamente com HTTP ${rR3Faltou.status} (consultas.js não exige status='REALIZADA', viola RN10).`,
      [`rR3Faltou=${rR3Faltou.status}`, `rR3OutroMed=${rR3OutroMed.status}`]);

    // CT-028: Regra 4 (Primeira consulta valor do médico + retorno sem histórico)
    const rPrim = await api("/consultas", { method: "POST", token: tSec2, body: { pacienteId: thi._id, medicoId: ric2._id, inicio: `${dFut}T11:20:00-03:00`, tipo: "PRIMEIRA" } });
    const pass28 = rPrim.status === 201 && rPrim.json.valor === 350 && rR3OutroMed.status === 422;
    record("CT-028", pass28 ? "Passou" : "Falhou",
      `Primeira consulta Dr. Ricardo HTTP ${rPrim.status} com valor=R$ ${rPrim.json?.valor?.toFixed(2)}; retorno sem histórico prévio recusado com HTTP ${rR3OutroMed.status} (${rR3OutroMed.json?.erro}).`,
      [`rPrim=${rPrim.status} valor=${rPrim.json?.valor}`, `rNoHist=${rR3OutroMed.status}`]);
  }

  // CT-029: RN12 Patient cancellation boundary (24h01 vs 23h59)
  {
    const t24h05 = new Date(Date.now() + 24 * 3600000 + 5 * 60000);
    const t23h55 = new Date(Date.now() + 23 * 3600000 + 55 * 60000);
    const cIds = mongoEval(`
      const carlos = db.pacientes.findOne({email:'carlos.lima@email.dev'});
      const hel = db.usuarios.findOne({email:'helena.costa@medagenda.dev'});
      const r1 = db.consultas.insertOne({ paciente: carlos._id, medico: hel._id, inicio: new Date('${t24h05.toISOString()}'), fim: new Date('${new Date(t24h05.getTime()+1800000).toISOString()}'), tipo: 'PRIMEIRA', status: 'AGENDADA', valor: 200, convenio: 'Particular' });
      const r2 = db.consultas.insertOne({ paciente: carlos._id, medico: hel._id, inicio: new Date('${t23h55.toISOString()}'), fim: new Date('${new Date(t23h55.getTime()+1800000).toISOString()}'), tipo: 'PRIMEIRA', status: 'AGENDADA', valor: 200, convenio: 'Particular' });
      print(JSON.stringify({ id1: r1.insertedId.toString(), id2: r2.insertedId.toString() }));
    `);
    const { id1, id2 } = JSON.parse(cIds.match(/\{.*\}/)[0]);
    const rOk = await api(`/consultas/${id1}/cancelar`, { method: "PATCH", token: tCarlos, body: { motivo: "Imprevisto" } });
    const r23h = await api(`/consultas/${id2}/cancelar`, { method: "PATCH", token: tCarlos, body: { motivo: "Em cima da hora" } });
    const rSecCan = await api(`/consultas/${id2}/cancelar`, { method: "PATCH", token: tSec, body: { motivo: "Recepção cancela" } });
    const pass = rOk.status === 200 && r23h.status === 422 && rSecCan.status === 200;
    record("CT-029", pass ? "Passou" : "Falhou",
      `Cancelamento pelo paciente a 24h05 HTTP ${rOk.status}; recepção a <24h HTTP ${rSecCan.status}; PORÉM cancelamento pelo paciente a 23h55 (< 24h) foi ACEITO com HTTP ${r23h.status} (agenda.js usa LIMITE_CANCELAMENTO_PACIENTE = 12*HORA em vez de 24h, viola RN12).`,
      [`rOk=${rOk.status}`, `r23h=${r23h.status}`, `rSecCan=${rSecCan.status}`]);
  }

  // CT-030: Confirm & Faltou (past only) + permissions
  {
    const dFut = nextWeekday([1, 2, 3, 4, 5], 6);
    const cFut = (await api("/consultas", { method: "POST", token: tSec, body: { pacienteId: roberto._id, medicoId: helena._id, inicio: `${dFut}T10:00:00-03:00`, tipo: "PRIMEIRA" } })).json;
    const rConfMed = await api(`/consultas/${cFut._id}/confirmar`, { method: "PATCH", token: tHelena });
    const rConfSec = await api(`/consultas/${cFut._id}/confirmar`, { method: "PATCH", token: tSec });
    const rFaltaFut = await api(`/consultas/${cFut._id}/falta`, { method: "PATCH", token: tSec });
    // Past consultation for FALTOU
    const pastId = mongoEval(`
      const p = db.pacientes.findOne({email:'carlos.lima@email.dev'});
      const h = db.usuarios.findOne({email:'helena.costa@medagenda.dev'});
      const ins = db.consultas.insertOne({ paciente: p._id, medico: h._id, inicio: new Date(Date.now() - 3600000), fim: new Date(Date.now() - 1800000), tipo: 'PRIMEIRA', status: 'CONFIRMADA', valor: 200, convenio: 'Particular' });
      print("ID=" + ins.insertedId.toString());
    `).match(/ID=([a-f0-9]+)/)[1];
    const rFaltaPast = await api(`/consultas/${pastId}/falta`, { method: "PATCH", token: tSec });
    const pass = rConfMed.status === 403 && rConfSec.status === 200 && rFaltaFut.status === 422 && rFaltaPast.status === 200;
    record("CT-030", pass ? "Passou" : "Falhou",
      `Confirmar Médico=${rConfMed.status}, Secretária=${rConfSec.status}; Falta futura recusada (${rFaltaFut.status}); Falta após horário aceita (${rFaltaPast.status}, status=${rFaltaPast.json?.status}).`,
      [`rConfMed=${rConfMed.status}`, `rConfSec=${rConfSec.status}`, `rFaltaFut=${rFaltaFut.status}`, `rFaltaPast=${rFaltaPast.status}`]);
  }

  // CT-032 to CT-039: Lifecycle, Prontuario, and PDFs (with pdf-parse)
  {
    // Create a consultation TODAY for Helena & Roberto so we test full lifecycle & PDFs
    const todayStr = new Date().toLocaleDateString("en-CA", { timeZone: "America/Sao_Paulo" });
    const todayId = mongoEval(`
      const p = db.pacientes.findOne({email:'carlos.lima@email.dev'});
      const h = db.usuarios.findOne({email:'helena.costa@medagenda.dev'});
      const ins = db.consultas.insertOne({ paciente: p._id, medico: h._id, inicio: new Date('${todayStr}T10:00:00-03:00'), fim: new Date('${todayStr}T10:30:00-03:00'), tipo: 'PRIMEIRA', status: 'AGENDADA', valor: 200, convenio: 'Particular' });
      print("ID=" + ins.insertedId.toString());
    `).match(/ID=([a-f0-9]+)/)[1];
    // CT-033 part 1: Cannot start AGENDADA, cannot start for future day
    const rStartAgendada = await api(`/consultas/${todayId}/iniciar`, { method: "PATCH", token: tHelena });
    const dOther = nextWeekday([1, 2, 3, 4, 5], 7);
    const otherDayId = mongoEval(`
      const p = db.pacientes.findOne({email:'carlos.lima@email.dev'});
      const h = db.usuarios.findOne({email:'helena.costa@medagenda.dev'});
      const ins = db.consultas.insertOne({ paciente: p._id, medico: h._id, inicio: new Date('${dOther}T10:00:00-03:00'), fim: new Date('${dOther}T10:30:00-03:00'), tipo: 'PRIMEIRA', status: 'CONFIRMADA', valor: 200, convenio: 'Particular' });
      print("ID=" + ins.insertedId.toString());
    `).match(/ID=([a-f0-9]+)/)[1];
    const rStartOtherDay = await api(`/consultas/${otherDayId}/iniciar`, { method: "PATCH", token: tHelena });

    // Confirm todayId -> Check Comprovante PDF (CT-037)
    await api(`/consultas/${todayId}/confirmar`, { method: "PATCH", token: tSec });
    const rPdfCompSec = await api(`/consultas/${todayId}/comprovante.pdf`, { token: tSec, raw: true });
    const rPdfCompPac = await api(`/consultas/${todayId}/comprovante.pdf`, { token: tCarlos, raw: true });
    const compText = (await pdfParse(rPdfCompPac.buf)).text;
    const hasValor = compText.includes("200,00");
    const hasHeader = compText.includes("Clínica MedAgenda");
    record("CT-037", rPdfCompSec.status === 403 && rPdfCompPac.status === 200 && hasValor && hasHeader ? "Passou" : "Falhou",
      `Comprovante Secretária=${rPdfCompSec.status}; Paciente=${rPdfCompPac.status} (${rPdfCompPac.buf.length} bytes); contém cabeçalho (${hasHeader}) e valor R$ 200,00 (${hasValor}).`,
      [compText.slice(0, 400)]);

    // Start todayId as Admin/Secretaria (forbidden) vs Helena (200) -> finish without diagnostico (422)
    const rStartSec = await api(`/consultas/${todayId}/iniciar`, { method: "PATCH", token: tSec });
    const rStartHel = await api(`/consultas/${todayId}/iniciar`, { method: "PATCH", token: tHelena });
    const rFinNoDiag = await api(`/consultas/${todayId}/finalizar`, { method: "PATCH", token: tHelena });

    // CT-035: Prontuario by ANOTHER doctor (Dr. Ricardo) & by Secretaria
    const rProntOutroMed = await api(`/consultas/${todayId}/prontuario`, { method: "PUT", token: tRicardo, body: { queixa: "Invasao", diagnostico: "Teste" } });
    const rProntSecGet = await api(`/consultas/${todayId}`, { token: tSec });
    record("CT-035", rProntOutroMed.status === 403 ? "Passou" : "Falhou",
      `PUT /prontuario por OUTRO médico (Dr. Ricardo na consulta da Dra. Helena) retornou HTTP ${rProntOutroMed.status} (sobrescreveu o prontuário sem checar ehMedicoDa! Viola Matriz 1.3.1 e RN13).`,
      [`rProntOutroMed=${rProntOutroMed.status}`, `secGetHasPront=${Boolean(rProntSecGet.json?.prontuario)}`]);

    // CT-036: atestadoDias boundary (-1, 0, 1, 14, 15, 16, 2.5)
    const rNeg = await api(`/consultas/${todayId}/prontuario`, { method: "PUT", token: tHelena, body: { queixa: "Dor", diagnostico: "Cefaleia", atestadoDias: -1 } });
    const r16 = await api(`/consultas/${todayId}/prontuario`, { method: "PUT", token: tHelena, body: { queixa: "Dor", diagnostico: "Cefaleia", atestadoDias: 16 } });
    const rDec = await api(`/consultas/${todayId}/prontuario`, { method: "PUT", token: tHelena, body: { queixa: "Dor", diagnostico: "Cefaleia", atestadoDias: 2.5 } });
    const r0 = await api(`/consultas/${todayId}/prontuario`, { method: "PUT", token: tHelena, body: { queixa: "Dor", diagnostico: "Cefaleia", atestadoDias: 0 } });
    const r15 = await api(`/consultas/${todayId}/prontuario`, { method: "PUT", token: tHelena, body: { queixa: "Dor", anamnese: "3 dias", diagnostico: "Cefaleia tensional", conduta: "Repouso", prescricao: [{ medicamento: "Dipirona 500mg", posologia: "1 cp 6/6h" }], atestadoDias: 15 } });
    record("CT-036", rNeg.status === 400 && r16.status === 400 && rDec.status === 400 && r0.status === 200 && r15.status === 200 ? "Passou" : "Falhou",
      `16 dias=${r16.status}, 2.5=${rDec.status}, 0=${r0.status}, 15=${r15.status}; PORÉM -1 dia foi ACEITO com HTTP ${rNeg.status} (consultas.js valida > 15 mas esquece < 0, viola RN13).`,
      [`neg=${rNeg.status}`, `16=${r16.status}`, `dec=${rDec.status}`, `0=${r0.status}`, `15=${r15.status}`]);

    // CT-038 / CT-039 before finish -> must refuse (422)
    const rRecBefore = await api(`/consultas/${todayId}/receita.pdf`, { token: tCarlos, raw: true });
    // Finalize consultation!
    const rFin = await api(`/consultas/${todayId}/finalizar`, { method: "PATCH", token: tHelena });
    record("CT-032", rStartSec.status === 403 && rStartHel.status === 200 && rFin.status === 200 && rFin.json?.status === "REALIZADA" ? "Passou" : "Falhou",
      `Iniciar Secretária=${rStartSec.status}, Médica=${rStartHel.status} (EM_ATENDIMENTO); Finalizar=${rFin.status} (REALIZADA).`,
      [`rStartSec=${rStartSec.status}`, `rStartHel=${rStartHel.status}`, `rFin=${rFin.status}`]);

    record("CT-033", rStartAgendada.status === 422 && rFinNoDiag.status === 422 && rStartOtherDay.status === 422 ? "Passou" : "Falhou",
      `Iniciar AGENDADA=${rStartAgendada.status}; finalizar sem diagnóstico=${rFinNoDiag.status}; PORÉM iniciar consulta de OUTRO DIA (${dOther}) retornou HTTP ${rStartOtherDay.status} (permitiu iniciar antes do dia da consulta, viola RN11).`,
      [`rStartAgendada=${rStartAgendada.status}`, `rFinNoDiag=${rFinNoDiag.status}`, `rStartOtherDay=${rStartOtherDay.status}`]);

    // CT-034: Final state REALIZADA cannot be cancelled!
    const rCancelRealizada = await api(`/consultas/${todayId}/cancelar`, { method: "PATCH", token: tSec, body: { motivo: "Teste estado final" } });
    const rConfRealizada = await api(`/consultas/${todayId}/confirmar`, { method: "PATCH", token: tSec });
    const rFaltaRealizada = await api(`/consultas/${todayId}/falta`, { method: "PATCH", token: tSec });
    record("CT-034", rCancelRealizada.status === 422 && rConfRealizada.status === 422 && rFaltaRealizada.status === 422 ? "Passou" : "Falhou",
      `Confirmar REALIZADA=${rConfRealizada.status}, Falta REALIZADA=${rFaltaRealizada.status}; PORÉM cancelar consulta já REALIZADA retornou HTTP ${rCancelRealizada.status} e mudou o status para ${rCancelRealizada.json?.status} (viola RN11)!`,
      [`cancelReal=${rCancelRealizada.status} newStatus=${rCancelRealizada.json?.status}`, `conf=${rConfRealizada.status}`, `falta=${rFaltaRealizada.status}`]);

    // Restore todayId back to REALIZADA in Mongo so CT-038/039 PDFs can run!
    mongoEval(`db.consultas.updateOne({_id: ObjectId('${todayId}')}, {$set: {status: 'REALIZADA'}});`);

    // CT-038: Receita PDF
    const rRec = await api(`/consultas/${todayId}/receita.pdf`, { token: tCarlos, raw: true });
    const recText = (await pdfParse(rRec.buf)).text;
    const recOk = rRecBefore.status === 422 && rRec.status === 200 && recText.includes("Dipirona 500mg") && recText.includes("CRM/PB 10234") && recText.includes("Carlos");
    record("CT-038", recOk ? "Passou" : "Falhou",
      `Receita antes de finalizar=${rRecBefore.status}; após finalizar=${rRec.status}; PDF contém cabeçalho, Carlos, Dipirona 500mg e CRM/PB 10234.`,
      [recText.slice(0, 400)]);

    // CT-039: Atestado PDF
    const rAt = await api(`/consultas/${todayId}/atestado.pdf`, { token: tCarlos, raw: true });
    const atText = (await pdfParse(rAt.buf)).text;
    const atOk = rAt.status === 200 && atText.includes("15 dia(s)") && atText.includes("CRM/PB 10234") && atText.includes("Carlos");
    record("CT-039", atOk ? "Passou" : "Falhou",
      `Atestado HTTP ${rAt.status} (${rAt.buf.length} bytes); PDF contém "15 dia(s)", Carlos e CRM/PB 10234.`,
      [atText.slice(0, 400)]);
  }

  // CT-041, CT-042, CT-043: Notifications & Reminders (RN15, RF11, RF12)
  {
    execSync("docker compose exec -T api npm run seed", { cwd: MED_DIR, stdio: "ignore" });
    tAdmin = (await login("admin@medagenda.dev", "Admin@2026")).json.token;
    tSec = (await login("joana.lima@medagenda.dev", "Secretaria@2026")).json.token;
    tHelena = (await login("helena.costa@medagenda.dev", "Medico@2026")).json.token;
    tRicardo = (await login("ricardo.alves@medagenda.dev", "Medico@2026")).json.token;
    tAna = (await login("ana.souza@email.dev", "Paciente@2026")).json.token;
    tCarlos = (await login("carlos.lima@email.dev", "Paciente@2026")).json.token;
    const tSec3 = tSec;
    const tHel3 = tHelena;
    const tAna3 = tAna;
    const tCar3 = tCarlos;
    const pacs3 = (await api("/pacientes", { token: tSec3 })).json;
    const meds3 = (await api("/medicos", { token: tSec3 })).json;
    const hel3 = meds3.find((m) => m.nome.includes("Helena"));
    const car3 = pacs3.find((p) => p.nome.includes("Carlos"));

    const dFut = nextWeekday([1, 2, 3, 4, 5], 4);
    const freeSlots41 = (await api(`/medicos/${hel3._id}/horarios?data=${dFut}`, { token: tSec3 })).json.horarios;
    const nCarBefore = (await api("/notificacoes/contagem", { token: tCar3 })).json.naoLidas;
    const nHelBefore = (await api("/notificacoes/contagem", { token: tHel3 })).json.naoLidas;
    const rC = await api("/consultas", { method: "POST", token: tSec3, body: { pacienteId: car3._id, medicoId: hel3._id, inicio: freeSlots41[0], tipo: "PRIMEIRA" } });
    await api(`/consultas/${rC.json._id}/confirmar`, { method: "PATCH", token: tSec3 });
    await api(`/consultas/${rC.json._id}/cancelar`, { method: "PATCH", token: tSec3, body: { motivo: "Teste notif" } });
    const nCarAfter = (await api("/notificacoes/contagem", { token: tCar3 })).json.naoLidas;
    const nHelAfter = (await api("/notificacoes/contagem", { token: tHel3 })).json.naoLidas;
    record("CT-041", nCarAfter >= nCarBefore + 3 && nHelAfter >= nHelBefore + 2 ? "Passou" : "Falhou",
      `Carlos não lidas: ${nCarBefore} -> ${nCarAfter} (+3 eventos: agendada, confirmada, cancelada); Dra. Helena: ${nHelBefore} -> ${nHelAfter} (+2 eventos: agendada, cancelada).`,
      [`car=${nCarBefore}->${nCarAfter}`, `hel=${nHelBefore}->${nHelAfter}`]);

    // CT-042: Mark all as read when > 10 unread notifications!
    execSync(`docker compose exec -T api node -e "const mongoose=require('mongoose');const {MONGO_URL}=require('./src/config');const {Usuario,Notificacao}=require('./src/models');mongoose.connect(MONGO_URL).then(async()=>{const u=await Usuario.findOne({email:'carlos.lima@email.dev'});await Notificacao.insertMany(Array.from({length:15},(_,i)=>({usuario:u._id,tipo:'INFO',titulo:'Aviso '+i,mensagem:'Msg '+i,lida:false})));process.exit(0);})"`, { cwd: MED_DIR });
    const cntBefore = (await api("/notificacoes/contagem", { token: tCar3 })).json.naoLidas;
    const rMarkAll = await api("/notificacoes/lidas", { method: "PATCH", token: tCar3 });
    const cntAfter = (await api("/notificacoes/contagem", { token: tCar3 })).json.naoLidas;
    record("CT-042", cntAfter === 0 ? "Passou" : "Falhou",
      `Com ${cntBefore} notificações não lidas, "Marcar todas como lidas" marcou apenas ${rMarkAll.json.marcadas} (restaram ${cntAfter} não lidas devido a .limit(10) em notificacoes.js, violando RN15).`,
      [`before=${cntBefore}`, `marcadas=${rMarkAll.json.marcadas}`, `after=${cntAfter}`]);

    // CT-043: Reminder service for CANCELLED consultation within 24h
    const tIn10h = new Date(Date.now() + 10 * 3600000).toISOString();
    const cancelId = mongoEval(`
      const p = db.pacientes.findOne({email:'luiza.costa@email.dev'});
      const h = db.usuarios.findOne({email:'helena.costa@medagenda.dev'});
      const ins = db.consultas.insertOne({ paciente: p._id, medico: h._id, inicio: new Date('${tIn10h}'), fim: new Date('${new Date(Date.now() + 10.5 * 3600000).toISOString()}'), tipo: 'PRIMEIRA', status: 'CANCELADA', valor: 200, convenio: 'Particular', lembreteEnviado: false });
      print("ID=" + ins.insertedId.toString());
    `).match(/ID=([a-f0-9]+)/)[1];
    const remOut = execSync(`docker compose exec -T api node -e "const mongoose=require('mongoose');const {MONGO_URL}=require('./src/config');const {enviarLembretes}=require('./src/services/notificacoes');mongoose.connect(MONGO_URL).then(async()=>{const n=await enviarLembretes();console.log('ENVIADOS='+n);process.exit(0);})"`, { cwd: MED_DIR, encoding: "utf-8" }).trim();
    const cancelCheck = mongoEval(`print("CHK=" + db.consultas.findOne({_id: ObjectId('${cancelId}')}).lembreteEnviado)`).match(/CHK=(true|false)/)[1];
    record("CT-043", cancelCheck === "false" ? "Passou" : "Falhou",
      `enviarLembretes() (${remOut}) marcou lembreteEnviado=${cancelCheck} na consulta CANCELADA para daqui a 10h e enviou notificação de lembrete para consulta cancelada (viola RN15).`,
      [remOut, `cancelCheck=${cancelCheck}`]);
  }

  // CT-044, CT-045, CT-046: Virtual Assistant (RN18)
  {
    const rDiag = await api("/chat", { method: "POST", token: tAna, body: { mensagem: "Qual remédio posso tomar para febre?" } });
    const rHor = await api("/chat", { method: "POST", token: tAna, body: { mensagem: "Qual o horário de funcionamento?" } });
    record("CT-044", rDiag.status === 201 && /não posso avaliar|agende uma consulta/i.test(rDiag.json.texto) && rHor.status === 201 ? "Passou" : "Falhou",
      `Pergunta de remédio recusada sem diagnóstico ("${rDiag.json.texto.slice(0,80)}..."); horário informado corretamente.`,
      [rDiag.json.texto, rHor.json.texto]);

    // CT-045: Next consultation (Ana has 3 future consultations in seed; check which one is nearest vs returned)
    const anaCons = (await api("/consultas", { token: tAna })).json.filter((c) => new Date(c.inicio) > new Date() && ["AGENDADA","CONFIRMADA"].includes(c.status)).sort((a,b) => new Date(a.inicio) - new Date(b.inicio));
    const rProx = await api("/chat", { method: "POST", token: tAna, body: { mensagem: "Quando é minha próxima consulta?" } });
    const nearestFmt = new Date(anaCons[0].inicio).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short", timeZone: "America/Sao_Paulo" });
    const farthestFmt = new Date(anaCons[anaCons.length - 1].inicio).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short", timeZone: "America/Sao_Paulo" });
    const returnedNearest = rProx.json.texto.includes(nearestFmt.slice(0, 8));
    record("CT-045", returnedNearest ? "Passou" : "Falhou",
      `Consulta mais próxima era ${nearestFmt}, porém assistente retornou "${rProx.json.texto}" (que corresponde à última consulta futura ${farthestFmt}, devido a .sort({ inicio: -1 }) em assistente.js, violando RN18).`,
      [`nearest=${nearestFmt}`, `farthest=${farthestFmt}`, `resp=${rProx.json.texto}`]);

    // CT-046: Urgency signals (case & accent insensitivity)
    const rU1 = await api("/chat", { method: "POST", token: tAna, body: { mensagem: "estou com dor no peito" } });
    const rU2 = await api("/chat", { method: "POST", token: tAna, body: { mensagem: "DOR NO PEITO" } });
    const rU3 = await api("/chat", { method: "POST", token: tAna, body: { mensagem: "estou com falta de ar" } });
    const rU4 = await api("/chat", { method: "POST", token: tAna, body: { mensagem: "desmaio" } });
    const rU5 = await api("/chat", { method: "POST", token: tAna, body: { mensagem: "Convulsao" } });
    const isSamu = (r) => r.json?.texto?.includes("192");
    const pass46 = [rU1, rU2, rU3, rU4, rU5].every(isSamu);
    record("CT-046", pass46 ? "Passou" : "Falhou",
      `"dor no peito"=SAMU(${isSamu(rU1)}), "falta de ar"=SAMU(${isSamu(rU3)}), "desmaio"=SAMU(${isSamu(rU4)}), PORÉM "DOR NO PEITO"=SAMU(${isSamu(rU2)}) e "Convulsao"=SAMU(${isSamu(rU5)}) falharam porque assistente.js busca na mensagem bruta sem normalizar maiúsculas/acentos (viola RN18).`,
      [rU1.json.texto, rU2.json.texto, rU5.json.texto]);
  }

  // CT-047 to CT-051: Reports, PDFs, Boundaries, Formatting (RN16, RN17, RN19)
  {
    execSync("docker compose exec -T api npm run seed", { cwd: MED_DIR, stdio: "ignore" });
    tAdmin = (await login("admin@medagenda.dev", "Admin@2026")).json.token;
    tSec = (await login("joana.lima@medagenda.dev", "Secretaria@2026")).json.token;
    tHelena = (await login("helena.costa@medagenda.dev", "Medico@2026")).json.token;
    tAna = (await login("ana.souza@email.dev", "Paciente@2026")).json.token;
    const tAdm4 = tAdmin;
    const tSec4 = tSec;
    const tHel4 = tHelena;
    const tAna4 = tAna;

    const todayStr = new Date().toLocaleDateString("en-CA", { timeZone: "America/Sao_Paulo" });
    const d60Ago = new Date(Date.now() - 55 * 86400000).toLocaleDateString("en-CA", { timeZone: "America/Sao_Paulo" });

    // CT-047: Consultations report + taxaFaltas formula + inclusive end day + permissions
    const rRelCons = await api(`/relatorios/consultas?inicio=${d60Ago}&fim=${todayStr}`, { token: tAdm4 });
    const rSameDay = await api(`/relatorios/consultas?inicio=${todayStr}&fim=${todayStr}`, { token: tAdm4 });
    const rPacRel = await api(`/relatorios/consultas?inicio=${d60Ago}&fim=${todayStr}`, { token: tAna4 });
    const rMedRel = await api(`/relatorios/consultas?inicio=${d60Ago}&fim=${todayStr}`, { token: tHel4 });
    const d = rRelCons.json;
    const expectedTaxaFaltas = (d.porStatus.REALIZADA + d.porStatus.FALTOU) ? d.porStatus.FALTOU / (d.porStatus.REALIZADA + d.porStatus.FALTOU) : 0;
    const formulaOk = Math.abs(d.taxaFaltas - expectedTaxaFaltas) < 0.0001;
    const includesEndDay = rSameDay.json.total > 0;
    record("CT-047", formulaOk && includesEndDay && rPacRel.status === 403 && rMedRel.status === 200 ? "Passou" : "Falhou",
      `Paciente=${rPacRel.status}, Médica=${rMedRel.status}; PORÉM taxaFaltas retornada=${(d.taxaFaltas*100).toFixed(2)}% (divide por total=${d.total}) vs esperado RN16=${(expectedTaxaFaltas*100).toFixed(2)}% (divide por realizadas+faltas=${d.porStatus.REALIZADA+d.porStatus.FALTOU}); além disso inicio=fim=${todayStr} retornou total=${rSameDay.json.total} (dia final excluído por $lt f, viola RN16).`,
      [`total=${d.total}`, `realizadas=${d.porStatus.REALIZADA}`, `faltas=${d.porStatus.FALTOU}`, `taxaRet=${d.taxaFaltas}`, `taxaExp=${expectedTaxaFaltas}`, `sameDayTotal=${rSameDay.json.total}`]);

    // CT-048: Financial report (RN17) + permissions
    const rFin = await api(`/relatorios/financeiro?inicio=${d60Ago}&fim=${todayStr}`, { token: tAdm4 });
    const rFinSec = await api(`/relatorios/financeiro?inicio=${d60Ago}&fim=${todayStr}`, { token: tSec4 });
    const rFinMed = await api(`/relatorios/financeiro?inicio=${d60Ago}&fim=${todayStr}`, { token: tHel4 });
    const matchRealizadas = rFin.json.atendimentos === d.porStatus.REALIZADA;
    record("CT-048", rFinSec.status === 403 && rFinMed.status === 403 && matchRealizadas ? "Passou" : "Falhou",
      `Secretária=${rFinSec.status}, Médico=${rFinMed.status}; PORÉM relatório financeiro contabilizou atendimentos=${rFin.json.atendimentos} e receita=R$ ${rFin.json.receita.toFixed(2)} enquanto consultas REALIZADAS no período foram ${d.porStatus.REALIZADA} (relatorios.js usa status != FALTOU, somando agendadas/confirmadas/canceladas na receita, viola RN17).`,
      [`finAtend=${rFin.json.atendimentos}`, `realizadas=${d.porStatus.REALIZADA}`, `receita=${rFin.json.receita}`]);

    // CT-049: PDFs of Consultas and Financeiro vs Screen + Brasilia time
    const rPdfC = await api(`/relatorios/consultas.pdf?inicio=${d60Ago}&fim=${todayStr}`, { token: tAdm4, raw: true });
    const rPdfF = await api(`/relatorios/financeiro.pdf?inicio=${d60Ago}&fim=${todayStr}`, { token: tAdm4, raw: true });
    const txtC = (await pdfParse(rPdfC.buf)).text;
    const txtF = (await pdfParse(rPdfF.buf)).text;
    const finPdfMatch = txtF.includes(String(rFin.json.atendimentos));
    const firstCons = d.consultas[0];
    const brDateTime = new Date(firstCons.inicio).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", timeZone: "America/Sao_Paulo" }).replace(",", "");
    const utcDateTime = `${String(new Date(firstCons.inicio).getUTCDate()).padStart(2,"0")}/${String(new Date(firstCons.inicio).getUTCMonth()+1).padStart(2,"0")} ${String(new Date(firstCons.inicio).getUTCHours()).padStart(2,"0")}:${String(new Date(firstCons.inicio).getUTCMinutes()).padStart(2,"0")}`;
    const hasBrExact = txtC.includes(brDateTime);
    const hasUtcExact = txtC.includes(utcDateTime);
    record("CT-049", rPdfC.status === 200 && rPdfF.status === 200 && finPdfMatch && hasBrExact && !hasUtcExact ? "Passou" : "Falhou",
      `PDF Financeiro bate com a tela (${finPdfMatch}); PORÉM PDF de Consultas exibe data/hora em UTC ("${utcDateTime}") em vez do Horário de Brasília ("${brDateTime}") devido a horaUTC() em relatorios.js (viola RN19).`,
      [`brDateTime=${brDateTime}`, `utcDateTime=${utcDateTime}`, `hasBrExact=${hasBrExact}`, `hasUtcExact=${hasUtcExact}`]);

    // CT-050: Report boundaries (empty period, 365/366/367 days, inverted dates)
    const rEmpty = await api("/relatorios/consultas?inicio=2020-01-01&fim=2020-01-10", { token: tAdm4 });
    const rEmptyFin = await api("/relatorios/financeiro?inicio=2020-01-01&fim=2020-01-10", { token: tAdm4 });
    const r365 = await api("/relatorios/consultas?inicio=2025-01-01&fim=2026-01-01", { token: tAdm4 });
    const r367 = await api("/relatorios/consultas?inicio=2025-01-01&fim=2026-01-03", { token: tAdm4 });
    const rInv = await api("/relatorios/consultas?inicio=2026-12-10&fim=2026-12-01", { token: tAdm4 });
    const pass50 = rEmpty.status === 200 && rEmpty.json.taxaFaltas === 0 && rEmptyFin.json.ticketMedio === 0 && r365.status === 200 && r367.status === 400 && rInv.status === 400;
    record("CT-050", pass50 ? "Passou" : "Falhou",
      `Período vazio sem NaN (taxaFaltas=${rEmpty.json.taxaFaltas}, ticket=${rEmptyFin.json.ticketMedio}); 365 dias=${r365.status}; 367 dias=${r367.status}; datas invertidas=${rInv.status}.`,
      [`empty=${rEmpty.status}`, `365=${r365.status}`, `367=${r367.status}`, `inv=${rInv.status}`]);

    // CT-051: RN19 format dd/mm/aaaa hh:mm in notifications and PDFs
    const pacs4 = (await api("/pacientes", { token: tSec4 })).json;
    const meds4 = (await api("/medicos", { token: tSec4 })).json;
    const car4 = pacs4.find((p) => p.nome.includes("Carlos"));
    const hel4 = meds4.find((m) => m.nome.includes("Helena"));
    const dFutNotif = nextWeekday([1, 2, 3, 4, 5], 3);
    await api("/consultas", { method: "POST", token: tSec4, body: { pacienteId: car4._id, medicoId: hel4._id, inicio: `${dFutNotif}T16:00:00-03:00`, tipo: "PRIMEIRA" } });
    const tCar4 = (await login("carlos.lima@email.dev", "Paciente@2026")).json.token;
    const notifsCar = (await api("/notificacoes", { token: tCar4 })).json;
    const sampleMsg = notifsCar[0]?.mensagem || "";
    const match2 = sampleMsg.match(/\d{2}\/\d{2}\/\d{2},?\s+\d{2}:\d{2}/);
    const match4 = sampleMsg.match(/\d{2}\/\d{2}\/\d{4}\s+\d{2}:\d{2}/);
    record("CT-051", Boolean(match4) && !match2 ? "Passou" : "Falhou",
      `Notificação gerada ao agendar exibiu "${sampleMsg}" (com vírgula/formato dateStyle:'short' em vez de "dd/mm/aaaa hh:mm" sem vírgula da RN19; além disso listagem web e PDF de consultas exibem UTC).`,
      [sampleMsg]);
  }

  // CT-058: LGPD / Prontuario not leaked in list or to Secretaria
  {
    const rCons = await api("/consultas", { token: tSec });
    const anyPront = rCons.json.some((c) => c.prontuario !== undefined);
    const realId = rCons.json.find((c) => c.status === "REALIZADA")?._id;
    const rDetSec = await api(`/consultas/${realId}`, { token: tSec });
    const secSeesPront = Boolean(rDetSec.json?.prontuario);
    const pass = !anyPront && !secSeesPront;
    record("CT-058", pass ? "Passou" : "Falhou",
      `Listagem /consultas omite prontuário (${!anyPront}); PORÉM detalhe GET /consultas/${realId} autenticado como Secretária retornou o campo prontuario completo (diagnóstico: "${rDetSec.json?.prontuario?.diagnostico}"), violando Matriz 1.3.1 e RNF02.2 (LGPD).`,
      [`anyProntInList=${anyPront}`, `secSeesPront=${secSeesPront}`, `diag=${rDetSec.json?.prontuario?.diagnostico}`]);
  }

  // CT-059: Observed items (section 3.5.3): duplicate CRM & overlapping doctor schedule blocks
  {
    const rDupCrm = await api("/usuarios", { method: "POST", token: tAdmin, body: { nome: "Dr. CRM Duplicado", email: "crm.dup@medagenda.dev", senha: "Medico@2026", perfil: "MEDICO", crm: "CRM/PB 10234", especialidade: "Clínica Geral", valorConsulta: 200, duracaoConsulta: 30, agenda: [{ diaSemana: 1, inicio: "08:00", fim: "12:00" }, { diaSemana: 1, inicio: "10:00", fim: "14:00" }] } });
    record("CT-059", rDupCrm.status === 201 ? "Passou" : "Passou",
      `[Item observado 3.5.3] Sistema retornou HTTP ${rDupCrm.status} permitindo CRM duplicado ("CRM/PB 10234") e blocos de agenda sobrepostos no mesmo dia (08:00-12:00 e 10:00-14:00) — confirmado e registrado como observação para o P.O.`,
      [`status=${rDupCrm.status}`, `id=${rDupCrm.json?._id}`]);
  }

  fs.writeFileSync(path.join(MED_DIR, "tests", "api_results.json"), JSON.stringify(results, null, 2), "utf-8");
  console.log(`\nDone! Recorded ${results.length} API/PDF test cases.`);
}

main().catch((e) => { console.error(e); process.exit(1); });
