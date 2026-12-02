"""Ataskaitos paveikslai iš kb/dtc_kb.json, data/queries_test.json ir data/results.json."""
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True,
                     "savefig.dpi": 200, "savefig.bbox": "tight"})

kb = json.loads((ROOT / "kb" / "dtc_kb.json").read_text(encoding="utf-8"))
test = json.loads((ROOT / "data" / "queries_test.json").read_text(encoding="utf-8"))
res = json.loads((ROOT / "data" / "results.json").read_text(encoding="utf-8"))

TYPE_LT = {"code_exact": "Tikslus kodas", "code_noisy": "Kodas su klaidomis",
           "code_context": "Kodas sakinyje", "symptom": "Tik simptomai",
           "ood_code": "Nežinomas kodas", "ood_offtopic": "Ne į temą"}


def fig_architecture():
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.set_xlim(0, 10); ax.set_ylim(0, 3.6); ax.axis("off"); ax.grid(False)
    boxes = [
        (0.1, 2.3, "Imituotas BMW\n+ ELM327\n(03, KWP 0x18, UDS 0x19)"),
        (0.1, 0.5, "Vartotojo tekstas\n(kodas arba simptomai)"),
        (2.6, 1.4, "Kodų išskyrimas\nir normalizavimas\n(PO301 → P0301)"),
        (5.0, 2.3, "Tikslus atitikmuo\nžinių bazėje\n(+ BMW ⇄ SAE sinonimai)"),
        (5.0, 0.5, "Simbolių n-gramų\nTF-IDF paieška\n(3–5 ženklai)"),
        (7.5, 1.4, "Atsisakymo patikra\n(τ) ir atsakymo\nsudarymas LT / EN / RU"),
    ]
    for x, y, t in boxes:
        ax.add_patch(FancyBboxPatch((x, y), 2.1, 0.95, boxstyle="round,pad=0.04,rounding_size=0.08",
                                    fc="#cce3fd", ec=BLUE, lw=1.2))
        ax.text(x + 1.05, y + 0.475, t, ha="center", va="center", fontsize=8.6, color=INK)
    arrows = [((2.2, 2.75), (2.6, 2.0)), ((2.2, 0.95), (2.6, 1.7)), ((4.7, 2.1), (5.0, 2.7)),
              ((4.7, 1.7), (5.0, 1.0)), ((7.1, 2.7), (7.5, 2.1)), ((7.1, 1.0), (7.5, 1.7))]
    for a, b in arrows:
        ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.2))
    ax.text(6.05, 1.75, "kodas rastas", fontsize=7.5, color=INK2, ha="center")
    ax.text(6.05, 0.2, "kodo nėra", fontsize=7.5, color=INK2, ha="center")
    ax.text(8.55, 1.05, f"žinių bazė: {len(kb)} įrašų", fontsize=7.5, color=INK2, ha="center")
    fig.savefig(FIG / "fig1_architektura.png"); plt.close(fig)


def fig_kb():
    tiers = [("bmw", "Patikrinti įrašai", BLUE), ("n55", "BMW N55 testavimo planas", ORANGE),
             ("sae", "Tik SAE pavadinimas", AQUA)]
    systems = sorted({e["system"] for e in kb}, key=lambda s: -sum(e["system"] == s for e in kb))
    fig, ax = plt.subplots(figsize=(8, 3.8))
    y = np.arange(len(systems))[::-1]
    left = np.zeros(len(systems))
    for tier, label, color in tiers:
        n = np.array([sum(e["system"] == s and e["tier"] == tier for e in kb) for s in systems])
        ax.barh(y, n, left=left, color=color, height=0.6, label=label, edgecolor="white", linewidth=2)
        left += n
    for yi, total in zip(y, left):
        ax.text(total + 4, yi, str(int(total)), va="center", color=INK, fontsize=9)
    ax.set_yticks(y, systems); ax.set_xlabel("Įrašų skaičius"); ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, loc="lower right")
    fig.savefig(FIG / "fig2_ziniu_baze.png"); plt.close(fig)


def fig_queries():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.6))
    c = Counter(q["type"] for q in test)
    names = list(TYPE_LT)
    a1.bar([TYPE_LT[n] for n in names], [c[n] for n in names], color=BLUE, width=0.6)
    for i, n in enumerate(names):
        a1.text(i, c[n] + 3, str(c[n]), ha="center", fontsize=9, color=INK)
    a1.set_ylabel("Užklausų skaičius"); a1.tick_params(axis="x", rotation=30)
    a1.set_title("Test rinkinio sudėtis", fontsize=10, color=INK); a1.grid(axis="x", visible=False)
    lens = [len(q["query"].split()) for q in test]
    a2.hist(lens, bins=range(1, max(lens) + 2), color=BLUE, edgecolor="white", linewidth=1)
    a2.set_xlabel("Užklausos ilgis, žodžiai"); a2.set_ylabel("Užklausų skaičius")
    a2.set_title("Užklausų ilgio pasiskirstymas", fontsize=10, color=INK)
    fig.tight_layout(); fig.savefig(FIG / "fig3_uzklausos.png"); plt.close(fig)


def fig_comparison():
    names = list(TYPE_LT)
    val = lambda m, t: m[t]["abstain_rate"] if t.startswith("ood") else m[t]["accuracy"]
    b = [val(res["baseline"], t) for t in names]
    p = [val(res["proposed"], t) for t in names]
    x = np.arange(len(names)); w = 0.36
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.bar(x - w / 2 - 0.01, b, w, color=ORANGE, label="Baseline: žodžių TF-IDF")
    ax.bar(x + w / 2 + 0.01, p, w, color=BLUE, label="Proposed: hibridinė paieška")
    for xi, v in zip(x, b):
        ax.text(xi - w / 2, v + 0.015, f"{v:.0%}", ha="center", fontsize=8, color=INK)
    for xi, v in zip(x, p):
        ax.text(xi + w / 2, v + 0.015, f"{v:.0%}", ha="center", fontsize=8, color=INK)
    ax.set_xticks(x, [TYPE_LT[n] for n in names]); ax.set_ylim(0, 1.12)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_ylabel("Teisingi atsakymai")
    ax.axvline(3.5, color=INK2, lw=0.8, ls="--")
    ax.text(1.5, 1.07, "žinių bazėje esantys gedimai", ha="center", fontsize=8.5, color=INK2)
    ax.text(4.5, 1.07, "turi atsisakyti", ha="center", fontsize=8.5, color=INK2)
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2)
    fig.savefig(FIG / "fig4_palyginimas.png"); plt.close(fig)


def fig_confusion():
    short = {"Uždegimas ir kaitinimas": "Uždegimas", "Kuro sistema ir mišinys": "Kuras",
             "Oro tiekimas ir pripūtimas": "Oras/turbo", "Skirstymo velenai ir VANOS": "VANOS",
             "Išmetimas ir emisijos": "Išmetimas", "Aušinimas": "Aušinimas",
             "Elektra, valdymo blokai ir ryšys": "Elektra", "Transmisija ir važiuoklė": "Važiuoklė",
             "Atsisakyta atsakyti": "Atsisakyta"}
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2))
    for ax, name, title in zip(axes, ["baseline", "proposed"], ["Baseline", "Proposed"]):
        c = res[f"confusion_{name}"]
        m = np.array(c["matrix"], float)
        rows = m[:-1]
        norm = rows / rows.sum(1, keepdims=True)
        ax.imshow(norm, cmap="Blues", vmin=0, vmax=1, aspect="auto")
        ax.grid(False)
        labels = [short[l] for l in c["labels"]]
        ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
        ax.set_yticks(range(len(labels) - 1), labels[:-1])
        for i in range(norm.shape[0]):
            for j in range(norm.shape[1]):
                if rows[i, j]:
                    ax.text(j, i, int(rows[i, j]), ha="center", va="center", fontsize=8,
                            color="white" if norm[i, j] > 0.5 else INK)
        ax.set_xlabel("Prognozuota sistema"); ax.set_ylabel("Tikroji sistema")
        f1 = res[name]["symptom_macro_f1_system"]
        ax.set_title(f"{title} (macro F1 = {f1:.2f})", fontsize=10, color=INK)
    fig.tight_layout(); fig.savefig(FIG / "fig5_konfuzijos_matrica.png"); plt.close(fig)


def fig_tuning():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.6))
    gb = res["tuning_grid_baseline"]
    gp = [g for g in res["tuning_grid_proposed"] if g["w"] == res["tuned"]["proposed"]["w"]]
    a1.plot([g["tau"] for g in gb], [g["acc"] for g in gb], color=ORANGE, lw=2, label="Baseline")
    a1.plot([g["tau"] for g in gp], [g["acc"] for g in gp], color=BLUE, lw=2, label="Proposed")
    for name, col in [("baseline", ORANGE), ("proposed", BLUE)]:
        t = res["tuned"][name]
        a1.plot(t["tau"], t["acc"], "o", color=col, ms=8, mec="white", mew=2)
    a1.set_xlabel("Atsisakymo slenkstis τ"); a1.set_ylabel("Tikslumas (dev)")
    a1.set_title("Slenksčio derinimas dev rinkinyje", fontsize=10, color=INK)
    a1.legend(frameon=False)
    ws = sorted({g["w"] for g in res["tuning_grid_proposed"]})
    best = [max(g["acc"] for g in res["tuning_grid_proposed"] if g["w"] == w) for w in ws]
    a2.plot(ws, best, color=BLUE, lw=2, marker="o", ms=6, mec="white", mew=1.5)
    a2.set_xlabel("BM25 svoris RRF sujungime (w)"); a2.set_ylabel("Geriausias tikslumas (dev)")
    a2.set_title("BM25 indėlis: kuo didesnis w, tuo blogiau", fontsize=10, color=INK)
    fig.tight_layout(); fig.savefig(FIG / "fig6_derinimas.png"); plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    for f in [fig_architecture, fig_kb, fig_queries, fig_comparison, fig_confusion, fig_tuning]:
        f()
    print("paveikslai:", sorted(p.name for p in FIG.glob("*.png")))
