"""Paieškos (retrieval) modeliai.

Baseline: žodžių TF-IDF + kosinusinis panašumas be jokio normalizavimo.
Proposed: hibridinė paieška
  1) DTC kodo išskyrimas ir tikslus atitikmuo (įskaitant BMW <-> SAE sinonimus),
  2) BM25 per lietuviškai sustemintus žodžius,
  3) simbolių n-gramų TF-IDF (atsparus rašybos klaidoms ir diakritikams),
  4) 2 ir 3 sujungiami RRF (reciprocal rank fusion),
  5) atsisakymas atsakyti, kai pasitikėjimas per mažas arba kodo nėra bazėje.
"""
import json
import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from text_norm import extract_codes, normalize, tokens

ROOT = Path(__file__).resolve().parent.parent


def load_kb() -> list[dict]:
    return json.loads((ROOT / "kb" / "dtc_kb.json").read_text(encoding="utf-8"))


LANGS = ("lt", "en", "ru")


def doc_text(e: dict, lang: str) -> str:
    t = e["i18n"][lang]
    return " ".join([e["code"], *e["aliases"], t["title"], t["description"],
                     *t["symptoms"], *t["causes"], e["system"] if lang == "lt" else ""])


def text_ids(kb: list[dict]) -> list[int]:
    """Laisvo teksto paieška vyksta tik po aprašytus įrašus; SAE lygio įrašai
    turi tik pavadinimą ir randami tik pagal kodą."""
    return [i for i, e in enumerate(kb) if e["tier"] != "sae"]


@dataclass
class Result:
    ranking: list[int]          # žinių bazės indeksai, geriausias pirmas
    confidence: float           # 0..1
    abstain: bool
    reason: str                 # "code", "text", "unknown_code", "low_confidence"
    unknown_codes: list[str]
    matched: list[int]          # įrašai, rasti tiesiogiai pagal kodą


class BaselineTfidf:
    name = "Baseline: žodžių TF-IDF"

    def __init__(self, kb, tau=0.0):
        self.kb = kb
        self.tau = tau
        self.ids = text_ids(kb)
        self.vec = TfidfVectorizer()
        self.X = self.vec.fit_transform([" ".join(doc_text(kb[i], l) for l in LANGS) for i in self.ids])

    def scores(self, query: str) -> np.ndarray:
        return linear_kernel(self.vec.transform([query]), self.X).ravel()

    def search(self, query: str) -> Result:
        s = self.scores(query)
        order = [self.ids[j] for j in np.argsort(-s, kind="stable")]
        conf = float(s.max())
        abstain = bool(conf < self.tau)
        return Result(order, conf, abstain, "low_confidence" if abstain else "text", [], [])


class BM25:
    def __init__(self, docs: list[list[str]], k1=1.5, b=0.75):
        self.docs = docs
        self.k1, self.b = k1, b
        self.avgdl = sum(map(len, docs)) / len(docs)
        df = Counter(t for d in docs for t in set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.tf = [Counter(d) for d in docs]

    def term_scores(self, q: list[str], i: int) -> dict[str, float]:
        tf, dl = self.tf[i], len(self.docs[i])
        out = {}
        for t in set(q):
            if t in tf:
                f = tf[t]
                out[t] = self.idf[t] * f * (self.k1 + 1) / (
                    f + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
        return out

    def scores(self, q: list[str]) -> np.ndarray:
        return np.array([sum(self.term_scores(q, i).values()) for i in range(len(self.docs))])


class HybridRetriever:
    name = "Proposed: kodas + BM25 + simbolių n-gramos (RRF)"

    def __init__(self, kb, w_bm25=0.5, tau=0.15, rrf_k=60, use_codes=True):
        self.kb = kb
        self.use_codes = use_codes
        self.w, self.tau, self.k = w_bm25, tau, rrf_k
        self.code_index: dict[str, list[int]] = {}
        for i, e in enumerate(kb):
            self.code_index.setdefault(e["code"], []).insert(0, i)
            for a in e["aliases"]:
                self.code_index.setdefault(a, []).append(i)
        self.known = set(self.code_index)
        self.ids = text_ids(kb)
        texts = {l: [doc_text(kb[i], l) for i in self.ids] for l in LANGS}
        self.bm25 = BM25([tokens(" ".join(t)) for t in zip(*texts.values())])
        # Kiekviena kalba turi atskirą dokumentų matricą: užklausa lyginama su
        # kiekvienos kalbos tekstu ir imamas didžiausias panašumas.
        self.char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                                    sublinear_tf=True, preprocessor=normalize)
        self.char.fit([t for l in LANGS for t in texts[l]])
        self.C = {l: self.char.transform(texts[l]) for l in LANGS}

    def _text_rank(self, query: str):
        qv = self.char.transform([query])
        c = np.max([linear_kernel(qv, self.C[l]).ravel() for l in LANGS], axis=0)
        rc = np.empty(len(c), int); rc[np.argsort(-c, kind="stable")] = np.arange(len(c))
        fused = (1 - self.w) / (self.k + rc)
        if self.w > 0:
            b = self.bm25.scores(tokens(query))
            rb = np.empty(len(b), int); rb[np.argsort(-b, kind="stable")] = np.arange(len(b))
            fused = fused + self.w / (self.k + rb)
        best = np.argsort(-fused, kind="stable")
        return [self.ids[j] for j in best], float(c[best[0]])

    def search(self, query: str) -> Result:
        known, unknown = extract_codes(query, self.known) if self.use_codes else ([], [])
        if known:
            first = []
            for code in known:
                for i in self.code_index[code]:
                    if i not in first:
                        first.append(i)
            text_order, _ = self._text_rank(query)
            return Result(first + [i for i in text_order if i not in first],
                          1.0, False, "code", unknown, first)
        if unknown:
            text_order, conf = self._text_rank(query)
            return Result(text_order, conf, True, "unknown_code", unknown, [])
        order, conf = self._text_rank(query)
        abstain = bool(conf < self.tau)
        return Result(order, conf, abstain, "low_confidence" if abstain else "text", [], [])

    def explain(self, query: str, i: int, top=6) -> list[tuple[str, float]]:
        """XAI: kurie užklausos žodžiai labiausiai lėmė panašumą su įrašu i.

        Kosinusinis panašumas yra n-gramų svorių sandaugų suma; kiekvieno
        žodžio indėlis yra jame esančių n-gramų sandaugų suma.
        """
        qv = self.char.transform([query])
        j = self.ids.index(i)
        lang = max(LANGS, key=lambda l: linear_kernel(qv, self.C[l][j]).item())
        prod = qv.multiply(self.C[lang][j]).tocoo()
        vocab = self.char.get_feature_names_out()
        contrib = {vocab[j]: v for j, v in zip(prod.col, prod.data)}
        words = {}
        for w in set(normalize(query).split()):
            w = w.strip(".,?!:;-")
            score = sum(v for g, v in contrib.items() if g.strip() in w and len(g.strip()) >= 3)
            if score > 0:
                words[w] = float(score)
        return sorted(words.items(), key=lambda x: -x[1])[:top]
