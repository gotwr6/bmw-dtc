"""Eksperimentai: Baseline vs Proposed.

1. Hiperparametrai (RRF svoris w ir atsisakymo slenkstis tau) derinami tik
   dev rinkinyje.
2. Galutiniai rezultatai skaičiuojami test rinkinyje.
3. Abliacija: po vieną išjungiamas kiekvienas Proposed komponentas.
"""
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score

from retrievers import BaselineTfidf, HybridRetriever, load_kb

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
IN_KB = ["code_exact", "code_noisy", "code_context", "symptom"]
OOD = ["ood_code", "ood_offtopic"]
ABST = "Atsisakyta atsakyti"


def load(split):
    return json.loads((DATA / f"queries_{split}.json").read_text(encoding="utf-8"))


def run(model, queries, kb):
    rows = []
    for q in queries:
        r = model.search(q["query"])
        codes = [kb[i]["code"] for i in r.ranking]
        rank = next((k + 1 for k, c in enumerate(codes) if c in q["target"]), None)
        rows.append(dict(q, top=codes[:3], rank=rank, abstain=r.abstain,
                         conf=r.confidence, reason=r.reason,
                         pred_system=ABST if r.abstain else kb[r.ranking[0]]["system"]))
    return rows


def metrics(rows):
    out = {}
    for t in IN_KB + OOD + ["ALL_IN_KB", "ALL"]:
        if t == "ALL_IN_KB":
            sub = [r for r in rows if r["type"] in IN_KB]
        elif t == "ALL":
            sub = rows
        else:
            sub = [r for r in rows if r["type"] == t]
        if t in OOD:
            out[t] = dict(n=len(sub), abstain_rate=np.mean([r["abstain"] for r in sub]))
            continue
        correct = [(r["type"] in OOD and r["abstain"]) or
                   (r["type"] in IN_KB and not r["abstain"] and r["rank"] == 1) for r in sub]
        m = dict(n=len(sub), accuracy=float(np.mean(correct)))
        inkb = [r for r in sub if r["type"] in IN_KB]
        if inkb:
            m["top1"] = float(np.mean([r["rank"] == 1 for r in inkb]))
            m["recall3"] = float(np.mean([r["rank"] is not None and r["rank"] <= 3 for r in inkb]))
            m["mrr"] = float(np.mean([1 / r["rank"] if r["rank"] else 0 for r in inkb]))
            m["false_abstain"] = float(np.mean([r["abstain"] for r in inkb]))
        out[t] = m
    sym = [r for r in rows if r["type"] == "symptom"]
    out["symptom_macro_f1_system"] = float(f1_score(
        [r["system"] for r in sym], [r["pred_system"] for r in sym],
        average="macro", labels=sorted({r["system"] for r in sym})))
    return out


def tune(make, kb, dev, ws, taus):
    best, grid = None, []
    for w in ws:
        rows = run(make(w, 0.0), dev, kb)
        for tau in taus:
            acc = np.mean([
                (r["type"] in OOD and r["conf"] < tau and r["reason"] != "code") or
                (r["type"] in OOD and r["reason"] == "unknown_code") or
                (r["type"] in IN_KB and r["reason"] != "unknown_code" and
                 (r["reason"] == "code" or r["conf"] >= tau) and r["rank"] == 1)
                for r in rows])
            grid.append(dict(w=w, tau=tau, acc=float(acc)))
            if best is None or acc > best["acc"]:
                best = dict(w=w, tau=tau, acc=float(acc))
    return best, grid


def main():
    kb = load_kb()
    dev, test = load("dev"), load("test")
    taus = [round(float(t), 3) for t in np.arange(0.0, 0.41, 0.01)]

    b_best, b_grid = tune(lambda w, t: BaselineTfidf(kb, t), kb, dev, [None], taus)
    p_best, p_grid = tune(lambda w, t: HybridRetriever(kb, w, t), kb, dev,
                          [round(float(w), 1) for w in np.arange(0, 1.01, 0.1)], taus)
    print("baseline dev", b_best, "\nproposed dev", p_best)

    base = BaselineTfidf(kb, b_best["tau"])
    prop = HybridRetriever(kb, p_best["w"], p_best["tau"])
    rows_b, rows_p = run(base, test, kb), run(prop, test, kb)
    res = {"baseline": metrics(rows_b), "proposed": metrics(rows_p),
           "tuned": {"baseline": b_best, "proposed": p_best},
           "kb_size": len(kb), "n_test": len(test), "n_dev": len(dev),
           "test_types": dict(Counter(q["type"] for q in test))}

    abl = {
        "Proposed (visi komponentai)": prop,
        "be kodo išskyrimo": HybridRetriever(kb, p_best["w"], p_best["tau"], use_codes=False),
        "BM25 vietoj simbolių n-gramų": HybridRetriever(kb, 1.0, p_best["tau"]),
        "+ BM25 per RRF (w = 0,5)": HybridRetriever(kb, 0.5, p_best["tau"]),
        "be atsisakymo (tau = 0)": HybridRetriever(kb, p_best["w"], 0.0),
    }
    res["ablation"] = {}
    for name, m in abl.items():
        mm = metrics(run(m, test, kb))
        res["ablation"][name] = dict(accuracy=mm["ALL"]["accuracy"],
                                     symptom_top1=mm["symptom"]["top1"],
                                     code_noisy_top1=mm["code_noisy"]["top1"],
                                     ood_abstain=(mm["ood_code"]["abstain_rate"] * 40 +
                                                  mm["ood_offtopic"]["abstain_rate"] * 20) / 60)

    labels = sorted({r["system"] for r in rows_p if r["type"] == "symptom"}) + [ABST]
    for name, rows in [("baseline", rows_b), ("proposed", rows_p)]:
        sym = [r for r in rows if r["type"] == "symptom"]
        cm = confusion_matrix([r["system"] for r in sym], [r["pred_system"] for r in sym],
                              labels=labels)
        res[f"confusion_{name}"] = dict(labels=labels, matrix=cm.tolist())

    res["tuning_grid_proposed"] = p_grid
    res["tuning_grid_baseline"] = b_grid
    (DATA / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float),
                                       encoding="utf-8")
    rows_pd = run(prop, dev, kb)
    fails_dev = [dict(query=r["query"], type=r["type"], target=r["target"][:4], top=r["top"],
                      abstain=r["abstain"], conf=round(r["conf"], 3))
                 for r in rows_pd if (r["type"] in IN_KB and (r["abstain"] or r["rank"] != 1))
                 or (r["type"] in OOD and not r["abstain"])]
    (DATA / "failures_dev.json").write_text(json.dumps(fails_dev, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
    fails = [dict(query=r["query"], type=r["type"], target=r["target"][:4], top=r["top"],
                  abstain=r["abstain"], conf=round(r["conf"], 3))
             for r in rows_p if (r["type"] in IN_KB and (r["abstain"] or r["rank"] != 1))
             or (r["type"] in OOD and not r["abstain"])]
    (DATA / "failures_proposed.json").write_text(json.dumps(fails, ensure_ascii=False, indent=1),
                                                 encoding="utf-8")
    for k in ["baseline", "proposed"]:
        print(k, json.dumps({t: res[k][t] for t in res[k]}, ensure_ascii=False, default=float))
    print(json.dumps(res["ablation"], ensure_ascii=False, indent=1))
    print("nesėkmių:", len(fails))


if __name__ == "__main__":
    main()
