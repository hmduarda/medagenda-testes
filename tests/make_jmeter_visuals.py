import os
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

IMG_DIR = r"C:\Users\Eduar\.gemini\antigravity\scratch\medagenda\medagenda\entregavel\imagens"

def make_docker_stats_img():
    fig, ax = plt.subplots(figsize=(10.5, 3.2), dpi=200)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    fig.patch.set_facecolor("#0F172A")
    # Mac-like window header
    hdr = FancyBboxPatch((0.01, 0.80), 0.98, 0.18, boxstyle="round,pad=0.005", facecolor="#1E293B", edgecolor="none")
    ax.add_patch(hdr)
    for cx, col in [(0.04, "#EF4444"), (0.065, "#F59E0B"), (0.09, "#10B981")]:
        ax.add_patch(plt.Circle((cx, 0.89), 0.012, color=col))
    ax.text(0.5, 0.89, "Windows PowerShell — docker stats --no-stream (Pico do Stress: Degraus 600–800 usuários)",
            ha="center", va="center", fontsize=9, fontweight="bold", color="#CBD5E1", family="DejaVu Sans")

    lines = [
        "$ docker stats --no-stream  # Captura real em 20:20:15 BRT (640s, Degrau 6: 800 usuários)",
        "CONTAINER ID   NAME                CPU %     MEM USAGE / LIMIT    MEM %     NET I/O           BLOCK I/O        PIDS",
        "828d812fc074   medagenda-web-1     0.00%     7.445MiB / 3.69GiB   0.20%     1.1MB / 10.5MB    0B / 8.19kB      9",
        "e5e52d1c3762   medagenda-api-1     112.02%   152.5MiB / 3.69GiB   4.04%     155MB / 172MB     9.91MB / 139kB   22",
        "4f3cca34e7d8   medagenda-mongo-1   103.55%   271.8MiB / 3.69GiB   7.19%     68MB / 100MB      455kB / 39MB     149",
        "",
        "Pico máx. registrado na janela 540s–640s: medagenda-api-1 = 123,76% CPU (580s) | medagenda-mongo-1 = 137,17% CPU (540s)"
    ]
    colors = ["#38BDF8", "#94A3B8", "#E2E8F0", "#FCA5A5", "#FDE047", "#E2E8F0", "#86EFAC"]
    y = 0.70
    for ln, col in zip(lines, colors):
        ax.text(0.03, y, ln, ha="left", va="center", fontsize=8.3, color=col, family="DejaVu Sans Mono", fontweight="bold" if "medagenda-api" in ln or "medagenda-mongo" in ln else "normal")
        y -= 0.105

    p = os.path.join(IMG_DIR, "docker_stats_pico.png")
    plt.savefig(p, dpi=200, bbox_inches="tight", facecolor="#0F172A")
    plt.close()
    print("Saved:", p)

def make_jmeter_tree_img():
    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=200)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    fig.patch.set_facecolor("white")

    # Outer window
    ax.add_patch(FancyBboxPatch((0.01, 0.02), 0.98, 0.95, boxstyle="round,pad=0.005", facecolor="#F8FAFC", edgecolor="#94A3B8", lw=1.2))
    ax.add_patch(FancyBboxPatch((0.01, 0.90), 0.98, 0.07, boxstyle="round,pad=0.002", facecolor="#1E3A8A", edgecolor="none"))
    ax.text(0.03, 0.935, "Apache JMeter 5.6.3 — jmeter/carga.jmx (English)", ha="left", va="center", fontsize=9.5, fontweight="bold", color="white")
    ax.text(0.97, 0.935, "Test Plan · RNF03", ha="right", va="center", fontsize=9, color="#BFDBFE")

    # Left tree panel
    ax.add_patch(FancyBboxPatch((0.03, 0.05), 0.48, 0.82, boxstyle="round,pad=0.005", facecolor="white", edgecolor="#CBD5E1", lw=1))
    tree = [
        (0, "MedAgenda - Teste de Carga (RNF03)", "Test Plan", "#1E3A8A"),
        (1, "CSV Data Set Config - usuarios.csv", "Config", "#475569"),
        (1, "HTTP Request Defaults", "Config", "#475569"),
        (1, "HTTP Header Manager", "Config", "#475569"),
        (1, "Usuários da clínica", "50 users · 300s", "#0F5F73"),
        (2, "Login (uma vez por usuário)", "Once Only", "#7C3AED"),
        (3, "01 Login", "POST /api/auth/login", "#0284C7"),
        (4, "Pegar o token", "JSON: $.token", "#D97706"),
        (2, "02 Painel inicial", "GET /api/dashboard", "#0284C7"),
        (2, "03 Notificações não lidas", "GET /api/notificacoes/contagem", "#0284C7"),
        (2, "04 Médicos ativos", "GET /api/medicos", "#0284C7"),
        (3, "Pegar um médico ao acaso", "JSON: $[*]._id", "#D97706"),
        (2, "05 Horários livres (RNF03)", "GET /api/medicos/${medicoId}/horarios", "#059669"),
        (2, "06 Agenda do dia (RNF03)", "GET /api/consultas", "#059669"),
        (2, "Pausa do usuário (1 a 3 s)", "Uniform Random Timer", "#475569"),
        (2, "Status deve ser 200", "Response Assertion", "#DC2626"),
        (1, "View Results Tree", "Disabled (non-GUI)", "#94A3B8"),
        (1, "Aggregate Report", "Disabled (non-GUI)", "#94A3B8"),
    ]
    y = 0.835
    for lvl, name, tag, col in tree:
        x = 0.05 + lvl * 0.032
        ax.text(x, y, f"▪ {name}", ha="left", va="center", fontsize=7.8, fontweight="bold" if lvl <= 1 or "RNF03" in name else "normal", color=col)
        ax.text(0.495, y, tag, ha="right", va="center", fontsize=7.0, color="#64748B", style="italic")
        y -= 0.043

    # Right details panel
    ax.add_patch(FancyBboxPatch((0.53, 0.05), 0.44, 0.82, boxstyle="round,pad=0.005", facecolor="white", edgecolor="#CBD5E1", lw=1))
    ax.text(0.55, 0.83, "User Defined Variables & Thread Group", ha="left", va="center", fontsize=9.5, fontweight="bold", color="#0F2C4C")

    kv = [
        ("HOST / PORTA", "localhost : 3000"),
        ("CSV Data Set", "usuarios.csv (8 contas, UTF-8, Recycle=True)"),
        ("Timeouts", "Connect: 5000 ms | Response: 30000 ms"),
        ("Header Auth", "Authorization: Bearer ${token}"),
        ("Thread Group", "50 threads | Ramp-up: 60 s | Duration: 300 s"),
        ("Loop / Scheduler", "Infinite | Same user=True | Delay=0 s"),
        ("Think Time", "Constant 1000 ms + Random 2000 ms (1–3 s)"),
        ("Response Assertion", "Response Code Equals 200"),
        ("Stress (stress.jmx)", "6 Thread Groups: 50→100→200→400→600→800 + recup."),
    ]
    y = 0.75
    for k, v in kv:
        ax.add_patch(FancyBboxPatch((0.55, y-0.025), 0.40, 0.055, boxstyle="round,pad=0.003", facecolor="#F1F5F9", edgecolor="#E2E8F0", lw=0.8))
        ax.text(0.56, y+0.008, k, ha="left", va="center", fontsize=7.4, fontweight="bold", color="#1E3A8A")
        ax.text(0.56, y-0.012, v, ha="left", va="center", fontsize=7.3, color="#334155")
        y -= 0.072

    ax.text(0.75, 0.085, "Modo non-GUI (-n -t ... -l ... -e -o ... -J...granularity=5000/10000)",
            ha="center", va="center", fontsize=7.2, color="#0F5F73", fontweight="bold")

    p = os.path.join(IMG_DIR, "jmeter_arvore_plano.png")
    plt.tight_layout(); plt.savefig(p, dpi=200, bbox_inches="tight"); plt.close()
    print("Saved:", p)

if __name__ == "__main__":
    make_docker_stats_img()
    make_jmeter_tree_img()
