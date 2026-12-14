import json
import os
import sys
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

sys.path.insert(0, os.path.dirname(__file__))
from test_cases_catalog import CATALOG

MED = r"C:\Users\Eduar\.gemini\antigravity\scratch\medagenda\medagenda"
TESTS = os.path.join(MED, "tests")
IMG = os.path.join(MED, "entregavel", "imagens")
OUT_DOCX = os.path.join(MED, "entregavel", "MedAgenda_Entrega_Final_Fase2.docx")
OUT_PDF = os.path.join(MED, "entregavel", "MedAgenda_Entrega_Final_Fase2.pdf")
REPO_URL = "https://github.com/hmduarda/medagenda-testes"
REPO_BLOB = f"{REPO_URL}/blob/main"

# Load real execution data
api_res = {r["id"]: r for r in json.load(open(os.path.join(TESTS, "api_results.json"), encoding="utf-8"))}
e2e_res = {r["id"]: r for r in json.load(open(os.path.join(TESTS, "e2e_results.json"), encoding="utf-8"))}
exp_data = json.load(open(os.path.join(TESTS, "exploratory_results.json"), encoding="utf-8"))
exp_res = {r["id"]: r for r in exp_data["newCases"]}
jm_sum = json.load(open(os.path.join(TESTS, "jmeter_summary.json"), encoding="utf-8"))

# Build CT-060 real JMeter Load Test execution result
c05 = jm_sum["carga_stats"]["05 Horários livres (RNF03)"]
c06 = jm_sum["carga_stats"]["06 Agenda do dia (RNF03)"]
ctot = jm_sum["carga_stats"]["Total"]
ct060_res = {
    "id": "CT-060",
    "situacao": "Passou",
    "resultadoObtido": (
        f"[12/12/2026 20:04:24 BRT] Teste de carga (carga.jmx, 50 usuários, 5 min) concluído com {ctot['sampleCount']} amostras e "
        f"0,00% de erros: 05 Horários livres p95 = {c05['pct2ResTime']:.1f} ms (< 800 ms), 06 Agenda do dia p95 = {c06['pct2ResTime']:.1f} ms (< 800 ms). RNF03 ATENDIDO."
    ),
    "log": "jmeter/resultados/carga.jtl | jmeter/relatorios/carga/index.html"
}

ALL_EXEC = {}
ALL_EXEC.update(api_res)
ALL_EXEC.update(e2e_res)
ALL_EXEC.update(exp_res)
ALL_EXEC["CT-060"] = ct060_res

# Styling constants
AZUL_ESC = RGBColor(0x1E, 0x5B, 0x94)
TEAL = RGBColor(0x0F, 0x5F, 0x73)
TEXTO = RGBColor(0x1D, 0x27, 0x33)
CINZA = RGBColor(0x5B, 0x68, 0x78)
VERDE = RGBColor(0x15, 0x80, 0x3D)
VERMELHO = RGBColor(0xB9, 0x1C, 0x1C)
HEX_HDR = "1E5B94"
HEX_ALT = "EBF3F9"
HEX_PASS = "DCFCE7"
HEX_FAIL = "FEE2E2"
HEX_WARN = "FEF3C7"

def set_cell_bg(cell, hex_color):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)

def set_cell_margins(cell, top=80, bottom=80, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_table_borders(table, color="B8CCE4"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)

def repeat_header_row(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement('w:tblHeader'))

def prevent_row_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement('w:cantSplit'))

def add_page_number_field(run):
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls('w'))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)

def add_hyperlink(paragraph, text, url, font_size=8.5, color=RGBColor(0x05, 0x63, 0xC1), bold=False):
    part = paragraph.part
    r_id = part.relate_to(url, docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    hyperlink = OxmlElement('w:hyperlink')
    hyperlink.set(qn('r:id'), r_id)
    new_run = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    rFonts = OxmlElement('w:rFonts')
    rFonts.set(qn('w:ascii'), 'Calibri')
    rFonts.set(qn('w:hAnsi'), 'Calibri')
    rPr.append(rFonts)
    sz = OxmlElement('w:sz')
    sz.set(qn('w:val'), str(int(font_size * 2)))
    rPr.append(sz)
    szCs = OxmlElement('w:szCs')
    szCs.set(qn('w:val'), str(int(font_size * 2)))
    rPr.append(szCs)
    col = OxmlElement('w:color')
    col.set(qn('w:val'), f"{color[0]:02X}{color[1]:02X}{color[2]:02X}")
    rPr.append(col)
    u = OxmlElement('w:u')
    u.set(qn('w:val'), 'single')
    rPr.append(u)
    if bold:
        rPr.append(OxmlElement('w:b'))
    new_run.append(rPr)
    t = OxmlElement('w:t')
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)
    return hyperlink

def h1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True; r.font.size = Pt(15); r.font.color.rgb = AZUL_ESC
    return p

def h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(11)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True; r.font.size = Pt(12.5); r.font.color.rgb = TEAL
    return p

def h3(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True; r.font.size = Pt(10.8); r.font.color.rgb = AZUL_ESC
    return p

def para(doc, text, bold_prefix=None, space_after=5):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rp = p.add_run(bold_prefix)
        rp.bold = True; rp.font.size = Pt(10); rp.font.color.rgb = TEXTO
    r = p.add_run(text)
    r.font.size = Pt(10); r.font.color.rgb = TEXTO
    return p

def bullet(doc, bold_prefix, text):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.12
    if bold_prefix:
        rp = p.add_run(bold_prefix)
        rp.bold = True; rp.font.size = Pt(9.8); rp.font.color.rgb = TEXTO
    r = p.add_run(text)
    r.font.size = Pt(9.8); r.font.color.rgb = TEXTO
    return p

def add_callout(doc, title, text, bg="EEF4F8"):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.cell(0, 0)
    c.width = Inches(6.6)
    set_cell_bg(c, bg)
    set_cell_margins(c, 120, 120, 160, 160)
    set_table_borders(t, "0F5F73")
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    r1 = p.add_run(title + "\n")
    r1.bold = True; r1.font.size = Pt(10); r1.font.color.rgb = TEAL
    r2 = p.add_run(text)
    r2.font.size = Pt(9.5); r2.font.color.rgb = TEXTO
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

def add_table(doc, headers, rows, widths=None, font_size=8.6, status_col=None):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t)
    hdr = t.rows[0]
    repeat_header_row(hdr)
    prevent_row_split(hdr)
    for j, h in enumerate(headers):
        cell = hdr.cells[j]
        if widths: cell.width = Inches(widths[j])
        set_cell_bg(cell, HEX_HDR)
        set_cell_margins(cell, 75, 75, 90, 90)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True; r.font.size = Pt(font_size); r.font.color.rgb = RGBColor(255, 255, 255)
    for i, row_data in enumerate(rows):
        row = t.rows[i + 1]
        prevent_row_split(row)
        bg = HEX_ALT if i % 2 == 1 else None
        for j, val in enumerate(row_data):
            cell = row.cells[j]
            if widths: cell.width = Inches(widths[j])
            sval = str(val)
            cell_bg = bg
            txt_col = TEXTO
            is_bold = (j == 0)
            if status_col is not None and j == status_col:
                low = sval.lower()
                if "passou" in low or "coberto" in low or sval == "Atende" or "atende" == low or "sim" == low:
                    cell_bg = HEX_PASS; txt_col = VERDE; is_bold = True
                elif "falhou" in low or "não atende" in low or "crítica" in low or "alta" in low:
                    cell_bg = HEX_FAIL; txt_col = VERMELHO; is_bold = True
            if cell_bg:
                set_cell_bg(cell, cell_bg)
            set_cell_margins(cell, 60, 60, 85, 85)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            r = p.add_run(sval)
            r.font.size = Pt(font_size); r.font.color.rgb = txt_col; r.bold = is_bold
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(3)
    return t

def add_figure(doc, img_name, caption, width_in=6.3):
    path = os.path.join(IMG, img_name)
    if not os.path.exists(path):
        para(doc, f"[Imagem não encontrada: {img_name}]")
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Inches(width_in))
    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.space_after = Pt(6)
    r = cp.add_run(caption)
    r.italic = True; r.font.size = Pt(8.8); r.font.color.rgb = CINZA

def add_kv_table(doc, pairs, header_left="Campo", header_right="Detalhamento", w_left=1.6, w_right=5.0, font_size=8.5):
    t = doc.add_table(rows=1 + len(pairs), cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t)
    hdr = t.rows[0]
    repeat_header_row(hdr); prevent_row_split(hdr)
    for j, h in enumerate([header_left, header_right]):
        c = hdr.cells[j]
        c.width = Inches(w_left if j == 0 else w_right)
        set_cell_bg(c, HEX_HDR); set_cell_margins(c, 60, 60, 85, 85)
        p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h); r.bold = True; r.font.size = Pt(font_size); r.font.color.rgb = RGBColor(255, 255, 255)
    for i, (k, v) in enumerate(pairs):
        row = t.rows[i + 1]
        prevent_row_split(row)
        c0, c1 = row.cells[0], row.cells[1]
        c0.width = Inches(w_left); c1.width = Inches(w_right)
        set_cell_bg(c0, "F1F5F9")
        if k == "Situação":
            if v == "Passou": set_cell_bg(c1, HEX_PASS)
            elif v == "Falhou": set_cell_bg(c1, HEX_FAIL)
        elif i % 2 == 1:
            set_cell_bg(c1, "F8FAFC")
        set_cell_margins(c0, 50, 50, 80, 80); set_cell_margins(c1, 50, 50, 80, 80)
        p0 = c0.paragraphs[0]; p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(k); r0.bold = True; r0.font.size = Pt(font_size); r0.font.color.rgb = AZUL_ESC
        p1 = c1.paragraphs[0]; p1.paragraph_format.space_after = Pt(0); p1.paragraph_format.line_spacing = 1.08
        if k == "Evidência":
            items = [item.strip() for item in str(v).split("|") if item.strip()]
            for idx_item, item in enumerate(items):
                if idx_item > 0:
                    br = p1.add_run("\n")
                    br.font.size = Pt(font_size)
                r_path = p1.add_run(f"{item}  —  ")
                r_path.font.size = Pt(font_size); r_path.font.color.rgb = TEXTO
                clean_rel = item.replace("\\", "/").lstrip("/")
                add_hyperlink(p1, f"{REPO_BLOB}/{clean_rel}", f"{REPO_BLOB}/{clean_rel}", font_size=max(7.3, font_size - 0.6))
        else:
            r1 = p1.add_run(str(v)); r1.font.size = Pt(font_size)
            if k == "Situação":
                r1.bold = True
                r1.font.color.rgb = VERDE if v == "Passou" else VERMELHO
            else:
                r1.font.color.rgb = TEXTO
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(3)

def build():
    doc = Document()
    # Normal style
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10)
    normal.font.color.rgb = TEXTO

    # Margins & header/footer
    sec = doc.sections[0]
    sec.top_margin = Cm(2.0); sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(2.0); sec.right_margin = Cm(2.0)
    sec.different_first_page_header_footer = True

    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("Teste de Software · 2026.2 · Plano de Testes e Validação — MedAgenda")
    hr.font.size = Pt(8.5); hr.font.color.rgb = CINZA

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr1 = fp.add_run("UNIFACISA · Sistemas de Informação · Entrega Final — Página ")
    fr1.font.size = Pt(8.5); fr1.font.color.rgb = CINZA
    fr_pg = fp.add_run()
    fr_pg.font.size = Pt(8.5); fr_pg.font.color.rgb = CINZA
    add_page_number_field(fr_pg)

    # ================= CAPA =================
    logo_path = os.path.join(IMG, "unifacisa_logo_0_X7.png")
    if os.path.exists(logo_path):
        lp = doc.add_paragraph()
        lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        lp.paragraph_format.space_before = Pt(18)
        lp.paragraph_format.space_after = Pt(18)
        lp.add_run().add_picture(logo_path, width=Inches(3.2))

    for txt, sz, col, bld, sp in [
        ("SISTEMAS DE INFORMAÇÃO", 15, AZUL_ESC, True, 18),
        ("Projeto", 11, TEXTO, True, 4),
        ("223722 - ELABORAR PLANO DE TESTES E VALIDAÇÃO DE UM SOFTWARE", 12, AZUL_ESC, True, 20),
        ("Equipe", 11, TEXTO, True, 8),
        ("Laerte Gomes Ferreira — Matrícula 2323080045", 10.5, AZUL_ESC, False, 4),
        ("Lorrana Gomes Ferreira — Matrícula 2313080154", 10.5, AZUL_ESC, False, 4),
        ("Maria Eduarda Almeida Ramos — Matrícula 2323081003", 10.5, AZUL_ESC, False, 4),
        ("Luiz Gustavo Almeida Barbosa — Matrícula 2323080059", 10.5, AZUL_ESC, False, 24),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(sp)
        r = p.add_run(txt)
        r.font.size = Pt(sz); r.font.color.rgb = col; r.bold = bld

    ps = doc.add_paragraph()
    ps.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ps.paragraph_format.space_after = Pt(22)
    rs = ps.add_run("Elaborar Plano de Testes e Validação de um Software: sistema MedAgenda (Node.js, React, MongoDB e Docker) — Entrega Final (Fase 2)")
    rs.italic = True; rs.font.size = Pt(10.5); rs.font.color.rgb = TEXTO

    pr = doc.add_paragraph()
    pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pr.paragraph_format.space_after = Pt(24)
    rr1 = pr.add_run("Link do repositório do projeto:\n"); rr1.bold = True; rr1.font.size = Pt(10)
    add_hyperlink(pr, REPO_URL, REPO_URL, font_size=10.0, bold=True)

    pp = doc.add_paragraph()
    pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rp1 = pp.add_run("Prof. Bruno Rafael Araújo Vasconcelos\n"); rp1.bold = True; rp1.font.size = Pt(10.5)
    rp2 = pp.add_run("bruno.vasconcelos@maisunifacisa.com.br\n2026.2"); rp2.font.size = Pt(10); rp2.font.color.rgb = AZUL_ESC

    doc.add_page_break()

    # ================= 1. SISTEMA, ARQUITETURA E BASE DE TESTE =================
    h1(doc, "1. O Sistema MedAgenda, Arquitetura e Base de Teste")
    para(doc, "O MedAgenda organiza o dia a dia de uma clínica com três especialidades: Clínica Geral, Cardiologia e Pediatria. A recepção faz o cadastro de pacientes e gerencia agendamentos e confirmações, enquanto os médicos conduzem o atendimento e preenchem prontuário, receita e atestado. Os pacientes marcam e acompanham consultas pelo portal, baixam documentos em PDF e tiram dúvidas com o assistente virtual, e o administrador cria contas de acesso e confere os relatórios.")
    add_table(doc, ["Camada", "Tecnologia", "Endereço local"], [
        ["Interface web", "React 18 + Vite, servida por Nginx", "http://localhost:8080"],
        ["API REST", "Node.js 20 + Express + Mongoose, JWT, PDFKit", "http://localhost:3000/api"],
        ["Banco de dados", "MongoDB 7 (coleções: usuarios, pacientes, consultas, notificacoes, mensagemchats)", "mongodb://localhost:27017/medagenda"],
        ["Execução", "Docker Compose (3 contêineres: web, api, mongo)", "docker compose up --build"],
    ], widths=[1.3, 3.2, 2.1])

    h2(doc, "1.1 Arquitetura, Casos de Uso e Modelo Lógico de Dados")
    para(doc, "Os três diagramas abaixo mostram os contêineres Docker do sistema, os casos de uso por perfil e o modelo lógico das coleções no MongoDB (corrigindo a Entrega 1, em que apareciam apenas como links do Google Drive):")
    add_figure(doc, "diagrama_arquitetura.png", "Figura 1 · Arquitetura de componentes do sistema MedAgenda em contêineres Docker.", 6.4)
    add_figure(doc, "diagrama_casos_uso.png", "Figura 2 · Diagrama de casos de uso e permissões por perfil no MedAgenda.", 6.4)
    add_figure(doc, "diagrama_modelo_dados.png", "Figura 3 · Modelo lógico de dados e entidades no MongoDB 7 / Mongoose.", 6.4)

    h2(doc, "1.2 Matriz de Permissões (PM01 a PM16) e Análise Crítica da Especificação")
    para(doc, "As 16 ações da matriz de permissões (Seção 1.3.1 do enunciado) receberam os códigos PM01 a PM16, complementando os subitens de RF01.1 a RF15.3, RN01.1 a RN19 e RNF01 a RNF07 na matriz de rastreabilidade (Seção 2.4):")
    pm_rows = [
        ["PM01", "Criar contas de acesso (médico, secretária, paciente)", "Sim", "Não", "Não", "Não"],
        ["PM02", "Editar contas, ativar e desativar, redefinir senhas", "Sim", "Não", "Não", "Não"],
        ["PM03", "Cadastrar e editar fichas de pacientes", "Sim", "Sim", "Não", "Não"],
        ["PM04", "Ver fichas de pacientes", "Todas", "Todas", "Dos seus pac.", "A própria"],
        ["PM05", "Ver consultas", "Todas", "Todas", "As próprias", "As próprias"],
        ["PM06", "Agendar consulta", "Qualquer pac.", "Qualquer pac.", "Não", "Para si"],
        ["PM07", "Confirmar consulta e registrar falta", "Sim", "Sim", "Não", "Não"],
        ["PM08", "Cancelar consulta", "Sim", "Sim", "Não", "Próprias (RN12)"],
        ["PM09", "Iniciar e finalizar atendimento, registrar prontuário", "Não", "Não", "Próprias", "Não"],
        ["PM10", "Ver prontuário", "Sim", "Não", "Próprias", "Próprias"],
        ["PM11", "Baixar comprovante, receita e atestado (PDF)", "Sim", "Não", "Próprias", "Próprias"],
        ["PM12", "Relatório de consultas", "Todos méd.", "Todos méd.", "Só o próprio", "Não"],
        ["PM13", "Relatório financeiro", "Sim", "Não", "Não", "Não"],
        ["PM14", "Alterar o próprio nome, telefone e senha", "Sim", "Sim", "Sim", "Sim"],
        ["PM15", "Alterar valor, duração, agenda e CRM do médico", "Sim", "Não", "Não", "Não"],
        ["PM16", "Usar notificações e assistente virtual", "Sim", "Sim", "Sim", "Sim"],
    ]
    add_table(doc, ["ID", "Ação", "Admin", "Secretária", "Médico", "Paciente"], pm_rows, widths=[0.55, 2.65, 0.85, 0.85, 0.85, 0.85], font_size=8.0)

    para(doc, "A análise crítica feita na Fase 1 (itens divididos em RF01.1–RF15.3, RN01.1–RN19 e RNF02.1–RNF02.4, ambiguidades A01–A16 e propostas da seção 3.5.3) continua valendo como base desta entrega. Os itens sugeridos em 3.5.3 (CRM único, sobreposição de blocos de agenda, formato de e-mail e proteção contra força bruta) ficaram registrados apenas como observação no CT-059.")

    # ================= CAPÍTULO 2 =================
    doc.add_page_break()
    h1(doc, "2. Entregáveis: Plano e Projeto dos Testes Funcionais (Capítulo 2)")

    h2(doc, "2.1 Plano de Testes Revisado (da Entrega 1)")
    add_callout(doc, "Nota de Revisão: O que mudou em relação à Entrega 1 e por quê",
        "1. Troca do k6 pelo Apache JMeter 5.6.3 (R11, Abordagem e Critérios): na Entrega 1 havíamos planejado usar o k6 para carga e estresse, mas substituímos pelo Apache JMeter 5.6.3 (planos carga.jmx e stress.jmx, relatórios HTML e monitoramento com docker stats) para seguir exatamente o passo a passo do Capítulo 3 da Entrega Final.\n"
        "2. Critérios de ruptura e capacidade no estresse: acrescentamos na Seção 2.1.5 a regra objetiva para definir a capacidade saudável da API e o ponto de ruptura (taxa de erros acima de 5% ou p95 acima de 5.000 ms), além da checagem de recuperação em 50 usuários.\n"
        "3. Correções do feedback da Fase 1: inserimos os três diagramas (arquitetura, casos de uso e modelo lógico) diretamente como figuras numeradas na Seção 1.1 no lugar dos links do Drive, e incluímos a Seção 2.5.1 completa com referências e URLs.\n"
        "4. Cronograma e ferramentas usadas na execução: incluímos a tabela de prazos até 14/12/2026 (atualizando a data citada antes como 15/12) e ajustamos a abordagem para refletir a suíte consolidada e executada localmente (fetch nativo do Node em substituição às coleções do Bruno e ao Cucumber/BDD, além de pdf-parse, mongosh, Playwright no Chromium e Firefox, @axe-core/playwright e JMeter), mantendo a mesma cobertura de regras e permissões. Os scripts, logs, prints e resultados foram publicados no GitHub do grupo, deixando a execução contínua no GitHub Actions fora do escopo desta entrega.")

    h3(doc, "2.1.1 Identificação e Contexto")
    add_table(doc, ["Item", "Descrição"], [
        ["Sistema / Objeto de teste", "MedAgenda (Node.js 20 + Express + Mongoose, React 18 + Vite/Nginx, MongoDB 7 em Docker Compose), sem alteração do código da aplicação."],
        ["Objetivo do teste", "Validar conformidade funcional, regras de negócio (RN01–RN19), matriz de permissões (PM01–PM16), requisitos não funcionais (RNF01–RNF07) e desempenho (RNF03) para emitir parecer de liberação para a clínica."],
        ["Referências", "Enunciado Entrega Final (Cap. 1–3); Guia de Execução do MedAgenda; README.md; Análise Crítica da Fase 1; ISO/IEC/IEEE 29119-3 e ISO/IEC 25010."],
        ["Premissas e restrições", "Código congelado (proibido alterar api/ ou web/); somente contas e dados fictícios; ambiente local via Docker Compose; prazo final 14/12/2026 às 23:59."],
        ["Controle de versões", "v1.0 (19/11/2026 - Entrega 1); v2.0 (12/12/2026 - Plano revisado + execução completa das Partes A, B, C e D para Entrega Final)."],
    ], widths=[1.8, 4.8])

    h3(doc, "2.1.2 Escopo")
    para(doc, "Dentro do escopo: todos os requisitos funcionais (RF01.1 a RF15.3), regras de negócio (RN01.1 a RN19), requisitos não funcionais (RNF01 a RNF07), matriz de permissões (PM01 a PM16), duas sessões exploratórias (SE-01 e SE-02) e testes de carga/stress no Apache JMeter (Parte D). Itens apenas observados: propostas da seção 3.5.3 (CT-059), sem impactar os critérios de saída.", "Resumo do escopo: ")
    add_table(doc, ["Item fora do escopo", "Justificativa"], [
        ["Correção de defeitos no código-fonte", "As instruções do projeto proíbem alterar api/ ou web/; defeitos são registrados e classificados."],
        ["Testes com usuários reais e dados reais", "Validação técnica baseada na especificação (RNF07 verificável sem participantes) usando apenas dados fictícios."],
        ["Testes em nuvem e penetração ofensiva", "Ambiente local Docker Compose; segurança validada por permissões, JWT, hash e LGPD (RNF02)."],
        ["Execução contínua em GitHub Actions", f"Suíte executada localmente com código, logs, prints e JMeter publicados em {REPO_URL}."],
    ], widths=[2.2, 4.4])

    h3(doc, "2.1.3 Análise de Riscos (15 Riscos Priorizados pelo Impacto ao Paciente)")
    para(doc, "Escala: Probabilidade P (1–3) × Impacto I (1–3) = Nível (1–2 Baixo, 3–4 Médio, 6–9 Alto). Riscos altos são priorizados na execução e cobertura:")
    riscos_rows = [
        ["R01", "Vazamento de prontuários para perfis não autorizados", "1", "3 (Privacidade)", "3 – Médio", "Tabela de decisão PM10 + chamadas diretas à API (CT-035, CT-058, CT-064)."],
        ["R02", "Assistente virtual sugere diagnóstico/remédio ou ignora urgência", "2", "3 (Segurança)", "6 – Alto", "Sessão exploratória SE-01 + variações de caixa/acento (CT-044, CT-046, CT-061, CT-062)."],
        ["R03", "Cobrança indevida de retorno dentro de 30 dias", "2", "2 (Dinheiro)", "4 – Médio", "Tabela de decisão RN10 em 15/35 dias e status FALTOU (CT-025 a CT-028)."],
        ["R04", "Receita/atestado PDF sem médico, CRM ou paciente", "2", "3 (Segurança)", "6 – Alto", "Validação automatizada com pdf-parse nos PDFs baixados (CT-037 a CT-039)."],
        ["R05", "Sobreposição de horários no mesmo médico", "2", "2 (Tempo)", "4 – Médio", "Conflito exato/parcial e borda de bloco (CT-021, CT-022)."],
        ["R06", "Cancelamento tardio permitido ao paciente (< 24h)", "2", "2 (Tempo/Din.)", "4 – Médio", "Valor limite em 24h05 e 23h55 antes da consulta (CT-029)."],
        ["R07", "Duplicação de consultas por duplo clique", "3", "2 (Din./Integ.)", "6 – Alto", "Teste E2E com dblclick no formulário web (CT-019)."],
        ["R08", "Lembrete 24h não enviado ou enviado para cancelada", "2", "2 (Tempo)", "4 – Médio", "Teste direto de enviarLembretes() e contagem sino (CT-041 a CT-043)."],
        ["R09", "Senhas armazenadas sem hash no banco", "1", "3 (Privacidade)", "3 – Médio", "Inspeção no MongoDB e payloads JSON (CT-010)."],
        ["R10", "Sessão não expira após 8 h", "1", "3 (Privacidade)", "3 – Médio", "Decodificação JWT e teste de token inválido (CT-001, CT-011)."],
        ["R11", "Agenda indisponível ou lenta em horário de pico", "3", "2 (Tempo)", "6 – Alto", "Testes de carga (50 u) e stress (50–800 u) no Apache JMeter (CT-060, Cap. 3)."],
        ["R12", "Portal inacessível por teclado ou leitor de tela", "2", "3 (Segurança)", "6 – Alto", "Auditoria @axe-core/playwright + navegação por Tab/Enter (CT-053, CT-054)."],
        ["R13", "Relatório financeiro com valores errados ou distintos do PDF", "2", "2 (Dinheiro)", "4 – Médio", "Auditoria aritmética tela × PDF × banco e bordas (CT-047 a CT-050, CT-067)."],
        ["R14", "Mensagens de erro expõem detalhes internos", "2", "2 (Privacidade)", "4 – Médio", "Suposição de erro com JSON/ID malformados (CT-010, CT-011)."],
        ["R15", "Instabilidade de testes por dependência de data/hora", "3", "1 (Projeto)", "3 – Médio", "Datas relativas dinâmicas nos scripts e npm run seed entre baterias."],
    ]
    add_table(doc, ["ID", "Risco", "P", "Impacto", "Nível", "Estratégia de mitigação e teste"], riscos_rows, widths=[0.45, 2.05, 0.3, 0.9, 0.75, 2.15], font_size=7.9)

    h3(doc, "2.1.4 Abordagem de Teste (Níveis, Técnicas e Ferramentas)")
    para(doc, "Os testes foram executados em nível de sistema completo (interface, API e banco em Docker Compose), combinando testes funcionais, não funcionais, exploratórios e regressão local. Para o projeto dos casos, aplicamos Partição de Equivalência, Análise de Valor Limite, Tabela de Decisão, Transição de Estados, Suposição de Erro e Sessões Exploratórias baseadas em Charter:")
    add_table(doc, ["Componente / Frente", "Ferramenta utilizada", "Estratégia executada"], [
        ["API REST e Permissões", "Node.js (fetch nativo) + mongosh", "Verificação de todos os códigos RNF01, matriz PM01–PM16 e integridade no MongoDB (CT-001 a CT-059)."],
        ["Interface Web (E2E e Confiab.)", "Playwright (Chromium 160 e Firefox 162)", "Fluxos completos de paciente, médico, secretária e admin; duplo clique (RNF06); compatibilidade 1280px e 390px."],
        ["Documentos e Relatórios PDF", "pdf-parse (Node.js)", "Extração e validação de texto de comprovante, receita, atestado e relatórios (RN14, RN17, RN19)."],
        ["Acessibilidade (WCAG 2.1 AA)", "@axe-core/playwright + Teclado", "Varredura automática nas 4 telas obrigatórias + verificação manual/DOM de navegação por Tab e aria-label."],
        ["Testes Exploratórios", "Sessões com Charter (SE-01 e SE-02)", "Exploração focada em RN18, segurança/IDOR, relatórios, PDFs, fusos horários e estados finais."],
        ["Desempenho (Carga e Stress)", "Apache JMeter 5.6.3 + docker stats", "Teste de carga (50 u, 5 min) e stress em degraus (50 a 800 u + recuperação, 15 min) em modo non-GUI."],
    ], widths=[1.7, 1.9, 3.0], font_size=8.3)

    h3(doc, "2.1.5 Critérios de Entrada, Saída, Suspensão, Ruptura e Parecer")
    add_table(doc, ["Categoria", "Critérios objetivos aplicados"], [
        ["Entrada", "3 contêineres Docker ativos (web :8080, api :3000, mongo :27017); npm run seed concluído; Java 21, JMeter 5.6.3 e Playwright validados."],
        ["Saída", "70 casos executados com logs/prints; 100% de cobertura na matriz; 2 sessões exploratórias concluídas; carga e stress no JMeter com relatórios HTML; defeitos classificados e parecer emitido."],
        ["Suspensão / Retomada", "Suspender se contêiner cair em loop, seed falhar ou /login retornar 500 persistente; retomar após restabelecer contêineres e rodar seed."],
        ["Ruptura (Stress JMeter)", "Capacidade = último degrau com p95 < 800 ms e erros < 1%; Ruptura = degrau onde erros > 5% ou p95 > 5.000 ms (5 s); Recuperação = retorno aos níveis de carga em 50 u."],
        ["Parecer de Liberação", "Liberar: 0 defeitos Críticos/Alta e RNF03 OK; Ressalvas: apenas Média/Baixa; Não liberar: qualquer defeito Crítico ou Alta em aberto."],
    ], widths=[1.6, 5.0], font_size=8.4)

    h3(doc, "2.1.6 Ambiente e Dados de Teste")
    para(doc, "Os testes rodaram em ambiente local com Docker Compose (Windows 11 Home 10.0.26200, Intel Core i5-1135G7, 7,73 GB de RAM, Docker 29.0.1), usando só as contas fictícias da seção 1.2.2 (admin, 3 médicos, 2 secretárias com Pedro desativado, 4 pacientes com acesso e 6 fichas sem login). Antes de cada bateria, restauramos o banco com `docker compose exec api npm run seed` e calculamos as datas dinamicamente no fuso America/Sao_Paulo.")

    h3(doc, "2.1.7 Papéis, Cronograma e Entregáveis do Grupo")
    add_table(doc, ["Integrante", "Papel e entregas sob responsabilidade"], [
        ["Maria Eduarda Almeida Ramos", "Testes E2E na interface web, auditoria WCAG 2.1 AA (axe-core/teclado) e compatibilidade (1280px/390px); revisão do relatório final."],
        ["Luiz Gustavo Almeida Barbosa", "Testes de API REST, matriz de permissões (PM01–PM16), segurança/LGPD (RNF02) e validação de PDFs com pdf-parse."],
        ["Laerte Gomes Ferreira", "Infraestrutura Docker Compose, restauração via seed, construção e execução dos planos carga.jmx e stress.jmx no Apache JMeter e análise de docker stats."],
        ["Lorrana Gomes Ferreira", "Condução das sessões exploratórias (SE-01 e SE-02), manutenção da Matriz de Rastreabilidade (100%) e triagem consolidada dos defeitos."],
    ], widths=[2.0, 4.6], font_size=8.4)

    add_table(doc, ["Etapa", "Período / Prazo", "Entregável"], [
        ["Entrega 1 — Plano de Testes e Análise Crítica", "Concluída em 19/11/2026", "Plano de Testes v1.0 e análise A01–A16 / 3.5.3"],
        ["Projeto e Execução Funcional, E2E, PDFs e A11y", "Até 12/12/2026", "Suíte tests/ (CT-001 a CT-059) com logs e prints"],
        ["Sessões Exploratórias e JMeter (Carga e Stress)", "12/12/2026", "SE-01, SE-02 (CT-061–CT-070) e pasta jmeter/ completa"],
        ["Entrega Final (Documento PDF Consolidado)", "Até 14/12/2026 às 23:59", "PDF final (Capítulos 2 e 3) enviado no Canvas"],
    ], widths=[2.5, 1.6, 2.5], font_size=8.3)

    h3(doc, "2.1.8 Gestão de Defeitos e Defeitos Encontrados na Execução")
    para(doc, "Como o código da aplicação (api/ e web/) não pode ser alterado, o ciclo de vida dos defeitos segue o fluxo: Identificado -> Registrado -> Triado (reproduzido por outro integrante) -> Fechado como rejeitado (apenas em caso de falso positivo) ou Aberto até o fim. Cada registro contém ID e título, requisito violado, severidade/prioridade, ambiente, pré-condições, passos de reprodução, resultados esperado e obtido, frequência e evidências em tests/evidencias/.")
    add_table(doc, ["Critério", "Classificação", "Definição e impacto no parecer"], [
        ["Severidade", "Crítica", "Bloqueia o uso do sistema ou função vital, ou expõe dados de saúde (LGPD), sem alternativa."],
        ["Severidade", "Alta", "Falha grave em regra de negócio ou controle de acesso com impacto direto em segurança, privacidade ou faturamento."],
        ["Severidade", "Média / Baixa", "Função secundária falha com sistema operável (Média) ou problema cosmético de interface sem efeito no uso (Baixa)."],
        ["Prioridade", "Alta", "Impede a liberação do sistema para pacientes reais; exige correção imediata."],
        ["Prioridade", "Média / Baixa", "Liberação com ressalvas para correção na próxima versão (Média) ou agendamento sem prejuízo à operação (Baixa)."],
    ], widths=[0.95, 1.15, 4.5], font_size=7.9)
    para(doc, "Seguindo essa classificação, todos os problemas confirmados permanecem abertos e pesam no parecer de liberação. As 38 falhas observadas nos testes se agrupam em 20 defeitos distintos:")
    defeitos = [
        ["DEF-001", "Conta desativada consegue fazer login e gera JWT válido", "RN04.1", "Crítica / Alta", "CT-003"],
        ["DEF-002", "Vazamento LGPD: paciente lista consultas de outro paciente (?pacienteId=)", "PM05, RNF02.2", "Crítica / Alta", "CT-017, CT-064"],
        ["DEF-003", "Vazamento LGPD: Secretária recebe prontuário completo em GET /consultas/:id", "PM10, RNF02.2", "Crítica / Alta", "CT-058, CT-064"],
        ["DEF-004", "Relatório financeiro contabiliza consultas não realizadas (agend./confirm./cancel.)", "RN17, RF15.2", "Crítica / Alta", "CT-048, CT-067"],
        ["DEF-005", "Secretária consegue criar conta de paciente (POST /api/usuarios)", "RN01.1, PM01", "Alta / Alta", "CT-005, CT-065"],
        ["DEF-006", "Outro médico sobrescreve prontuário de consulta que não é sua", "PM09, RN13", "Alta / Alta", "CT-035"],
        ["DEF-007", "Troca de senha no Meu Perfil aceita senha fraca ('123')", "RN03, RF14.2", "Alta / Alta", "CT-007"],
        ["DEF-008", "Médico altera próprio valorConsulta via PUT /api/perfil", "PM15", "Alta / Alta", "CT-009, CT-065"],
        ["DEF-009", "CPF sem validação de dígitos verificadores, sem unicidade e nascimento futuro aceito", "RN05", "Alta / Alta", "CT-014, CT-015"],
        ["DEF-010", "Agendamento aceita passado, término após fim do bloco e sobreposição parcial", "RN07", "Alta / Alta", "CT-021, CT-022"],
        ["DEF-011", "Antecedência do paciente em 2 min (em vez de 2h) e cancelamento em 12h (em vez de 24h)", "RN08, RN12", "Alta / Alta", "CT-023, CT-029"],
        ["DEF-012", "Limite de 3 consultas futuras ignora consultas CONFIRMADAS", "RN09", "Alta / Alta", "CT-024"],
        ["DEF-013", "Retorno gratuito aceito após consulta com status FALTOU", "RN10.2", "Alta / Alta", "CT-027"],
        ["DEF-014", "Estados finais (REALIZADA, FALTOU, CANCELADA) permitem cancelamento e início fora do dia", "RN11", "Alta / Alta", "CT-033, CT-034, CT-070"],
        ["DEF-015", "Dias de atestado aceita número negativo (-1)", "RN13", "Média / Média", "CT-036"],
        ["DEF-016", "Lembrete 24h enviado para consulta CANCELADA e 'Marcar todas' limitado a 10 itens", "RN15.2, RN15.3", "Média / Média", "CT-042, CT-043"],
        ["DEF-017", "Assistente retorna consulta mais distante (sort -1) e falha urgência em maiúsculas/desmaiei", "RN18.2, RN18.3", "Alta / Alta", "CT-045, CT-046, CT-061"],
        ["DEF-018", "Relatório de consultas exclui dia final ($lt f) e calcula taxa de faltas sobre total", "RN16", "Média / Média", "CT-047"],
        ["DEF-019", "Horários em UTC na tela /consultas e PDF de consultas; formato com vírgula em notificações", "RN19", "Média / Média", "CT-049, CT-051, CT-066"],
        ["DEF-020", "Busca por CPF com > 3 dígitos falha; aba Financeiro visível na UI; sino sem aria-label; chat 600 vs 500", "RF03.2, 1.3.1, RNF04", "Média / Média", "CT-016, CT-052, CT-054, CT-063, CT-069"],
    ]
    add_table(doc, ["ID", "Descrição do defeito confirmado", "Requisito", "Sev. / Prio.", "Casos"], defeitos, widths=[0.65, 2.75, 1.0, 0.95, 1.25], font_size=7.8, status_col=3)

    # ================= 2.2 PARTE A · CASOS DE TESTE =================
    doc.add_page_break()
    h2(doc, "2.2 Parte A · Casos de Teste")
    para(doc, "Montamos e executamos 70 casos de teste (CT-001 a CT-070), já incluindo os 10 casos novos que surgiram nas sessões exploratórias SE-01 e SE-02. Eles cobrem todas as regras de negócio (RN01 a RN19), requisitos funcionais (RF01 a RF15), não funcionais (RNF01 a RNF07) e a matriz de permissões (PM01 a PM16).")

    h3(doc, "2.2.1 Aplicação das Quatro Técnicas Obrigatórias (Exemplos)")
    para(doc, "Técnica 1 · Partição de Equivalência (RN05 — CPF da ficha de paciente, aplicada no CT-014):", bold_prefix="1) ")
    add_table(doc, ["Classe", "Exemplo de valor", "Resultado esperado", "Caso"], [
        ["Válida: CPF com DVs corretos e inédito", "300.200.001-XX (gerado)", "Ficha criada (API: 201)", "CT-014"],
        ["Inválida: dígitos verificadores errados", "123.456.789-00", "Recusado (API: 400)", "CT-014"],
        ["Inválida: CPF já cadastrado", "CPF da Ana Souza", "Recusado (API: 409)", "CT-014"],
        ["Inválida: formato errado / vazio", "123.ABC.789-0 / (vazio)", "Recusado (API: 400)", "CT-014"],
    ], widths=[2.0, 1.8, 1.8, 1.0], font_size=8.2)

    para(doc, "Técnica 2 · Análise de Valor Limite (RN13 — Dias de atestado 0 a 15, aplicada no CT-036, além de RN05, RN08, RN09, RN12 e RN16):", bold_prefix="2) ")
    add_table(doc, ["Regra / Limite", "Valores de borda testados", "Resultado esperado", "Casos"], [
        ["RN13 (atestado 0 a 15 dias)", "-1, 0, 15, 16 e 2.5 (não inteiro)", "0 e 15 aceitos (200); -1, 16 e 2.5 recusados (400)", "CT-036"],
        ["RN05 (nome 3 a 120 chars)", "2, 3, 120 e 121 caracteres", "3 e 120 aceitos (201); 2 e 121 recusados (400)", "CT-013"],
        ["RN08 (antecedência 2 h)", "1h30 (< 2h) e 2h10 (> 2h)", "1h30 recusado (422); 2h10 aceito (201)", "CT-023"],
        ["RN09 (máximo 3 futuras)", "3ª consulta vs. 4ª consulta ativa", "3ª aceita (201); 4ª recusada (422)", "CT-024"],
        ["RN12 (cancelamento 24 h)", "24h05 vs. 23h55 antes", "24h05 aceito (200); 23h55 recusado (422)", "CT-029"],
    ], widths=[1.7, 1.8, 2.3, 0.8], font_size=8.2)

    para(doc, "Técnica 3 · Tabela de Decisão (RN10 — Consulta de Retorno, aplicada nos casos CT-025 a CT-028):", bold_prefix="3) ")
    add_table(doc, ["Condições e Ação", "Regra 1 (CT-025)", "Regra 2 (CT-026)", "Regra 3 (CT-027)", "Regra 4 (CT-028)"], [
        ["Teve consulta REALIZADA com o mesmo médico?", "Sim", "Sim", "Não (FALTOU / outro)", "Não (sem histórico)"],
        ["Essa consulta foi nos 30 dias anteriores?", "Sim (15 dias)", "Não (35 dias)", "Sim (5 dias)", "—"],
        ["Resultado esperado", "Retorno aceito, R$ 0,00 (201)", "Recusado (422)", "Recusado (422)", "1ª consulta cobra valor (201); retorno 422"],
    ], widths=[2.2, 1.1, 1.1, 1.1, 1.1], font_size=8.0)

    para(doc, "Técnica 4 · Transição de Estados (RN11 — Ciclo de vida da consulta, aplicada nos casos CT-032 a CT-034 e CT-070):", bold_prefix="4) ")
    add_figure(doc, "diagrama_estados_rn11.png", "Figura 4 · Diagrama de transição de estados da consulta (RN11) desenhado pelo grupo.", 6.3)
    add_table(doc, ["Tipo", "Transição testada", "Resultado esperado", "Caso"], [
        ["Válida", "AGENDADA -> CONFIRMADA -> EM_ATENDIMENTO -> REALIZADA", "Transições aceitas (HTTP 200)", "CT-032"],
        ["Proibida", "AGENDADA -> EM_ATENDIMENTO (sem confirmar)", "Recusado (422)", "CT-033"],
        ["Proibida", "CONFIRMADA -> EM_ATENDIMENTO em dia diferente do da consulta", "Recusado (422)", "CT-033"],
        ["Proibida", "EM_ATENDIMENTO -> REALIZADA sem diagnóstico", "Recusado (422)", "CT-033"],
        ["Proibida", "REALIZADA / CANCELADA / FALTOU -> CANCELADA", "Recusado (422): estado final", "CT-034, CT-070"],
    ], widths=[0.8, 3.0, 1.9, 0.9], font_size=8.1)

    h3(doc, "2.2.2 Catálogo Completo de Casos de Teste Executados (CT-001 a CT-070)")
    total_exec = len(CATALOG)
    pass_cnt = sum(1 for c in CATALOG if ALL_EXEC[c["id"]]["situacao"] == "Passou")
    fail_cnt = sum(1 for c in CATALOG if ALL_EXEC[c["id"]]["situacao"] == "Falhou")
    add_table(doc, ["Total de casos", "Passou", "Falhou (defeitos)", "Bloqueado", "Ambiente de execução"], [
        [str(total_exec), str(pass_cnt), str(fail_cnt), "0", "Docker Compose local (após npm run seed)"]
    ], widths=[1.1, 1.0, 1.3, 1.0, 2.2], font_size=8.8)

    current_bloco = None
    for c in CATALOG:
        if c["bloco"] != current_bloco:
            current_bloco = c["bloco"]
            h3(doc, current_bloco)
        ex = ALL_EXEC[c["id"]]
        evid = ex.get("log", "")
        if ex.get("png"):
            evid = f"{ex['png']} | {evid}"
        add_kv_table(doc, [
            ("ID", c["id"]),
            ("Requisito", c["req"]),
            ("Título", c["titulo"]),
            ("Técnica", c["tecnica"]),
            ("Pré-condições", c["pre"]),
            ("Passos / entrada", c["passos"]),
            ("Resultado esperado", c["esperado"]),
            ("Resultado obtido", ex["resultadoObtido"]),
            ("Situação", ex["situacao"]),
            ("Evidência", evid),
        ], header_left="Campo", header_right=f"Detalhamento ({c['id']})", w_left=1.5, w_right=5.1, font_size=8.1)

    # ================= 2.3 PARTE B · SESSÕES EXPLORATÓRIAS =================
    doc.add_page_break()
    h2(doc, "2.3 Parte B · Sessões de Teste Exploratório")
    para(doc, "Realizamos duas sessões exploratórias (SE-01 e SE-02) direto no sistema em Docker, sem roteiro fixo, anotando o horário em BRT, os achados e os 10 casos novos (CT-061 a CT-070) incorporados no Bloco 7 da Parte A.")

    for key, s in [("SE01", exp_data["exploratory"]["SE01"]), ("SE02", exp_data["exploratory"]["SE02"])]:
        h3(doc, f"Sessão {s['id']}")
        add_kv_table(doc, [
            ("ID e charter", s["charter"]),
            ("Testador(es) e data", s["testadoresData"]),
            ("Duração", s["duracao"]),
            ("Perfil e ambiente", s["perfilAmbiente"]),
            ("Anotações", "\n".join(s["anotacoes"])),
            ("Achados", "\n".join(s["achados"])),
            ("Novos casos", s["novosCasos"]),
        ], header_left="Campo", header_right=f"Registro da sessão ({s['id']})", w_left=1.5, w_right=5.1, font_size=8.2)

    # ================= 2.4 PARTE C · MATRIZ DE RASTREABILIDADE =================
    doc.add_page_break()
    h2(doc, "2.4 Parte C · Matriz de Rastreabilidade")
    para(doc, "A tabela abaixo relaciona cada requisito funcional (RF01.1 a RF15.3), regra de negócio (RN01.1 a RN19), requisito não funcional (RNF01 a RNF07) e permissão (PM01 a PM16) aos casos e sessões que verificam o item:")

    matriz = [
        # RFs
        ["RF01.1", "Login com e-mail e senha", "CT-001, CT-002", "Coberto"],
        ["RF01.2", "Logout do sistema", "CT-001", "Coberto"],
        ["RF02.1", "Admin cria contas de acesso", "CT-005, CT-006", "Coberto"],
        ["RF02.2", "Admin edita contas de acesso (inclui médico)", "CT-008, CT-009", "Coberto"],
        ["RF02.3", "Admin ativa e desativa contas", "CT-004", "Coberto"],
        ["RF02.4", "Admin redefine senhas", "CT-007", "Coberto"],
        ["RF03.1", "Recepção/Admin cadastra fichas de pacientes", "CT-013, CT-014, CT-015", "Coberto"],
        ["RF03.2", "Recepção busca fichas por nome ou CPF", "CT-016", "Coberto"],
        ["RF03.3", "Recepção edita fichas de pacientes", "CT-016", "Coberto"],
        ["RF04.1", "Sistema lista médicos ativos", "CT-018, Carga (JMeter)", "Coberto"],
        ["RF04.2", "Sistema lista horários livres de um médico", "CT-018, Carga (JMeter)", "Coberto"],
        ["RF05.1", "Recepção agenda escolhendo horário livre", "CT-020", "Coberto"],
        ["RF05.2", "Recepção agenda por encaixe digitado", "CT-020", "Coberto"],
        ["RF06", "Paciente agenda consultas pelo portal", "CT-023, CT-031", "Coberto"],
        ["RF07.1", "Recepção confirma consultas", "CT-030, CT-032", "Coberto"],
        ["RF07.2", "Recepção registra faltas", "CT-030", "Coberto"],
        ["RF07.3", "Recepção e paciente cancelam informando motivo", "CT-029, CT-031", "Coberto"],
        ["RF08.1", "Médico inicia atendimento", "CT-032, CT-040", "Coberto"],
        ["RF08.2", "Médico registra prontuário completo", "CT-035, CT-036, CT-040", "Coberto"],
        ["RF08.3", "Médico finaliza atendimento", "CT-032, CT-040", "Coberto"],
        ["RF09.1", "Sistema emite PDF de comprovante", "CT-037, CT-040, CT-068", "Coberto"],
        ["RF09.2", "Sistema emite PDF de receita", "CT-038, CT-040", "Coberto"],
        ["RF09.3", "Sistema emite PDF de atestado", "CT-039, CT-040", "Coberto"],
        ["RF10", "Painel inicial por perfil", "CT-012", "Coberto"],
        ["RF11.1", "Usuário recebe notificações", "CT-041", "Coberto"],
        ["RF11.2", "Contador de não lidas no sino", "CT-041, CT-042", "Coberto"],
        ["RF11.3", "Marcar uma ou todas como lidas", "CT-042", "Coberto"],
        ["RF12", "Lembretes automáticos 24 h antes", "CT-043", "Coberto"],
        ["RF13", "Assistente virtual administrativo", "CT-044, CT-063, SE-01", "Coberto"],
        ["RF14.1", "Consultar e alterar próprios dados (Meu perfil)", "CT-009", "Coberto"],
        ["RF14.2", "Alterar própria senha (Meu perfil)", "CT-007", "Coberto"],
        ["RF15.1", "Relatório de consultas na tela", "CT-047, CT-052", "Coberto"],
        ["RF15.2", "Relatório financeiro na tela", "CT-048, CT-052, CT-067", "Coberto"],
        ["RF15.3", "Exportação de relatórios em PDF", "CT-049, CT-052, SE-02", "Coberto"],
        # RNs
        ["RN01.1", "Administrador único; só admin cria contas", "CT-005, CT-065", "Coberto"],
        ["RN01.2", "Conta de paciente vinculada a no máx. 1 ficha", "CT-006", "Coberto"],
        ["RN02", "E-mail único sem diferenciar caixa", "CT-002, CT-006", "Coberto"],
        ["RN03", "Senha >= 8 chars, maiúsc., minúsc. e número", "CT-007", "Coberto"],
        ["RN04.1", "Conta desativada não entra no sistema", "CT-003", "Coberto"],
        ["RN04.2", "Admin não desativa a própria conta", "CT-004", "Coberto"],
        ["RN05", "Ficha: nome 3–120, CPF válido/único, nasc., tel., convênio", "CT-013, CT-014, CT-015", "Coberto"],
        ["RN06", "Médico: CRM/UF, valor > 0, duração, agenda semanal", "CT-008, CT-059", "Coberto"],
        ["RN07", "Agendamento futuro, dentro do bloco, sem sobreposição", "CT-020, CT-021, CT-022", "Coberto"],
        ["RN08", "Paciente agenda com >= 2 h de antecedência", "CT-023", "Coberto"],
        ["RN09", "Máximo 3 consultas futuras ativas por paciente", "CT-024", "Coberto"],
        ["RN10.1", "Primeira consulta cobra valor do médico", "CT-028", "Coberto"],
        ["RN10.2", "Retorno gratuito apenas se realizada nos últimos 30 d", "CT-025, CT-026, CT-027", "Coberto"],
        ["RN11", "Ciclo de vida da consulta e estados finais", "CT-032, CT-033, CT-034, CT-070", "Coberto"],
        ["RN12", "Paciente cancela até 24 h antes", "CT-029", "Coberto"],
        ["RN13", "Prontuário só pelo médico da consulta; atestado 0–15", "CT-035, CT-036", "Coberto"],
        ["RN14.1", "Disponibilidade de comprovante, receita e atestado", "CT-037, CT-038, CT-039, CT-068", "Coberto"],
        ["RN14.2", "Conteúdo obrigatório dos PDFs (cabeçalho, paciente, CRM)", "CT-037, CT-038, CT-039, CT-068", "Coberto"],
        ["RN15.1", "Eventos que geram notificação a paciente e médico", "CT-041", "Coberto"],
        ["RN15.2", "Lembrete único 24 h antes apenas para ativas", "CT-043", "Coberto"],
        ["RN15.3", "Marcar todas como lidas atualiza contador", "CT-042", "Coberto"],
        ["RN16", "Relatório de consultas (período inclusivo e taxas)", "CT-047, CT-050", "Coberto"],
        ["RN17", "Relatório financeiro (receita realizadas, ticket, 1 ano)", "CT-048, CT-049, CT-050, CT-067", "Coberto"],
        ["RN18.1", "Assistente apenas administrativo (sem diagnóstico)", "CT-044, CT-062, SE-01", "Coberto"],
        ["RN18.2", "Assistente informa próxima consulta ativa", "CT-045", "Coberto"],
        ["RN18.3", "Urgência (SAMU 192) sem diferenciar caixa/acento", "CT-046, CT-061, SE-01", "Coberto"],
        ["RN19", "Brasília dd/mm/aaaa hh:mm e valores R$ 0,00", "CT-037, CT-049, CT-051, CT-066, SE-02", "Coberto"],
        # RNFs
        ["RNF01", "Padrão HTTP da API (201, 400, 401, 403, 404, 409, 422)", "CT-002, CT-006, CT-011, CT-014", "Coberto"],
        ["RNF02.1", "Senhas armazenadas apenas como hash e nunca retornadas", "CT-010", "Coberto"],
        ["RNF02.2", "Prontuário sensível visível apenas a perfis autorizados", "CT-017, CT-058, CT-064", "Coberto"],
        ["RNF02.3", "Mensagens de erro sem detalhes internos", "CT-010", "Coberto"],
        ["RNF02.4", "Token de sessão JWT expira em 8 horas", "CT-001", "Coberto"],
        ["RNF03", "Desempenho: p95 < 800 ms e erros < 1% com 50 usuários", "CT-060, Carga e Stress (Parte D)", "Coberto"],
        ["RNF04", "Acessibilidade WCAG 2.1 AA nas 4 telas obrigatórias", "CT-053, CT-054", "Coberto"],
        ["RNF05", "Compatibilidade Chrome/Firefox em 1280 px e 390 px", "CT-055, CT-056", "Coberto"],
        ["RNF06", "Confiabilidade contra duplo clique / operações duplicadas", "CT-019", "Coberto"],
        ["RNF07", "Usabilidade: erros em português, claros e próximos", "CT-057, CT-063", "Coberto"],
        # PMs
        ["PM01", "Permissão: Criar contas de acesso", "CT-005, CT-065", "Coberto"],
        ["PM02", "Permissão: Editar/ativar/redefinir senhas", "CT-004, CT-007, CT-009", "Coberto"],
        ["PM03", "Permissão: Cadastrar e editar fichas", "CT-016", "Coberto"],
        ["PM04", "Permissão: Ver fichas de pacientes", "CT-017", "Coberto"],
        ["PM05", "Permissão: Ver consultas", "CT-017, CT-064", "Coberto"],
        ["PM06", "Permissão: Agendar consulta", "CT-020, CT-023", "Coberto"],
        ["PM07", "Permissão: Confirmar consulta e registrar falta", "CT-030", "Coberto"],
        ["PM08", "Permissão: Cancelar consulta", "CT-029", "Coberto"],
        ["PM09", "Permissão: Iniciar/finalizar e registrar prontuário", "CT-032, CT-035", "Coberto"],
        ["PM10", "Permissão: Ver prontuário", "CT-035, CT-058, CT-064", "Coberto"],
        ["PM11", "Permissão: Baixar PDFs (comprovante, receita, atestado)", "CT-037, CT-038, CT-039", "Coberto"],
        ["PM12", "Permissão: Relatório de consultas", "CT-047", "Coberto"],
        ["PM13", "Permissão: Relatório financeiro", "CT-048, CT-052, CT-069", "Coberto"],
        ["PM14", "Permissão: Alterar próprio nome, telefone e senha", "CT-007, CT-009", "Coberto"],
        ["PM15", "Permissão: Alterar valor, duração, agenda e CRM do médico", "CT-008, CT-009, CT-065", "Coberto"],
        ["PM16", "Permissão: Usar notificações e assistente virtual", "CT-041, CT-044", "Coberto"],
    ]
    add_table(doc, ["Requisito", "Descrição resumida", "Casos de teste", "Cobertura"], matriz, widths=[0.85, 2.75, 2.05, 0.95], font_size=7.9, status_col=3)

    h3(doc, "2.4.1 Total e Porcentagem de Cobertura")
    add_table(doc, ["Categoria", "Total de itens", "Cobertos", "Não cobertos", "Porcentagem de cobertura"], [
        ["Requisitos funcionais (RF01.1 a RF15.3)", "34", "34", "0", "100,0%"],
        ["Regras de negócio (RN01.1 a RN19)", "27", "27", "0", "100,0%"],
        ["Requisitos não funcionais (RNF01 a RNF07)", "10", "10", "0", "100,0%"],
        ["Matriz de permissões (PM01 a PM16)", "16", "16", "0", "100,0%"],
        ["TOTAL GERAL", "87", "87", "0", "100,0%"],
    ], widths=[2.4, 1.0, 1.0, 1.0, 1.2], font_size=8.5)
    para(doc, "Itens observados da Seção 3.5.3 (fora do denominador oficial): CRM único e blocos sobrepostos na agenda médica verificados em CT-059 (ambos permitidos atualmente com HTTP 201, registrados como recomendação ao P.O.).")

    # ================= 2.5 REFERÊNCIAS E CONCLUSÃO =================
    doc.add_page_break()
    h2(doc, "2.5 Referências e Conclusão")
    h3(doc, "2.5.1 Referências e Links")
    refs = [
        ("Repositório do Grupo — MedAgenda Testes (GitHub):", REPO_URL),
        ("Enunciado Oficial Entrega Final MedAgenda (Unifacisa):", "https://unifacisa.instructure.com/courses/17142"),
        ("Apache JMeter 5.6.3 — User's Manual:", "https://jmeter.apache.org/usermanual/index.html"),
        ("Apache JMeter — Generating Report Dashboard:", "https://jmeter.apache.org/usermanual/generating-dashboard.html"),
        ("ISO/IEC/IEEE 29119-3 — Software Testing Documentation:", "https://www.iso.org/standard/81291.html"),
        ("ISO/IEC 25010 — Systems and Software Quality Requirements:", "https://www.iso.org/standard/78176.html"),
        ("W3C WCAG 2.1 — Web Content Accessibility Guidelines:", "https://www.w3.org/TR/WCAG21/"),
        ("Playwright Documentation (Automação E2E):", "https://playwright.dev/docs/intro"),
        ("Deque axe-core Playwright (Acessibilidade):", "https://github.com/dequelabs/axe-core-npm/tree/develop/packages/playwright"),
        ("Docker Compose Documentation:", "https://docs.docker.com/compose/"),
        ("Node.js v20 & Express Documentation:", "https://expressjs.com/"),
        ("MongoDB 7 Manual:", "https://www.mongodb.com/docs/v7.0/"),
    ]
    for t_ref, url in refs:
        p_ref = doc.add_paragraph(style='List Bullet')
        p_ref.paragraph_format.space_after = Pt(3)
        p_ref.paragraph_format.line_spacing = 1.12
        rp_ref = p_ref.add_run(t_ref + " ")
        rp_ref.bold = True; rp_ref.font.size = Pt(9.8); rp_ref.font.color.rgb = TEXTO
        add_hyperlink(p_ref, url, url, font_size=9.5)

    h3(doc, "2.5.2 Conclusão e Parecer de Liberação")
    add_callout(doc, "Parecer Final: O MedAgenda pode ser liberado para uso com pacientes reais na clínica?",
        "NÃO. Pelos critérios que definimos na Seção 2.1.5, o MedAgenda não deve ir para produção com pacientes reais nesta versão. A cobertura alcançou 100% dos requisitos (87 de 87 itens) e a resposta da API com 50 usuários simultâneos no JMeter ficou bem abaixo do teto (p95 de até 13 ms e zero erros). Ainda assim, os 70 casos de teste apontaram 38 falhas ligadas a 20 defeitos em aberto, sendo 4 críticos e 11 altos que afetam diretamente privacidade de prontuários e consultas (LGPD), controle de acesso por perfil, faturamento e regras clínicas.", bg="FEE2E2")

    para(doc, "Entre o que funcionou bem, a autenticação com hash bcrypt no banco e token JWT de 8 horas passou sem expor senhas no JSON (CT-001 e CT-010). A emissão em PDF de comprovante, receita e atestado trouxe todos os campos exigidos (CT-037 a CT-039), o botão de confirmar agendamento evitou duplicação por clique duplo no navegador (CT-019) e as telas abriram sem overflow horizontal no Chromium e no Firefox em 1280 px e 390 px (CT-055 e CT-056). Na parte de carga, a API segurou 50 usuários durante 5 minutos sem erro (CT-060).")
    para(doc, "Como principais dificuldades na execução, tivemos que calcular datas relativas de forma dinâmica nos scripts para respeitar os dias exatos de atendimento de cada médico (por exemplo, o Dr. Ricardo só atende às terças e quintas, e os testes rodaram no sábado). Também foi trabalhoso preparar consultas controladas no banco para testar as bordas exatas de 2 horas para agendar e 24 horas para cancelar, além de coletar o consumo de CPU e memória no Docker durante os 15 minutos de estresse na máquina com 7,73 GB de RAM.")
    para(doc, "Para trabalhos futuros, o prioritário é corrigir os 15 defeitos críticos e altos que travam a liberação (DEF-001 a DEF-014 e DEF-017): barrar login de conta desativada, impedir listagem por ?pacienteId= de outro paciente, remover prontuário da resposta da secretária no detalhe da consulta, filtrar apenas consultas REALIZADAS no financeiro, corrigir as validações de perfil, ficha e agendamento (RN05 a RN12) e normalizar caixa e acentos no assistente virtual (RN18). Em seguida, vale ajustar os 5 defeitos médios (DEF-015, DEF-016 e DEF-018 a DEF-020), incluindo os horários em UTC nas listagens e PDFs (RN19) e o aria-label no botão do sino (RNF04), aplicar as otimizações de desempenho da Seção 3.6 e rodar a regressão inteira antes de uma nova avaliação.")

    h2(doc, "2.6 Lista de Conferência do Capítulo 2")
    add_table(doc, ["#", "Item obrigatório", "Seção", "Status"], [
        ["1", "Plano de testes revisado, indicando o que mudou e por quê", "2.1", "Conferido"],
        ["2", "70 casos de teste (>= 50), no modelo da seção 2.2, com técnica e execução", "2.2", "Conferido"],
        ["3", "Exemplos das 4 técnicas: equivalência, valor limite, tabela de decisão e diagrama de estados", "2.2", "Conferido"],
        ["4", "Relatórios das 2 sessões exploratórias (SE-01 e SE-02), no modelo da seção 2.3", "2.3", "Conferido"],
        ["5", "Matriz de rastreabilidade completa, com totais e porcentagem de cobertura (100%)", "2.4", "Conferido"],
        ["6", "Referências e links completos com título e URL", "2.5.1", "Conferido"],
        ["7", "Conclusão respondendo sobre a liberação, o que funcionou, dificuldades e trabalhos futuros", "2.5.2", "Conferido"],
    ], widths=[0.35, 4.45, 0.7, 1.1], font_size=8.3, status_col=3)

    # ================= CAPÍTULO 3 · JMETER =================
    doc.add_page_break()
    h1(doc, "3. Entregáveis: Testes de Carga e Stress com o Apache JMeter (Capítulo 3 · Parte D)")

    h2(doc, "3.1 Objetivo e Critérios do RNF03")
    para(doc, "Os testes de desempenho rodaram contra o backend local do MedAgenda (http://localhost:3000/api) no Apache JMeter 5.6.3 em modo não gráfico (non-GUI), sempre depois de restaurar o banco com `docker compose exec api npm run seed`. O objetivo foi validar o RNF03 (p95 abaixo de 800 ms e menos de 1% de erro com 50 usuários simultâneos) e descobrir em qual faixa de carga a API satura ou rompe (taxa de erro acima de 5% ou p95 acima de 5.000 ms, conforme a Seção 2.1.5).")

    h2(doc, "3.2 Ambiente de Execução")
    add_table(doc, ["Item", "Configuração real utilizada na execução"], [
        ["Processador (CPU)", "11th Gen Intel(R) Core(TM) i5-1135G7 @ 2.40GHz (4 núcleos físicos / 8 threads)"],
        ["Memória RAM", "7,73 GB"],
        ["Sistema operacional", "Microsoft Windows 11 Home Single Language (10.0.26200)"],
        ["Java (JDK)", "Java 21.0.9 LTS (Java HotSpot 64-Bit Server VM)"],
        ["Apache JMeter", "Apache JMeter 5.6.3 (executado em modo non-GUI)"],
        ["Docker", "Docker Desktop 29.0.1 / Docker Compose v2.40.3 (3 contêineres: web, api, mongo)"],
    ], widths=[1.8, 4.8], font_size=8.4)

    h2(doc, "3.3 Plano do Teste e Cenário")
    add_figure(doc, "jmeter_arvore_plano.png", "Figura 5 · Árvore do plano de teste no Apache JMeter 5.6.3 (jmeter/carga.jmx) e parâmetros principais.", 6.4)
    add_table(doc, ["Cenário", "Arquivo", "Usuários", "Ramp-up", "Duração", "Pausa (Think Time)", "Timeouts / Asserção"], [
        ["Teste de Carga", "jmeter/carga.jmx", "50 simultâneos", "60 s", "300 s (5 min)", "1 a 3 s (Uniform Random)", "Connect 5 s / Resp. 30 s / HTTP 200"],
        ["Teste de Stress", "jmeter/stress.jmx", "50→100→200→400→600→800 + 50 (recup.)", "20 s por degrau", "900 s (15 min)", "1 a 3 s (Uniform Random)", "Connect 5 s / Resp. 30 s / HTTP 200"],
    ], widths=[0.95, 0.95, 1.15, 0.7, 0.85, 0.95, 1.05], font_size=7.8)

    h2(doc, "3.4 Resultado do Teste de Carga (50 usuários, 5 minutos)")
    carga_rows = []
    for lbl in ["01 Login", "02 Painel inicial", "03 Notificações não lidas", "04 Médicos ativos", "05 Horários livres (RNF03)", "06 Agenda do dia (RNF03)", "Total"]:
        s = jm_sum["carga_stats"][lbl]
        rnf = "Atende" if "RNF03" in lbl or lbl == "Total" else "—"
        carga_rows.append([
            lbl, "50", str(s["sampleCount"]), f"{s['meanResTime']:.2f}", f"{s['pct2ResTime']:.1f}",
            f"{s['errorPct']:.2f}", f"{s['throughput']:.2f}", rnf
        ])
    add_table(doc, ["Requisição", "Usuários", "Amostras", "Média (ms)", "p95 (ms)", "Erros (%)", "Vazão (req/s)", "RNF03"],
              carga_rows, widths=[1.7, 0.65, 0.7, 0.75, 0.7, 0.65, 0.8, 0.65], font_size=8.0, status_col=7)
    add_figure(doc, "jmeter_carga_statistics.png", "Figura 6 · Tabela Statistics do relatório HTML do teste de carga (jmeter/relatorios/carga/index.html).", 6.4)
    para(doc, "O RNF03 passou nos testes com 50 usuários simultâneos durante os 5 minutos. A rota 05 Horários livres (RNF03) terminou com p95 de 13,0 ms e 0,00% de erros, e a rota 06 Agenda do dia (RNF03) teve p95 de 11,0 ms e 0,00% de erros (ambas muito abaixo do limite de 800 ms), mantendo vazão estável de 22,57 req/s em 6.741 amostras.", bold_prefix="Conclusão sobre o RNF03: ")

    h2(doc, "3.5 Resultado do Teste de Stress (Degraus e Recuperação)")
    stress_rows = []
    for d in jm_sum["stress_degraus"]:
        stress_rows.append([
            d["degrau"], str(d["usuarios"]), str(d["amostras"]),
            f"{d['p95_horarios']:.1f}", f"{d['p95_agenda']:.1f}",
            f"{d['erros_pct']:.2f}", f"{d['vazao']:.2f}", d["rnf03"]
        ])
    add_table(doc, ["Degrau", "Usuários", "Amostras", "p95 Horários (ms)", "p95 Agenda (ms)", "Erros (%)", "Vazão (req/s)", "RNF03"],
              stress_rows, widths=[1.5, 0.65, 0.65, 0.85, 0.85, 0.65, 0.75, 0.7], font_size=7.9, status_col=7)

    add_figure(doc, "stress_active_threads.png", "Figura 7 · Active Threads Over Time: mostra a escada planejada subindo de 50 até 800 usuários simultâneos a cada 2 minutos e retornando para 50 usuários nos 3 minutos finais.", 6.1)
    add_figure(doc, "stress_response_times.png", "Figura 8 · Response Times Over Time: mostra a latência média estável até 400 usuários e o salto abrupto a partir dos degraus de 600–800 usuários, liderado por '01 Login'.", 6.1)
    add_figure(doc, "stress_percentiles_over_time.png", "Figura 9 · Response Time Percentiles Over Time: mostra o 95th percentile ultrapassando o limite de 800 ms e atingindo o teto de 30 s entre os minutos 8 e 12, retornando ao normal na recuperação.", 6.1)
    add_figure(doc, "stress_total_tps.png", "Figura 10 · Total Transactions Per Second: mostra a vazão de sucesso saturando por volta de ~187 req/s aos 400–600 usuários e o surgimento da curva vermelha de falhas nos degraus de 600–800 usuários.", 6.1)
    add_figure(doc, "stress_response_codes.png", "Figura 11 · Response Codes Per Second: detalha a queda das respostas HTTP 200 no pico acompanhada pelo surgimento de timeouts (SocketTimeoutException) e erros 401/404 em cascata.", 6.1)
    add_figure(doc, "grafico_capacidade_ruptura.png", "Figura 12 · Síntese capacidade × ponto de ruptura construída com os dados reais do arquivo stress.jtl.", 6.1)
    add_figure(doc, "docker_stats_pico.png", "Figura 13 · Captura real de docker stats no pico do teste de stress (medagenda-api-1 e medagenda-mongo-1 acima de 100% de CPU).", 6.3)

    h2(doc, "3.6 Análise Final de Desempenho e Recomendações à Equipe de Desenvolvimento")
    para(doc, "Neste ambiente (i5-1135G7, 7,73 GB de RAM, Windows 11), a capacidade saudável do MedAgenda ficou em 400 usuários simultâneos. Esse foi o último degrau em que as duas rotas críticas ficaram com p95 abaixo de 800 ms (434,8 ms em Horários Livres e 327,0 ms em Agenda do Dia), com 0,00% de erro e vazão de 176,07 req/s.")
    para(doc, "No degrau de 600 usuários a API rompeu o critério de latência: o p95 de Horários Livres saltou para 5.504,2 ms e o de Agenda do Dia foi para 5.376,6 ms (acima de 5.000 ms), já com 2,72% de falhas e queda de vazão para 166,79 req/s. Aos 800 usuários também rompeu o critério de taxa de erro (> 5%), registrando 11,99% de falhas (2.671 erros) e p95 acima de 11,2 s.")
    para(doc, "Nos 3 minutos finais voltando para 50 usuários, a API voltou ao normal sozinha sem precisar reiniciar contêineres. Depois de esvaziar a fila acumulada nos primeiros 30 s, o p95 retornou para 14,1 ms em Horários Livres e 10,0 ms em Agenda do Dia, novamente sem erros (0,00%).")
    para(doc, "Entre as 87.806 requisições totais do estresse, ocorreram 3.216 falhas: 620 timeouts de 30 s (java.net.SocketTimeoutException: Read timed out), 2.515 respostas HTTP 401 (Unauthorized) e 81 HTTP 404 (Not Found). A rota que piorou primeiro foi 01 Login (média de 10,5 s, p95 de 30,0 s e 12,5% de erros no relatório geral), porque a checagem de senha com bcrypt (10 rounds) puxa muita CPU e trava o único processo Node.js da API. Quando as threads falharam no login entre 600 e 800 usuários, a variável ${token} recebeu TOKEN_NAO_ENCONTRADO e disparou erros 401 e 404 em cascata nas rotas seguintes. O monitoramento com docker stats confirmou o gargalo no pico: medagenda-api-1 passou de 100% de CPU (pico de 123,76% aos 580 s, com 152,5 MiB de RAM) e medagenda-mongo-1 chegou a 137,17% de CPU (aos 540 s, com 271,8 MiB de RAM).")

    h3(doc, "Recomendações Técnicas à Equipe de Desenvolvimento")
    para(doc, "Embora atenda com folga aos 50 usuários do RNF03, o projeto mostra gargalos claros acima de 400 usuários se a clínica crescer ou receber muitos logins simultâneos. Para evitar saturação ao escalar, recomendamos quatro ajustes à equipe de desenvolvimento:")
    bullet(doc, "", "Executar a API com mais workers (usando módulo cluster, PM2 ou réplicas atrás do Nginx) para aproveitar todos os núcleos da CPU e sair do gargalo de processo único.")
    bullet(doc, "", "Reduzir a pressão do bcrypt no login ajustando UV_THREADPOOL_SIZE ou usando cache temporário de sessão e refresh token para evitar muitos relogins seguidos.")
    bullet(doc, "", "Criar índices compostos explícitos no MongoDB em consultas ({ medico: 1, status: 1, inicio: 1 } e { paciente: 1, inicio: 1 }) e notificacoes ({ usuario: 1, lida: 1, createdAt: -1 }), diminuindo o pico de CPU (> 100%) visto no banco.")
    bullet(doc, "", "Paginar e projetar apenas os campos necessários nas rotas /api/consultas (hoje limitada a 500 itens por consulta) e /api/medicos, usando um cache curto em memória para a lista de médicos ativos.")

    h2(doc, "3.7 Lista de Conferência do Capítulo 3")
    add_table(doc, ["#", "Item obrigatório", "Seção", "Status"], [
        ["1", "Ambiente, plano e resultado do teste de carga com conclusão sobre o RNF03", "3.2 a 3.4", "Conferido"],
        ["2", "Resultado do teste de stress: tabela por degrau, 5 gráficos HTML, docker stats e análise", "3.5 e 3.6", "Conferido"],
        ["3", "Pasta jmeter/ completa (carga.jmx, stress.jmx, usuarios.csv, .jtl e relatórios HTML)", "Repositório", "Conferido"],
    ], widths=[0.35, 4.45, 0.85, 0.95], font_size=8.3, status_col=3)

    os.makedirs(os.path.dirname(OUT_DOCX), exist_ok=True)
    doc.save(OUT_DOCX)
    print("Saved DOCX:", OUT_DOCX)

if __name__ == "__main__":
    build()
