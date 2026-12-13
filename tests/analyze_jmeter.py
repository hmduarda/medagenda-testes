import csv
import json
import os
import math
import matplotlib.pyplot as plt
import matplotlib.patches as patches

MED = r"C:\Users\Eduar\.gemini\antigravity\scratch\medagenda\medagenda"
STRESS_JTL = os.path.join(MED, "jmeter", "resultados", "stress.jtl")
CARGA_STATS = os.path.join(MED, "jmeter", "relatorios", "carga", "statistics.json")
DOCKER_LOG = os.path.join(MED, "jmeter", "resultados", "docker_stats_stress.txt")
IMG_DIR = os.path.join(MED, "entregavel", "imagens")
OUT_JSON = os.path.join(MED, "tests", "jmeter_summary.json")

def pct(arr, p):
    if not arr:
        return 0.0
    s = sorted(arr)
    k = (len(s) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return float(s[int(k)])
    return s[f] + (s[c] - s[f]) * (k - f)

rows = []
with open(STRESS_JTL, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for r in reader:
        rows.append({
            "ts": int(r["timeStamp"]),
            "elapsed": int(r["elapsed"]),
            "label": r["label"],
            "code": r["responseCode"],
            "msg": r["responseMessage"],
            "success": r["success"] == "true",
            "fail": r["failureMessage"],
            "threads": int(r["allThreads"]),
        })

t0 = min(r["ts"] for r in rows)

windows = [
    ("Degrau 1", 50, 0, 120),
    ("Degrau 2", 100, 120, 240),
    ("Degrau 3", 200, 240, 360),
    ("Degrau 4", 400, 360, 480),
    ("Degrau 5", 600, 480, 600),
    ("Degrau 6", 800, 600, 720),
    ("Recuperação (total 12–15 min)", 50, 720, 910),
    ("Recuperação (estabilizada 12:30–15 min)", 50, 750, 910),
]

degraus_summary = []
for name, users, s_ini, s_fim in windows:
    sub = [r for r in rows if s_ini <= (r["ts"] - t0) / 1000.0 < s_fim]
    dur = (s_fim - s_ini)
    h_livres = [r["elapsed"] for r in sub if "05 Hor" in r["label"]]
    a_dia = [r["elapsed"] for r in sub if "06 Agenda" in r["label"]]
    errs = [r for r in sub if not r["success"]]
    err_pct = (len(errs) / len(sub) * 100.0) if sub else 0.0
    vazao = len(sub) / dur if dur else 0.0
    p95_h = pct(h_livres, 95)
    p95_a = pct(a_dia, 95)
    atende = (max(p95_h, p95_a) < 800.0) and (err_pct < 1.0)
    err_types = {}
    for e in errs:
        key = f"{e['label']} ({e['code']}: {e['msg'][:40]})"
        err_types[key] = err_types.get(key, 0) + 1
    degraus_summary.append({
        "degrau": name,
        "usuarios": users,
        "amostras": len(sub),
        "p95_horarios": round(p95_h, 1),
        "avg_horarios": round(sum(h_livres)/len(h_livres), 1) if h_livres else 0,
        "p95_agenda": round(p95_a, 1),
        "avg_agenda": round(sum(a_dia)/len(a_dia), 1) if a_dia else 0,
        "erros_qtd": len(errs),
        "erros_pct": round(err_pct, 2),
        "vazao": round(vazao, 2),
        "rnf03": "Atende" if atende else "Não atende",
        "top_erros": sorted(err_types.items(), key=lambda x: -x[1])[:5]
    })

print(json.dumps(degraus_summary, indent=2, ensure_ascii=False))

# Error breakdown overall
all_errs = [r for r in rows if not r["success"]]
err_by_label = {}
err_by_msg = {}
for e in all_errs:
    err_by_label[e["label"]] = err_by_label.get(e["label"], 0) + 1
    k = f"{e['code']} | {e['msg'][:80]}"
    err_by_msg[k] = err_by_msg.get(k, 0) + 1

with open(CARGA_STATS, "r", encoding="utf-8") as f:
    carga_stats = json.load(f)

summary = {
    "carga_stats": carga_stats,
    "stress_total_samples": len(rows),
    "stress_total_errors": len(all_errs),
    "stress_degraus": degraus_summary,
    "stress_err_by_label": err_by_label,
    "stress_err_by_msg": err_by_msg,
}
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)

# Plot capacity x rupture graph (first 6 degraus)
d6 = degraus_summary[:6]
labels = [str(d["usuarios"]) for d in d6]
p95_h_vals = [max(d["p95_horarios"], 1) for d in d6]
p95_a_vals = [max(d["p95_agenda"], 1) for d in d6]
err_vals = [d["erros_pct"] for d in d6]

fig, ax1 = plt.subplots(figsize=(9.5, 4.6), dpi=200)
fig.patch.set_facecolor("white")
x = range(len(labels))

ax2 = ax1.twinx()
bars = ax2.bar(x, err_vals, width=0.35, color="#FDBA74", alpha=0.75, label="Erros (%)")
ax2.set_ylabel("Erros (%)", color="#C2410C", fontsize=9.5)
ax2.set_ylim(0, max(20, max(err_vals) * 1.4))
ax2.tick_params(axis="y", labelcolor="#C2410C")

ax1.plot(x, p95_h_vals, marker="o", linewidth=2.2, color="#1D4ED8", label="p95 Horários livres (ms)")
ax1.plot(x, p95_a_vals, marker="s", linewidth=2.0, linestyle="-.", color="#059669", label="p95 Agenda do dia (ms)")
ax1.axhline(800, color="#DC2626", linestyle="--", linewidth=1.3, label="Limite RNF03 (800 ms)")
ax1.axhline(5000, color="#7F1D1D", linestyle=":", linewidth=1.3, label="Critério ruptura p95 (5.000 ms)")
ax1.set_yscale("log")
ax1.set_ylim(5, max(max(p95_h_vals), max(p95_a_vals), 8000) * 1.8)
ax1.set_xticks(list(x))
ax1.set_xticklabels([f"{l} u" for l in labels])
ax1.set_xlabel("Usuários simultâneos (degrau)")
ax1.set_ylabel("p95 (ms, escala log)", color="#1E3A8A", fontsize=9.5)
ax1.grid(True, which="both", linestyle=":", alpha=0.45)

for xi, (yh, err) in enumerate(zip(p95_h_vals, err_vals)):
    ax1.annotate(f"{int(round(yh))} ms", (xi, yh), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8, fontweight="bold", color="#1E3A8A")
    if err > 0:
        ax2.annotate(f"{err:.1f}%", (xi, err), textcoords="offset points", xytext=(0, 3), ha="center", fontsize=7.5, fontweight="bold", color="#9A3412")

ax1.set_title("MedAgenda — Capacidade, Saturação e Ponto de Ruptura (Dados Reais do stress.jtl)", fontsize=11, fontweight="bold", color="#0F2C4C")
h1, l1 = ax1.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.8, frameon=True, facecolor="white")

plt.tight_layout()
plt.savefig(os.path.join(IMG_DIR, "grafico_capacidade_ruptura.png"), dpi=200)
plt.close()
print("Saved grafico_capacidade_ruptura.png")
