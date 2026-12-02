"""RAG generavimo dalis: iš rastų žinių bazės įrašų sudaro atsakymą lt/en/ru kalba.

Generatorius naudoja tik rastų įrašų laukus, todėl atsakyme negali atsirasti
faktų, kurių nėra žinių bazėje (nėra haliucinacijų rizikos, kurią turėtų
laisvai generuojantis kalbos modelis).
"""
import json
from pathlib import Path

META = json.loads((Path(__file__).resolve().parent.parent / "kb" / "meta.json").read_text(encoding="utf-8"))

T = {
    "lt": {
        "sev": {1: "Galima važiuoti, bet gedimą sutvarkykite artimiausiu metu.",
                2: "Važiuokite atsargiai ir per kelias dienas kreipkitės į servisą.",
                3: "Nevažiuokite toliau, kol gedimas nepatikrintas: gresia didesnė žala."},
        "system": "Sistema", "module": "Blokas", "standard": "Standartas", "engines": "Varikliai",
        "symptoms": "Požymiai", "causes": "Galimos priežastys", "actions": "Ką daryti",
        "drive": "Ar galima važiuoti", "note": "BMW pastaba", "alias": "Tas pats gedimas kitu kodu",
        "source": "Šaltinis",
        "sae_only": "Bazėje yra tik bendras SAE pavadinimas. BMW specifinių priežasčių ir patarimų šiam "
                    "kodui nėra, todėl jų nespėliojame.",
        "unknown": "Kodo {codes} žinių bazėje nėra, todėl paaiškinimo nepateikiu, kad neatspėčiau "
                   "neteisingai. Patikrinkite kodą BMW ISTA programa arba gamintojo dokumentacijoje.",
        "abstain": "Pagal aprašymą negaliu patikimai nustatyti gedimo. Nuskaitykite klaidų kodus "
                   "OBD-II skaitytuvu ir įveskite juos čia.",
        "top": "Pagal aprašymą labiausiai tikėtini gedimai (tikslesniam atsakymui nuskaitykite klaidų kodą):",
        "relations": "Ryšiai tarp nuskaitytų kodų", "related": "{a} ir {b} dažnai susiję: {t}.",
    },
    "en": {
        "sev": {1: "You can drive, but get the fault fixed soon.",
                2: "Drive carefully and see a workshop within a few days.",
                3: "Do not keep driving until the fault is checked: further damage is likely."},
        "system": "System", "module": "Control unit", "standard": "Standard", "engines": "Engines",
        "symptoms": "Symptoms", "causes": "Possible causes", "actions": "What to do",
        "drive": "Can I drive", "note": "BMW note", "alias": "Same fault under another code",
        "source": "Source",
        "sae_only": "Only the generic SAE name is on file. There are no BMW-specific causes or advice "
                    "for this code, so we do not guess them.",
        "unknown": "Code {codes} is not in the knowledge base, so no explanation is given rather than a "
                   "guess. Check the code with BMW ISTA or the manufacturer documentation.",
        "abstain": "I cannot identify the fault reliably from this description. Read the fault codes "
                   "with an OBD-II scanner and enter them here.",
        "top": "Most likely faults for this description (read the fault code for a precise answer):",
        "relations": "Links between the codes read", "related": "{a} and {b} are often linked: {t}.",
    },
    "ru": {
        "sev": {1: "Ехать можно, но устраните неисправность в ближайшее время.",
                2: "Езжайте осторожно и в течение нескольких дней обратитесь в сервис.",
                3: "Не продолжайте движение, пока неисправность не проверена: возможен серьёзный ущерб."},
        "system": "Система", "module": "Блок", "standard": "Стандарт", "engines": "Двигатели",
        "symptoms": "Признаки", "causes": "Возможные причины", "actions": "Что делать",
        "drive": "Можно ли ехать", "note": "Примечание BMW", "alias": "Та же неисправность под другим кодом",
        "source": "Источник",
        "sae_only": "В базе есть только общее название SAE. Причин и советов, специфичных для BMW, "
                    "для этого кода нет, поэтому мы их не угадываем.",
        "unknown": "Кода {codes} нет в базе знаний, поэтому объяснение не даётся, чтобы не гадать. "
                   "Проверьте код в BMW ISTA или в документации производителя.",
        "abstain": "По описанию не удаётся надёжно определить неисправность. Считайте коды ошибок "
                   "сканером OBD-II и введите их здесь.",
        "top": "Наиболее вероятные неисправности по описанию (для точного ответа считайте код ошибки):",
        "relations": "Связи между считанными кодами", "related": "{a} и {b} часто связаны: {t}.",
    },
}


def tr(group: str, value: str, lang: str) -> str:
    """Metaduomenų (sistema, standartas, variklis, šaltinis) vertimas; lt reikšmė yra raktas."""
    if lang == "lt" or value not in META[group]:
        return value
    return META[group][value][0 if lang == "en" else 1]


def entry_block(e: dict, lang: str = "lt") -> str:
    s, t = T[lang], e["i18n"][lang]
    head = [f"### {e['code']}: {t['title']}",
            f"**{s['system']}:** {tr('systems', e['system'], lang)} · "
            f"**{s['standard']}:** {tr('standards', e['standard'], lang)}"]
    if e["tier"] == "sae":
        return "\n".join(head + ["", s["sae_only"], f"*{s['source']}: {e['source']}*"])
    lines = head + [f"**{s['module']}:** {e['module']} · **{s['engines']}:** "
                    f"{', '.join(tr('engines', x, lang) for x in e['engines'])}", ""]
    if t["description"]:
        lines += [t["description"], ""]
    for key in ("symptoms", "causes", "actions"):
        if t[key]:
            lines += [f"**{s[key]}:**", *[f"- {x}" for x in t[key]], ""]
    lines.append(f"**{s['drive']}:** {s['sev'][e['severity']]}")
    if t["note"]:
        lines.append(f"**{s['note']}:** {t['note']}")
    if e["aliases"]:
        lines.append(f"**{s['alias']}:** {', '.join(e['aliases'])}")
    lines.append(f"*{s['source']}: {tr('sources', e['source'], lang)}*")
    return "\n".join(lines)


def compose(kb: list[dict], result, read_codes: list[str] | None = None,
            lang: str = "lt", n_alternatives: int = 3) -> str:
    s = T[lang]
    if result.reason == "unknown_code":
        return s["unknown"].format(codes=", ".join(result.unknown_codes))
    if result.abstain:
        return s["abstain"]

    if result.reason == "code":
        parts = [entry_block(kb[i], lang) for k, i in enumerate(result.matched)
                 if not any(kb[i]["code"] in kb[j]["aliases"] for j in result.matched[:k])]
        codes = read_codes or [kb[i]["code"] for i in result.matched]
        parts.append(relations(kb, codes, lang))
        return "\n\n".join(p for p in parts if p)

    top = [kb[i] for i in result.ranking[:n_alternatives]]
    lst = "\n".join(f"{k}. **{e['code']}**: {e['i18n'][lang]['title']} ({tr('systems', e['system'], lang)})"
                    for k, e in enumerate(top, 1))
    return f"{s['top']}\n\n{lst}\n\n{entry_block(top[0], lang)}"


def relations(kb: list[dict], read_codes: list[str], lang: str = "lt") -> str:
    """Kai nuskaityti keli kodai, nurodo, kuriuos verta diagnozuoti pirmiausia."""
    by_code = {}
    for e in kb:
        by_code.setdefault(e["code"], e)
    notes = []
    for c in read_codes:
        e = by_code.get(c)
        if not e:
            continue
        for r in e["related"]:
            if r in read_codes and r != c:
                notes.append(T[lang]["related"].format(
                    a=c, b=r, t=by_code[r]["i18n"][lang]["title"].lower()))
    if not notes:
        return ""
    return f"**{T[lang]['relations']}:**\n" + "\n".join("- " + n for n in dict.fromkeys(notes))
