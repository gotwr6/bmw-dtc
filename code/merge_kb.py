"""Sujungia žinių bazę iš trijų lygių ir prideda EN/RU vertimus.

  bmw  - rankomis aprašyti ir patikrinti įrašai (kb/base_kb.json, build_kb.py)
  n55  - BMW N55 MEVD17.2 DME testavimo plano eilutės (data/sources/n55_rows.json)
  sae  - tik bendras SAE J2012 pavadinimas (data/sources/sae_core.json), be
         priežasčių ir patarimų; randamas tik pagal kodą

Kiekvienas įrašas turi lietuviškus laukus viršuje (juos naudoja paieška ir
vertinimas) ir "i18n" su lt/en/ru tekstais vartotojo sąsajai.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code" / "sources"))
from sae_split import split as sae_split  # noqa: E402

I18N = ROOT / "i18n"
SRC = ROOT / "data" / "sources"
N55_ENGINE = "N55 (MEVD17.2)"
N55_SOURCE = "BMW MEVD17.2 testavimo planas"
N55_STD = "BMW gamintojo kodas (4 ženklų hex)"
SAE_STD = "SAE J2012 (bendras OBD-II kodas)"

# Kodai, kuriuos N55 planas aprašo taip pat kaip mūsų įrašai: N55 eilutė
# praleidžiama, o mūsų įrašui pridedamas šaltinis ir variklis.
SAME_MEANING = {"2C57", "2D5A", "2D5B", "2D60", "2D61", "2D9F", "2DA1"}

SYSTEMS = {
    "Uždegimas ir kaitinimas": ["Ignition and glow plugs", "Зажигание и накаливание"],
    "Kuro sistema ir mišinys": ["Fuel system and mixture", "Топливная система и смесь"],
    "Oro tiekimas ir pripūtimas": ["Air intake and boost", "Впуск и наддув"],
    "Skirstymo velenai ir VANOS": ["Camshafts and VANOS", "Распредвалы и VANOS"],
    "Išmetimas ir emisijos": ["Exhaust and emissions", "Выпуск и экология"],
    "Aušinimas": ["Cooling", "Охлаждение"],
    "Elektra, valdymo blokai ir ryšys": ["Electrics, control units and communication",
                                         "Электрика, блоки управления и связь"],
    "Transmisija ir važiuoklė": ["Transmission and chassis", "Трансмиссия и шасси"],
}
STANDARDS = {
    SAE_STD: ["SAE J2012 (generic OBD-II code)", "SAE J2012 (общий код OBD-II)"],
    "BMW gamintojo kodas (E serija, 4 ženklų hex)": ["BMW manufacturer code (E series, 4-digit hex)",
                                                      "Код BMW (серия E, 4 знака hex)"],
    "BMW gamintojo kodas (F/G serija, 6 ženklų hex)": ["BMW manufacturer code (F/G series, 6-digit hex)",
                                                        "Код BMW (серия F/G, 6 знаков hex)"],
    N55_STD: ["BMW manufacturer code (4-digit hex)", "Код BMW (4 знака hex)"],
}
ENGINES = {
    "visi benzininiai": ["all petrol", "все бензиновые"],
    "visi": ["all", "все"],
    "E serijos benzininiai": ["E-series petrol", "бензиновые серии E"],
    "F serija (pvz. F10, F25, F30)": ["F series (e.g. F10, F25, F30)", "серия F (напр. F10, F25, F30)"],
    "V8 ir V12 benzininiai (N62, N63)": ["V8 and V12 petrol (N62, N63)", "бензиновые V8 и V12 (N62, N63)"],
    "6 cilindrų su dviem katalizatoriais, V8": ["6-cylinder with two catalysts, V8",
                                               "6-цилиндровые с двумя катализаторами, V8"],
    "senesni benzininiai": ["older petrol", "старые бензиновые"],
    "visi su automatine dėže": ["all with automatic transmission", "все с АКПП"],
}
SOURCES = {
    "N54 kodų sąrašas (spoolstreet.com)": ["N54 code list (spoolstreet.com)", "список кодов N54 (spoolstreet.com)"],
    "BMW DME kodų sąrašas (revue-technique-auto.fr)": ["BMW DME code list (revue-technique-auto.fr)",
                                                       "список кодов BMW DME (revue-technique-auto.fr)"],
    "NHTSA PE08032 / BMW SI dėl HPFP": ["NHTSA PE08032 / BMW SI on the HPFP", "NHTSA PE08032 / BMW SI по ТНВД"],
    "bendruomenės šaltinis (bmwtuning.co), ne BMW SI": ["community source (bmwtuning.co), not a BMW SI",
                                                        "источник сообщества (bmwtuning.co), не BMW SI"],
    "SAE J2012-DA; e90post.com (MSV80 atitikmuo)": ["SAE J2012-DA; e90post.com (MSV80 equivalent)",
                                                    "SAE J2012-DA; e90post.com (аналог MSV80)"],
    N55_SOURCE: ["BMW MEVD17.2 test plan", "план проверки BMW MEVD17.2"],
}

# Sistemos priskyrimas N55 ir SAE įrašams pagal angliškus raktažodžius; eilės tvarka svarbi.
SYSTEM_RULES = [
    ("Skirstymo velenai ir VANOS", r"vanos|camshaft|crankshaft|timing reference|engine position"),
    ("Uždegimas ir kaitinimas", r"misfire|ignition|spark|coil|knock|glow"),
    ("Išmetimas ir emisijos", r"oxygen|o2 sensor|ho2s|lambda|catalyst|catalytic|evap|tank vent|purge|"
                              r"leak|dmtl|exhaust|secondary air|air system|egr|particulate"),
    ("Kuro sistema ir mišinys", r"fuel|injector|injection|rail|mixture|lean|rich|trim"),
    ("Oro tiekimas ir pripūtimas", r"throttle|air mass|air flow|mass air|intake|boost|charge|turbo|"
                                   r"wastegate|bypass|blow-off|ambient pressure|pedal|valvetronic|eccentric|manifold|barometric|idle"),
    ("Aušinimas", r"coolant|thermostat|fan|radiator|water pump|oil temp|over temp|cooling"),
    ("Transmisija ir važiuoklė", r"transmission|gear|shift|clutch|torque converter|wheel|vehicle speed|"
                                 r"dsc|brake|emf|cruise|traction|reverse|tcm|output shaft|input"),
]


def classify(text: str) -> str:
    t = text.lower()
    for system, pat in SYSTEM_RULES:
        if re.search(pat, t):
            return system
    return "Elektra, valdymo blokai ir ryšys"


def lang_block(lt, en, ru, keys=("title", "description", "symptoms", "causes", "actions", "note")):
    return {"lt": dict(zip(keys, lt)), "en": dict(zip(keys, en)), "ru": dict(zip(keys, ru))}


# ------------------------------------------------------------------ bmw lygis
def bmw_tier():
    kb = json.loads((ROOT / "kb" / "base_kb.json").read_text(encoding="utf-8"))
    tr = {**json.loads((I18N / "kb_1.json").read_text(encoding="utf-8")),
          **json.loads((I18N / "kb_2.json").read_text(encoding="utf-8"))}

    def t(s, k):
        return tr[s][k]

    for e in kb:
        e["tier"] = "bmw"
        e["note"] = ""
        e["i18n"] = {"lt": {f: e[f] for f in ("title", "description", "symptoms", "causes", "actions", "note")}}
        for k, lang in ((0, "en"), (1, "ru")):
            e["i18n"][lang] = {"title": t(e["title"], k), "description": t(e["description"], k),
                               "symptoms": [t(s, k) for s in e["symptoms"]],
                               "causes": [t(s, k) for s in e["causes"]],
                               "actions": [t(s, k) for s in e["actions"]], "note": ""}
        if e["code"] in SAME_MEANING:
            e["engines"].append(N55_ENGINE)
            e["source"] += "; " + N55_SOURCE
    return kb


# ------------------------------------------------------------------ n55 lygis
def _clean(s):
    s = re.sub(r"(\w)- (\w)", r"\1-\2", s or "")
    return re.sub(r"\s+", " ", s).strip(" -")


def _split(s):
    return [_clean(p) for p in re.split(r"(?:^|\s)-\s", s or "") if _clean(p)]


_CYL = re.compile(r"(cylinder|Cylinder|cyl\.) ?(\d)")


def n55_tier(bmw):
    units = json.loads((SRC / "n55_units.json").read_text(encoding="utf-8"))
    tr = {}
    for f in I18N.glob("n55_[LRcdr]*.json"):
        tr.update(json.loads(f.read_text(encoding="utf-8")))
    uid = {(u["k"], u["en"]): u["id"] for u in units}
    notes = {_clean(k): v for k, v in json.loads((I18N / "n55_breakdown.json").read_text(encoding="utf-8")).items()}

    def unit(kind, text):
        """(en, lt, ru); cilindro numeris grąžinamas į šabloną."""
        m = _CYL.search(text)
        n = m.group(2) if m else None
        tmpl = _CYL.sub(lambda x: x.group(1) + " {n}", text)
        lt, ru = tr[uid[(kind, tmpl)]]
        if n:
            lt, ru = lt.replace("{n}", n), ru.replace("{n}", n)
        return text, lt, ru

    def title(s):
        if ":" in s:
            a, b = s.split(":", 1)
            l, r = unit("L", a.strip()), unit("R", b.strip())
            return tuple(f"{x}: {y}" for x, y in zip(l, r))
        return unit("T", s)

    concept_of = {}
    for e in bmw:
        for c in [e["code"], *e["aliases"]]:
            concept_of.setdefault(c, e["concept"])
    rows = json.loads((SRC / "n55_rows.json").read_text(encoding="utf-8"))
    out, seen = [], set()
    for r in rows:
        code = r["hex"][2:].upper()
        en_title = _clean(r["bmw_desc"])
        if not en_title or code in SAME_MEANING or (code, en_title) in seen:
            continue
        seen.add((code, en_title))
        dtc = (r["dtc"] or "").strip()
        alias = [dtc] if re.fullmatch(r"P[0-3][0-9A-F]{3}", dtc) else []
        T = title(en_title)
        D = unit("d", _clean(r["fault_desc"])) if _clean(r["fault_desc"]) else ("", "", "")
        C = [unit("c", x) for x in _split(r["causes"])]
        A = [unit("r", x) for x in _split(r["repair"])]
        C = [x for x in C if x[1]]
        A = [x for x in A if x[1]]
        if not D[1]:
            D = ("", "", "")          # šiukšlinis PDF fragmentas
        if not (D[0] or C or A):
            continue                      # tik pavadinimas, be turinio
        note = _clean(re.sub(r"^Breakdown notice:", "", (r["breakdown"] or "").strip()))
        sev, n_lt, n_ru = notes.get(note, [None, "", ""])
        if sev is None:
            note = ""
            sev = 2 if "power reduction: on" in re.sub(r"\s+", " ", r["mil"] or "") else 1
        langs = {}
        for k, lang in ((1, "lt"), (0, "en"), (2, "ru")):
            langs[lang] = {"title": T[k], "description": D[k], "symptoms": [],
                           "causes": [x[k] for x in C], "actions": [x[k] for x in A],
                           "note": {"lt": n_lt, "en": note, "ru": n_ru}[lang]}
        lt = langs["lt"]
        out.append(dict(code=code, aliases=alias, standard=N55_STD, module="DME",
                        system=classify(f"{en_title} {r['component'] or ''}"),
                        concept=concept_of.get(dtc, concept_of.get(code, f"n55_{code}")),
                        title=lt["title"], description=lt["description"], symptoms=[],
                        causes=lt["causes"], actions=lt["actions"], severity=sev,
                        engines=[N55_ENGINE], source=N55_SOURCE, related=[], tier="n55",
                        note=lt["note"], i18n=langs))
    return out


# ------------------------------------------------------------------ sae lygis
SUFFIX = {
    "Circuit Range/Performance": ["grandinės diapazonas / veikimas", "диапазон/работа цепи"],
    "Circuit Intermittent/Erratic": ["grandinės pertrūkiai / nepastovus signalas", "перебои/нестабильный сигнал цепи"],
    "Circuit Intermittent": ["grandinės pertrūkiai", "перебои в цепи"],
    "Circuit/Open": ["grandinė / nutrūkimas", "цепь/обрыв"],
    "Circuit Open": ["nutrūkusi grandinė", "обрыв цепи"],
    "Circuit Malfunction": ["grandinės gedimas", "неисправность цепи"],
    "Circuit Low": ["žemas grandinės signalas", "низкий сигнал цепи"],
    "Circuit High": ["aukštas grandinės signalas", "высокий сигнал цепи"],
    "Range/Performance Problem": ["diapazonas / veikimas", "диапазон/работа"],
    "Range/Performance": ["diapazonas / veikimas", "диапазон/работа"],
    "Intermittent/Erratic": ["pertrūkiai / nepastovus", "перебои/нестабильность"],
    "Stuck Open": ["užstrigęs atviras", "заклинил открытым"],
    "Stuck Closed": ["užstrigęs uždarytas", "заклинил закрытым"],
    "Stuck On": ["užstrigęs įjungtas", "залип включённым"],
    "Stuck Off": ["užstrigęs išjungtas", "залип выключенным"],
    "Too High": ["per aukštas", "слишком высокое"],
    "Too Low": ["per žemas", "слишком низкое"],
    "Circuit": ["grandinė", "цепь"],
    "Performance": ["veikimas", "работа"],
    "Low": ["žemas", "низкий"],
    "High": ["aukštas", "высокий"],
    "Malfunction": ["gedimas", "неисправность"],
    "Intermittent": ["pertrūkiai", "перебои"],
    "Signal": ["signalas", "сигнал"],
}


def _qual(q, lang):
    m = re.fullmatch(r"Bank (\d)(?: Sensor (\d))?|Sensor (\d)", q)
    bank, sens = m.group(1), m.group(2) or m.group(3)
    parts = []
    if bank:
        parts.append(f"{bank} eilė" if lang == "lt" else f"ряд {bank}")
    if sens:
        parts.append(f"{sens} jutiklis" if lang == "lt" else f"датчик {sens}")
    return ", ".join(parts)


def sae_tier(taken):
    comp = json.loads((I18N / "sae_components.json").read_text(encoding="utf-8"))
    out = []
    for x in json.loads((SRC / "sae_core.json").read_text(encoding="utf-8")):
        if x["code"] in taken:
            continue
        c, s, q = sae_split(x["en"])
        langs = {"en": {"title": x["en"]}}
        for k, lang in ((0, "lt"), (1, "ru")):
            t = comp[c][k] + (f": {SUFFIX[s][k]}" if s else "")
            if q:
                t += " (" + "; ".join(_qual(v, lang) for v in q) + ")"
            langs[lang] = {"title": t}
        for v in langs.values():
            v.update(description="", symptoms=[], causes=[], actions=[], note="")
        out.append(dict(code=x["code"], aliases=[], standard=SAE_STD, module="",
                        system=classify(x["en"]), concept=f"sae_{x['code']}",
                        title=langs["lt"]["title"], description="", symptoms=[], causes=[],
                        actions=[], severity=None, engines=[], source="SAE J2012-DA",
                        related=[], tier="sae", note="", i18n=langs))
    return out


def main():
    bmw = bmw_tier()
    n55 = n55_tier(bmw)
    taken = {c for e in bmw + n55 for c in [e["code"], *e["aliases"]]}
    sae = sae_tier(taken)
    kb = bmw + n55 + sae
    meta = {"systems": SYSTEMS, "standards": STANDARDS, "engines": ENGINES, "sources": SOURCES}
    (ROOT / "kb" / "dtc_kb.json").write_text(json.dumps(kb, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "kb" / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"bmw {len(bmw)}, n55 {len(n55)}, sae {len(sae)}, iš viso {len(kb)}")


if __name__ == "__main__":
    main()
