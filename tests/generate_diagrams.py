import os
import pypdf
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT_DIR = r"C:\Users\Eduar\.gemini\antigravity\scratch\medagenda\medagenda\entregavel\imagens"
os.makedirs(OUT_DIR, exist_ok=True)

# Try extracting UNIFACISA logo from Phase 1 PDF
def extract_logo():
    pdf_path = r"C:\Users\Eduar\Downloads\Projeto Plano de Testes MedAgenda.docx.pdf"
    if not os.path.exists(pdf_path):
        return
    reader = pypdf.PdfReader(pdf_path)
    p0 = reader.pages[0]
    for i, img in enumerate(p0.images):
        out = os.path.join(OUT_DIR, f"unifacisa_logo_{i}_{img.name}")
        with open(out, "wb") as f:
            f.write(img.data)
        print("Extracted logo:", out)

def box(ax, x, y, w, h, title, subtitle="", fc="#EBF3F9", ec="#1E5B94", lw=1.6, title_size=9.5, sub_size=7.5, bold=True, title_color="#0F2C4C"):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.02", facecolor=fc, edgecolor=ec, linewidth=lw)
    ax.add_patch(p)
    if subtitle:
        ax.text(x + w/2, y + h*0.64, title, ha="center", va="center", fontsize=title_size, fontweight="bold" if bold else "normal", color=title_color, family="DejaVu Sans")
        ax.text(x + w/2, y + h*0.30, subtitle, ha="center", va="center", fontsize=sub_size, color="#334155", family="DejaVu Sans")
    else:
        ax.text(x + w/2, y + h/2, title, ha="center", va="center", fontsize=title_size, fontweight="bold" if bold else "normal", color=title_color, family="DejaVu Sans")

def arrow(ax, x1, y1, x2, y2, label="", color="#1E5B94", rad=0.0, lx=None, ly=None, style="-|>"):
    arr = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=13, linewidth=1.4, color=color,
                          connectionstyle=f"arc3,rad={rad}")
    ax.add_patch(arr)
    if label:
        mx = lx if lx is not None else (x1 + x2)/2
        my = ly if ly is not None else (y1 + y2)/2 + 0.025
        ax.text(mx, my, label, ha="center", va="center", fontsize=7.5, color="#1E293B",
                bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.85))

def make_architecture():
    fig, ax = plt.subplots(figsize=(11, 5.8), dpi=200)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(0.5, 0.95, "MedAgenda — Arquitetura de Componentes e Contêineres Docker", ha="center", va="center", fontsize=12.5, fontweight="bold", color="#0F2C4C")

    # Clientes / Testes
    grp_cli = FancyBboxPatch((0.03, 0.14), 0.22, 0.72, boxstyle="round,pad=0.015", facecolor="#F8FAFC", edgecolor="#94A3B8", linestyle="--", linewidth=1.2)
    ax.add_patch(grp_cli)
    ax.text(0.14, 0.83, "Clientes & Testes", ha="center", va="center", fontsize=9.5, fontweight="bold", color="#475569")
    box(ax, 0.055, 0.61, 0.17, 0.14, "Navegador Web", "Admin, Secretária,\nMédico, Paciente", fc="#EFF6FF", ec="#2563EB")
    box(ax, 0.055, 0.39, 0.17, 0.14, "Playwright + axe", "Testes E2E, WCAG 2.1\ne Responsividade", fc="#F0FDF4", ec="#16A34A")
    box(ax, 0.055, 0.18, 0.17, 0.14, "Apache JMeter 5.6.3", "Testes de Carga e\nStress (HTTP/REST)", fc="#FFF7ED", ec="#EA580C")

    # Docker Compose boundary
    grp_doc = FancyBboxPatch((0.31, 0.10), 0.66, 0.78, boxstyle="round,pad=0.015", facecolor="#F1F5F9", edgecolor="#0F5F73", linewidth=1.6)
    ax.add_patch(grp_doc)
    ax.text(0.64, 0.85, "Docker Compose (Rede medagenda_default)", ha="center", va="center", fontsize=10, fontweight="bold", color="#0F5F73")

    # Web container
    box(ax, 0.35, 0.56, 0.24, 0.20, "Contêiner: web", "React 18 + Vite\nServido por Nginx (:80)\nPorta host: localhost:8080", fc="#E0F2FE", ec="#0284C7")
    # API container
    box(ax, 0.35, 0.18, 0.26, 0.24, "Contêiner: api", "Node.js 20 + Express\nAuth JWT (8h) + PDFKit\nAssistente Local / Regras RN\nPorta host: localhost:3000/api", fc="#ECFDF5", ec="#059669")
    # Mongo container
    box(ax, 0.70, 0.18, 0.23, 0.24, "Contêiner: mongo", "MongoDB 7\nColeções: usuarios, pacientes,\nconsultas, notificacoes,\nmensagemchats (:27017)", fc="#FEF3C7", ec="#D97706")
    # Volume
    box(ax, 0.70, 0.56, 0.23, 0.15, "Volume Persistente", "dados-mongo (/data/db)\nRestauração via:\nnpm run seed", fc="#F3E8FF", ec="#7C3AED")

    arrow(ax, 0.225, 0.68, 0.35, 0.68, "HTTP :8080")
    arrow(ax, 0.225, 0.46, 0.35, 0.62, "HTTP :8080")
    arrow(ax, 0.225, 0.25, 0.35, 0.28, "REST JSON :3000")
    arrow(ax, 0.47, 0.56, 0.47, 0.42, "Proxy /api\nou fetch JSON", lx=0.40, ly=0.49)
    arrow(ax, 0.61, 0.30, 0.70, 0.30, "Mongoose\nTCP :27017", lx=0.655, ly=0.35)
    arrow(ax, 0.815, 0.42, 0.815, 0.56, "Persistência", lx=0.88, ly=0.49)

    p = os.path.join(OUT_DIR, "diagrama_arquitetura.png")
    plt.tight_layout(); plt.savefig(p, dpi=200, bbox_inches="tight"); plt.close()
    print("Saved:", p)

def make_use_cases():
    fig, ax = plt.subplots(figsize=(11, 6.8), dpi=200)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.text(0.5, 0.96, "MedAgenda — Diagrama de Casos de Uso e Permissões por Perfil", ha="center", va="center", fontsize=12.5, fontweight="bold", color="#0F2C4C")

    # System boundary
    bnd = FancyBboxPatch((0.20, 0.05), 0.60, 0.87, boxstyle="round,pad=0.015", facecolor="#F8FAFC", edgecolor="#1E5B94", linewidth=1.6)
    ax.add_patch(bnd)
    ax.text(0.5, 0.90, "Fronteira do Sistema MedAgenda", ha="center", va="center", fontsize=10, fontweight="bold", color="#1E5B94")

    # Actors
    def actor(x, y, name):
        circ = patches.Circle((x, y+0.045), 0.018, facecolor="white", edgecolor="#1E293B", lw=1.6)
        ax.add_patch(circ)
        ax.plot([x, x], [y+0.027, y-0.015], color="#1E293B", lw=1.6)
        ax.plot([x-0.02, x+0.02], [y+0.012, y+0.012], color="#1E293B", lw=1.6)
        ax.plot([x, x-0.018], [y-0.015, y-0.045], color="#1E293B", lw=1.6)
        ax.plot([x, x+0.018], [y-0.015, y-0.045], color="#1E293B", lw=1.6)
        ax.text(x, y-0.07, name, ha="center", va="center", fontsize=9, fontweight="bold", color="#0F2C4C")

    actor(0.09, 0.74, "Administrador")
    actor(0.09, 0.28, "Secretária\n(Recepção)")
    actor(0.91, 0.74, "Médico")
    actor(0.91, 0.28, "Paciente")

    def uc(x, y, text, fc="#EFF6FF", ec="#2563EB"):
        el = patches.Ellipse((x, y), 0.24, 0.068, facecolor=fc, edgecolor=ec, lw=1.3)
        ax.add_patch(el)
        ax.text(x, y, text, ha="center", va="center", fontsize=7.6, color="#0F2C4C", fontweight="bold")

    # Left / Center / Right UCs
    uc(0.35, 0.83, "RF02: Gerenciar Contas\ne Agenda Médica", "#FEF3C7", "#D97706")
    uc(0.35, 0.73, "RF15.2: Relatório Financeiro\n(Tela e PDF)", "#FEF3C7", "#D97706")
    uc(0.35, 0.62, "RF03: Cadastrar / Buscar /\nEditar Fichas de Pacientes", "#E0F2FE", "#0284C7")
    uc(0.35, 0.51, "RF05: Agendar Consulta\n(Horário Livre ou Encaixe)", "#E0F2FE", "#0284C7")
    uc(0.35, 0.40, "RF07.1/07.2: Confirmar\nConsulta e Registrar Falta", "#E0F2FE", "#0284C7")
    uc(0.35, 0.29, "RF15.1/15.3: Relatório de\nConsultas (Tela e PDF)", "#E0F2FE", "#0284C7")

    uc(0.65, 0.78, "RF08: Iniciar / Finalizar\nAtendimento e Prontuário", "#DCFCE7", "#16A34A")
    uc(0.65, 0.66, "RF09: Emitir PDFs\n(Comprovante, Receita, Atestado)", "#DCFCE7", "#16A34A")
    uc(0.65, 0.53, "RF06: Agendar Consulta\npelo Portal (2h antes)", "#F3E8FF", "#9333EA")
    uc(0.65, 0.42, "RF07.3: Cancelar Consulta\n(Paciente até 24h antes)", "#F3E8FF", "#9333EA")
    uc(0.50, 0.19, "RF01 / RF10 / RF14: Login, Logout,\nPainel Inicial e Meu Perfil", "#F1F5F9", "#475569")
    uc(0.50, 0.10, "RF11 / RF12 / RF13: Notificações,\nLembretes 24h e Assistente Virtual", "#F1F5F9", "#475569")

    # Associations
    for ty in [0.83, 0.73, 0.62, 0.51, 0.40, 0.29]:
        ax.plot([0.12, 0.23], [0.74, ty], color="#64748B", lw=0.9)
    for ty in [0.62, 0.51, 0.40, 0.29]:
        ax.plot([0.12, 0.23], [0.28, ty], color="#64748B", lw=0.9)
    ax.plot([0.12, 0.53], [0.28, 0.42], color="#64748B", lw=0.9)

    for ty in [0.78, 0.66, 0.29]:
        ax.plot([0.88, 0.77 if ty > 0.5 else 0.47], [0.74, ty], color="#64748B", lw=0.9)
    for ty in [0.66, 0.53, 0.42]:
        ax.plot([0.88, 0.77], [0.28, ty], color="#64748B", lw=0.9)

    # Common links to bottom shared UCs
    for ax_x, ax_y in [(0.12, 0.74), (0.12, 0.28), (0.88, 0.74), (0.88, 0.28)]:
        ax.plot([ax_x, 0.38 if ax_x < 0.5 else 0.62], [ax_y, 0.15], color="#94A3B8", lw=0.7, ls=":")

    p = os.path.join(OUT_DIR, "diagrama_casos_uso.png")
    plt.tight_layout(); plt.savefig(p, dpi=200, bbox_inches="tight"); plt.close()
    print("Saved:", p)

def make_data_model():
    fig, ax = plt.subplots(figsize=(11.5, 6.5), dpi=200)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.text(0.5, 0.96, "MedAgenda — Modelo Lógico de Dados (MongoDB 7 / Mongoose)", ha="center", va="center", fontsize=12.5, fontweight="bold", color="#0F2C4C")

    def entity(x, y, w, h, name, fields, color="#1E5B94"):
        hdr_h = 0.045
        body = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.005", facecolor="white", edgecolor=color, lw=1.5)
        ax.add_patch(body)
        hdr = FancyBboxPatch((x, y+h-hdr_h), w, hdr_h, boxstyle="round,pad=0.005", facecolor=color, edgecolor=color, lw=1.5)
        ax.add_patch(hdr)
        ax.text(x+w/2, y+h-hdr_h/2, name, ha="center", va="center", fontsize=9, fontweight="bold", color="white")
        step = (h - hdr_h - 0.015) / max(len(fields), 1)
        for idx, fld in enumerate(fields):
            fy = y + h - hdr_h - 0.012 - (idx + 0.5) * step
            ax.text(x + 0.012, fy, fld, ha="left", va="center", fontsize=7.3, color="#1E293B", family="DejaVu Sans")

    entity(0.03, 0.52, 0.27, 0.37, "usuarios (Usuario)", [
        "_id : ObjectId (PK)",
        "nome : String (req)",
        "email : String (unique, lower)",
        "senhaHash : String (bcrypt)",
        "perfil : ADMIN|MEDICO|SEC|PAC",
        "telefone : String",
        "ativo : Boolean (default true)",
        "crm, especialidade : String",
        "valorConsulta, duracaoConsulta",
        "agenda : [{diaSemana, inicio, fim}]",
        "paciente : ObjectId (FK->pacientes)"
    ], "#0F5F73")

    entity(0.03, 0.08, 0.27, 0.34, "pacientes (Paciente)", [
        "_id : ObjectId (PK)",
        "nome : String (req)",
        "cpf : String (req)",
        "dataNascimento : Date (req)",
        "sexo : F | M | OUTRO",
        "telefone, email : String",
        "convenio, carteirinha : String",
        "alergias, observacoes : String",
        "createdAt, updatedAt : Date"
    ], "#0284C7")

    entity(0.38, 0.34, 0.30, 0.55, "consultas (Consulta)", [
        "_id : ObjectId (PK)",
        "paciente : ObjectId (FK->pacientes)",
        "medico : ObjectId (FK->usuarios)",
        "inicio : Date (req)",
        "fim : Date (req)",
        "tipo : PRIMEIRA | RETORNO",
        "status : AGENDADA|CONFIRMADA|",
        "  EM_ATENDIMENTO|REALIZADA|",
        "  CANCELADA|FALTOU",
        "motivo, motivoCancelamento",
        "valor : Number | convenio : String",
        "criadaPor, canceladaPor (FK)",
        "lembreteEnviado : Boolean",
        "prontuario : {queixa, anamnese,",
        "  diagnostico, conduta, prescricao[],",
        "  atestadoDias, registradoPor, Em}"
    ], "#1E5B94")

    entity(0.74, 0.56, 0.23, 0.30, "notificacoes (Notificacao)", [
        "_id : ObjectId (PK)",
        "usuario : ObjectId (FK->usuarios)",
        "tipo : CONSULTA|LEMBRETE|...",
        "titulo : String",
        "mensagem : String",
        "lida : Boolean (default false)",
        "consulta : ObjectId (FK->consultas)",
        "createdAt : Date"
    ], "#7C3AED")

    entity(0.74, 0.14, 0.23, 0.26, "mensagemchats (MensagemChat)", [
        "_id : ObjectId (PK)",
        "usuario : ObjectId (FK->usuarios)",
        "autor : USUARIO | ASSISTENTE",
        "texto : String",
        "createdAt : Date"
    ], "#059669")

    # Relations
    arrow(ax, 0.165, 0.52, 0.165, 0.42, "1 : 0..1", "#0F5F73", lx=0.205, ly=0.47)
    arrow(ax, 0.30, 0.72, 0.38, 0.72, "1 : N (médico)", "#1E5B94", lx=0.34, ly=0.755)
    arrow(ax, 0.30, 0.25, 0.38, 0.46, "1 : N (paciente)", "#0284C7", lx=0.33, ly=0.38)
    arrow(ax, 0.68, 0.73, 0.74, 0.73, "1 : N", "#7C3AED", lx=0.71, ly=0.76)
    arrow(ax, 0.30, 0.50, 0.74, 0.24, "1 : N (usuário)", "#059669", rad=0.38, lx=0.52, ly=0.14)

    p = os.path.join(OUT_DIR, "diagrama_modelo_dados.png")
    plt.tight_layout(); plt.savefig(p, dpi=200, bbox_inches="tight"); plt.close()
    print("Saved:", p)

def make_state_diagram():
    fig, ax = plt.subplots(figsize=(11.5, 5.5), dpi=200)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.text(0.5, 0.94, "MedAgenda — Diagrama de Transição de Estados da Consulta (RN11)", ha="center", va="center", fontsize=12.5, fontweight="bold", color="#0F2C4C")

    # Start dot
    ax.add_patch(patches.Circle((0.05, 0.62), 0.018, facecolor="#0F2C4C", edgecolor="#0F2C4C"))

    def state(x, y, w, h, title, sub="", final=False, fc="#EFF6FF", ec="#1E5B94"):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.015,rounding_size=0.04", facecolor=fc, edgecolor=ec, lw=2.0 if final else 1.5)
        ax.add_patch(p)
        if final:
            p2 = FancyBboxPatch((x+0.006, y+0.006), w-0.012, h-0.012, boxstyle="round,pad=0.01,rounding_size=0.03", facecolor="none", edgecolor=ec, lw=0.9)
            ax.add_patch(p2)
        if sub:
            ax.text(x+w/2, y+h*0.63, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color="#0F2C4C")
            ax.text(x+w/2, y+h*0.30, sub, ha="center", va="center", fontsize=7.5, color="#475569")
        else:
            ax.text(x+w/2, y+h/2, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color="#0F2C4C")

    state(0.14, 0.54, 0.15, 0.16, "AGENDADA", "Estado inicial")
    state(0.37, 0.54, 0.15, 0.16, "CONFIRMADA", "Recepção/Admin")
    state(0.60, 0.54, 0.17, 0.16, "EM_ATENDIMENTO", "Médico (no dia)")
    state(0.84, 0.54, 0.14, 0.16, "REALIZADA", "Estado final", final=True, fc="#DCFCE7", ec="#16A34A")

    state(0.25, 0.14, 0.17, 0.16, "CANCELADA", "Estado final", final=True, fc="#FEE2E2", ec="#DC2626")
    state(0.56, 0.14, 0.17, 0.16, "FALTOU", "Estado final", final=True, fc="#FEF3C7", ec="#D97706")

    arrow(ax, 0.068, 0.62, 0.14, 0.62, "agendar", lx=0.105, ly=0.66)
    arrow(ax, 0.29, 0.62, 0.37, 0.62, "confirmar\n(recepção)", lx=0.33, ly=0.68)
    arrow(ax, 0.52, 0.62, 0.60, 0.62, "iniciar\n(médico, no dia)", lx=0.56, ly=0.68)
    arrow(ax, 0.77, 0.62, 0.84, 0.62, "finalizar\n(c/ diagnóstico)", lx=0.805, ly=0.68)

    arrow(ax, 0.215, 0.54, 0.30, 0.30, "cancelar\n(recepção / pac. ≥24h)", color="#DC2626", lx=0.17, ly=0.41)
    arrow(ax, 0.42, 0.54, 0.36, 0.30, "cancelar", color="#DC2626", lx=0.42, ly=0.41)

    arrow(ax, 0.25, 0.54, 0.58, 0.30, "registrar falta\n(após horário)", color="#D97706", rad=-0.12, lx=0.45, ly=0.36)
    arrow(ax, 0.48, 0.54, 0.64, 0.30, "registrar falta\n(após horário)", color="#D97706", lx=0.59, ly=0.43)

    ax.text(0.5, 0.04, "Estados finais (REALIZADA, CANCELADA, FALTOU): nenhuma transição de saída é permitida (espera-se HTTP 422).",
            ha="center", va="center", fontsize=8.5, style="italic", color="#475569")

    p = os.path.join(OUT_DIR, "diagrama_estados_rn11.png")
    plt.tight_layout(); plt.savefig(p, dpi=200, bbox_inches="tight"); plt.close()
    print("Saved:", p)

if __name__ == "__main__":
    extract_logo()
    make_architecture()
    make_use_cases()
    make_data_model()
    make_state_diagram()
