"""Komandinės eilutės demonstracija.

  python code/explain.py "P0301"
  python code/explain.py "E90 trūkčioja, 3 cilindras nedirba"
  python code/explain.py --scenario "E90 335i N54: kuro slėgis"
"""
import argparse
import json
from pathlib import Path

from generator import compose
from obd_sim import SCENARIOS, ObdReader
from retrievers import HybridRetriever, load_kb

ROOT = Path(__file__).resolve().parent.parent


def load_model() -> HybridRetriever:
    tuned = json.loads((ROOT / "data" / "results.json").read_text(encoding="utf-8"))["tuned"]["proposed"]
    return HybridRetriever(load_kb(), tuned["w"], tuned["tau"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", nargs="?")
    ap.add_argument("--scenario", choices=list(SCENARIOS))
    a = ap.parse_args()
    if bool(a.query) == bool(a.scenario):
        ap.error("nurodykite arba užklausą, arba --scenario")
    model = load_model()
    if a.scenario:
        data = ObdReader(SCENARIOS[a.scenario]).read()
        codes = data["sae"] + data["bmw"]
        print(f"Nuskaityta: {', '.join(codes)} | aušinimo skystis {data['coolant_c']} °C, "
              f"{data['rpm']} aps./min\n")
        query = " ".join(codes)
        print(compose(model.kb, model.search(query), codes))
    else:
        r = model.search(a.query)
        print(compose(model.kb, r))
        if r.reason == "text" and not r.abstain:
            print("\nKodėl šis rezultatas (žodžių indėlis į panašumą):",
                  ", ".join(f"{w} ({s:.3f})" for w, s in model.explain(a.query, r.ranking[0])))


if __name__ == "__main__":
    main()
