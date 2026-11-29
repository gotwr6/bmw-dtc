"""RAG generavimo dalis: iš rastų žinių bazės įrašų sudaro atsakymą lietuviškai.

Generatorius naudoja tik rastų įrašų laukus, todėl atsakyme negali atsirasti
faktų, kurių nėra žinių bazėje (nėra haliucinacijų rizikos, kurią turėtų
laisvai generuojantis kalbos modelis).
"""
SEVERITY = {
    1: "Galima važiuoti, bet gedimą sutvarkykite artimiausiu metu.",
    2: "Važiuokite atsargiai ir per kelias dienas kreipkitės į servisą.",
    3: "Nevažiuokite toliau, kol gedimas nepatikrintas: gresia didesnė žala.",
}


def _entry_block(e: dict) -> str:
    lines = [f"### {e['code']}: {e['title']}",
             f"**Sistema:** {e['system']} · **Blokas:** {e['module']} · "
             f"**Standartas:** {e['standard']}", "",
             e["description"], "",
             "**Galimos priežastys:**", *[f"- {c}" for c in e["causes"]], "",
             "**Ką daryti:**", *[f"- {a}" for a in e["actions"]], "",
             f"**Ar galima važiuoti:** {SEVERITY[e['severity']]}"]
    if e["aliases"]:
        lines.append(f"**Tas pats gedimas kitu kodu:** {', '.join(e['aliases'])}")
    lines.append(f"*Šaltinis: {e['source']}*")
    return "\n".join(lines)


def compose(kb: list[dict], result, read_codes: list[str] | None = None,
            n_alternatives: int = 3) -> str:
    if result.reason == "unknown_code":
        return (f"Kodo {', '.join(result.unknown_codes)} žinių bazėje nėra, todėl "
                f"paaiškinimo nepateikiu, kad neatspėčiau neteisingai. Patikrinkite "
                f"kodą BMW ISTA programa arba gamintojo dokumentacijoje.")
    if result.abstain:
        return ("Pagal aprašymą negaliu patikimai nustatyti gedimo. Nuskaitykite "
                "klaidų kodus OBD-II skaitytuvu ir įveskite juos čia.")

    if result.reason == "code":
        parts = [_entry_block(kb[i]) for i in result.matched
                 if not any(kb[i]["code"] in kb[j]["aliases"] for j in result.matched[:result.matched.index(i)])]
        codes = read_codes or [kb[i]["code"] for i in result.matched]
        parts.append(_relations(kb, codes))
        return "\n\n".join(p for p in parts if p)

    top = [kb[i] for i in result.ranking[:n_alternatives]]
    head = ("Pagal aprašymą labiausiai tikėtini gedimai (tikslesniam atsakymui "
            "nuskaitykite klaidų kodą):")
    lst = "\n".join(f"{k}. **{e['code']}**: {e['title']} ({e['system']})"
                    for k, e in enumerate(top, 1))
    return f"{head}\n\n{lst}\n\n{_entry_block(top[0])}"


def _relations(kb: list[dict], read_codes: list[str]) -> str:
    """Kai nuskaityti keli kodai, nurodo, kuriuos verta diagnozuoti pirmiausia."""
    by_code = {e["code"]: e for e in kb}
    notes = []
    for c in read_codes:
        e = by_code.get(c)
        if not e:
            continue
        for r in e["related"]:
            if r in read_codes and r != c:
                notes.append(f"- {c} ir {r} dažnai susiję: {by_code[r]['title'].lower()}.")
    if not notes:
        return ""
    return "**Ryšiai tarp nuskaitytų kodų:**\n" + "\n".join(dict.fromkeys(notes))
