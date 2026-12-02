"""Sintetinės vartotojų užklausos vertinimui (dev ir test rinkiniai).

Užklausų tipai:
  code_exact    - kodas tiksliai, kaip rodo skaitytuvas ("P0301")
  code_noisy    - kodas su vartotojo klaidomis ("po301", "p 0301", "0x2a82")
  code_context  - kodas sakinyje su automobilio modeliu
  symptom       - tik simptomų aprašymas šnekamąja kalba, be kodo
  ood_code      - kodas, kurio žinių bazėje nėra (teisingas elgesys: atsisakyti)
  ood_offtopic  - klausimas ne apie variklio klaidas (teisingas elgesys: atsisakyti)

Simptomų frazės dev ir test rinkiniams parašytos atskirai, skirtingais žodžiais,
kad parametrų derinimas dev rinkinyje neprasiskverbtų į test rezultatus.
"""
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

NTH = {1: "pirmas", 2: "antras", 3: "trečias", 4: "ketvirtas", 5: "penktas", 6: "šeštas"}
NTH_GEN = {1: "pirmo", 2: "antro", 3: "trečio", 4: "ketvirto", 5: "penkto", 6: "šešto"}

# concept -> (dev frazės, test frazės)
PHRASES = {
    "misfire_multi": (
        ["variklis trūkčioja ir dreba, mirksi check engine",
         "kratosi visas variklis, praleidinėja keli cilindrai",
         "nelygiai dirba ant laisvų, kratosi vairas, lemputė mirksi"],
        ["kreivai dirba motoras, jaučiasi kad nedirba keli puodai",
         "važiuojant pradeda kratyti ir mirksėti variklio lemputė",
         "praleidimai visuose cilindruose, dreba stovint prie šviesoforo"]),
    "misfire_cyl": (
        ["{n} cilindras nedirba, trūkčioja variklis",
         "diagnostika rodo praleidimą {n} cilindre",
         "{nth} cilindras praleidinėja, dreba ant laisvų"],
        ["kreivai dirba, kaltas {nth_gen} cilindro uždegimas",
         "keičiau žvakes bet {n} cilindras vis tiek nedega",
         "{nth} puodas nedirba, kratosi motoras"]),
    "misfire_lowfuel": (
        ["pradėjo trūkčioti kai bake beveik neliko benzino",
         "dega rezervo lemputė ir motoras ėmė kosėti"],
        ["važinėjau su tuščiu baku ir dabar check engine",
         "baigėsi kuras, sutrūkčiojo ir užsidegė variklio lemputė"]),
    "knock_sensor": (
        ["detonacijos jutiklis, variklis silpnesnis",
         "barška kalimas įsibėgėjant ir mažiau galios"],
        ["girdisi metalinis tarškėjimas spaudžiant gazą, trauka prastesnė",
         "detonacija, ECU atima uždegimo kampą"]),
    "glow_plugs": (
        ["žiemą dyzelis sunkiai užsiveda, ilgai mirksi spiralė",
         "kaitinimo žvakės, šaltą rytą vos užkuria"],
        ["šaltam orui dyzelis ilgai suka starteriu, rūksta baltai",
         "mirksi spyruoklės lemputė ir sunkiai pasileidžia"]),
    "lean_mixture": (
        ["liesas mišinys, švilpia kažkas po kapotu",
         "apsukos plaukia ir kuro korekcija ties riba",
         "švilpimas iš variklio, nelygios laisvos, per daug oro"],
        ["kažkur pučia oras pro šalį, variklis dirba liesai",
         "pasiurbia orą, tikriausiai karterio vožtuvas, plaukioja apsukos",
         "ant laisvų šokinėja, galvoju kad vakuumo žarna praleidžia"]),
    "rich_mixture": (
        ["per riebus mišinys, smirdi benzinu",
         "juodai rūksta pro duslintuvą ir daug ryja"],
        ["iš išmetimo smirdi nesudegęs kuras",
         "sąnaudos išaugo, juodi dūmai, užlieja kuru"]),
    "fuel_low_pressure": (
        ["ilgai sukasi starteris kol užsiveda, ypač karštas",
         "kuro slėgis per mažas, trūkčioja ir rodo sumažintą galią",
         "galvoju, kad miršta aukšto slėgio kuro siurblys"],
        ["užvedimas ilgas ir spaudžiant gazą dingsta galia",
         "HPFP problema, užgęsta ir meta avarinį režimą",
         "spaudžiant iki galo trūksta kuro, stringa traukimas"]),
    "fuel_high_pressure": (
        ["per aukštas kuro slėgis rampoje",
         "rampos slėgis viršija normą, dirba nelygiai"],
        ["kuro rampoje per didelis spaudimas",
         "slėgio reguliatorius neleidžia nuleisti slėgio"]),
    "injector_cyl": (
        ["{n} cilindro purkštuko grandinė",
         "nutrūkęs laidas iki {nth_gen} purkštuko"],
        ["{nth_gen} cilindro forsunkė neatsako, elektros klaida",
         "purkštukas {n} cilindre, atvira grandinė"]),
    "maf": (
        ["oro masės matuoklis, silpna trauka",
         "debitometras rodo nesąmones, trūkčioja"],
        ["po oro filtro jutiklis kaltas, nėra traukos",
         "srauto matuoklis užsiteršęs, motoras silpnas"]),
    "map_sensor": (
        ["kolektoriaus slėgio jutiklis",
         "įsiurbimo slėgio daviklis rodo neteisingai"],
        ["MAP daviklis kolektoriuje, nelygios apsukos",
         "slėgio jutiklis ant įsiurbimo, meta klaidą"]),
    "iat": (
        ["įsiurbiamo oro temperatūros jutiklis",
         "oro temperatūros daviklis rodo minus keturiasdešimt"],
        ["oro temperatūros sensorius įsiurbime neveikia",
         "rodo nerealią įsiurbiamo oro temperatūrą"]),
    "overboost": (
        ["turbina perpučia ir dingsta trauka",
         "per didelis pripūtimas, meta į avarinį"],
        ["boost per aukštas, wastegate užstrigęs",
         "turbo duoda per daug slėgio ir nukerta galią"]),
    "underboost": (
        ["turbo nepučia, nėra traukos",
         "per mažas pripūtimas, švilpia turbina",
         "pripūtimo slėgis žemas, galia sumažinta"],
        ["turbina nebeduoda slėgio, važiuoja kaip atmosferinis",
         "neįsijungia turbo, švilpimas ir silpna",
         "boost nepasiekia tikslo, traukia vangiai"]),
    "boost_control_electrical": (
        ["turbo valdymo vožtuvo elektros gedimas",
         "pripūtimo solenoido grandinė"],
        ["boost solenoidas neturi kontakto",
         "pripūtimo daviklio laidai, elektros klaida"]),
    "idle": (
        ["laisvos apsukos šokinėja",
         "sustojus užgęsta, apsukos krenta"],
        ["ant laisvų plaukia apsukos aukštyn žemyn",
         "prie šviesoforo apsukos nestabilios ir kartais užgęsta"]),
    "intake_vanos": (
        ["įsiurbimo VANOS, galia sumažinta",
         "vanosas įsiurbimo pusėje stringa",
         "įsiurbimo skirstymo velenas neatitinka padėties"],
        ["įsiurbimo pusės vanos solenoidas, silpnai traukia",
         "skirstymo velenas įsiurbime vėluoja, meta pranešimą",
         "dingsta galia, rašo vanos įsiurbimas užstrigęs"]),
    "exhaust_vanos": (
        ["išmetimo VANOS, silpna trauka",
         "vanosas išmetimo pusėje užstrigęs",
         "išmetimo skirstymo velenas vėluoja"],
        ["išmetimo pusės vanos solenoidas, galia apribota",
         "rašo exhaust vanos, nelygios apsukos",
         "išmetimo velenas nepasiekia padėties"]),
    "timing_chain": (
        ["barška grandinė užvedant",
         "skirstymo grandinė ištempta, velenai nesutampa"],
        ["iš galo variklio girdisi grandinės tarškesys",
         "alkūninis ir skirstymo velenai neatitinka, sunkiai užsiveda"]),
    "cam_sensor": (
        ["skirstymo veleno daviklis",
         "ilgai užsiveda, kaltas veleno jutiklis"],
        ["kumštelinio veleno sensorius, kartais užgęsta",
         "veleno padėties daviklyje alyva, sunkus užvedimas"]),
    "crank_sensor": (
        ["alkūninio veleno daviklis, neužsiveda",
         "važiuojant staiga užgęsta, tachometras nerodo"],
        ["suka starteriu, bet neužsikuria ir apsukų rodyklė stovi",
         "kolenvalo daviklis, motoras išsijungia važiuojant"]),
    "catalyst": (
        ["katalizatorius blogai valo, nepraeisiu TA",
         "smirdi sieros vandeniliu, katalizatoriaus efektyvumas"],
        ["išmetime kvepia supuvusiais kiaušiniais",
         "techninėje sakė, kad katalizatorius nebeveikia"]),
    "o2_sensor": (
        ["lambda zondas neveikia",
         "deguonies jutiklis prieš katalizatorių"],
        ["zondo šildymas neveikia, padidėjo sąnaudos",
         "lambda zondas lėtai reaguoja"]),
    "evap": (
        ["kuro garų sistema, nuotėkis",
         "užsidegė lemputė po kuro pylimo, gal neužsukau dangtelio"],
        ["bako dangtelis blogai užsidaro, užsidegė check",
         "jaučiasi benzino kvapas prie bako, garų nuotėkis"]),
    "secondary_air": (
        ["antrinio oro siurblys",
         "po šalto užvedimo ūžia ir rodo antrinio oro klaidą"],
        ["antrinio oro įpūtimo vožtuvas užstrigęs",
         "šaltam varikliui neveikia oro siurbliukas"]),
    "egr": (
        ["EGR vožtuvas užsikimšęs, juodi dūmai",
         "recirkuliacijos vožtuvas, dyzelis silpnas"],
        ["išmetamųjų dujų grąžinimas neveikia, rūksta",
         "EGR apsinešęs suodžiais"]),
    "dpf": (
        ["dalelių filtras užsikimšęs, nėra traukos",
         "važinėju trumpus atstumus po miestą, užsidegė DPF lemputė",
         "sažių filtras nesiregeneruoja"],
        ["kietųjų dalelių filtras pilnas suodžių",
         "dyzelis po miestą, rodo filtro užsikimšimą ir silpna",
         "DPF prisipildęs, regeneracija nepavyksta"]),
    "exhaust_pressure_sensor": (
        ["išmetamųjų dujų slėgio jutiklis",
         "priešslėgio daviklis rodo per daug"],
        ["slėgio sensorius prieš turbiną",
         "išmetimo slėgio daviklio žarnelė"]),
    "particulate_sensor": (
        ["kietųjų dalelių jutiklis",
         "dalelių sensorius, elektros klaida"],
        ["sodžių jutiklis išmetime meta klaidą",
         "dalelių daviklio temperatūros matavimas"]),
    "ect_sensor": (
        ["aušinimo skysčio temperatūros jutiklis",
         "temperatūros rodyklė šokinėja, ventiliatorius ūžia"],
        ["antifrizo temperatūros daviklis rodo nesąmones",
         "radiatoriaus ventiliatorius sukasi visą laiką, temperatūros sensorius"]),
    "thermostat": (
        ["variklis ilgai nešyla",
         "temperatūra nepakyla iki normos, salone šalta"],
        ["žiemą motoras nesušyla, pečius pučia vėsiai",
         "termostatas atidarytas, temperatūra laikosi žema"]),
    "low_voltage": (
        ["akumuliatorius silpnas, vos užsuka",
         "žema įtampa, dega daug lempučių"],
        ["rytais starteris vos sukasi, baterija sena",
         "borto tinkle mažai voltų"]),
    "high_voltage": (
        ["per aukšta įtampa",
         "generatorius krauna per daug"],
        ["įtampa virš normos, perdega lemputės",
         "įkrovimas per didelis"]),
    "ecu_internal": (
        ["variklio kompiuterio vidinė klaida",
         "ECU procesoriaus gedimas"],
        ["sugedo motoro smegenys",
         "valdymo blokas pats savyje rado klaidą"]),
    "lost_comm_ecm": (
        ["nėra ryšio su variklio bloku",
         "dega visos lemputės, CAN ryšys su ECU dingo"],
        ["skaitytuvas nemato variklio kompiuterio",
         "ryšio klaida su motoro bloku"]),
    "lost_comm_abs": (
        ["nėra ryšio su ABS bloku",
         "dega ABS, ryšio klaida su stabdžių moduliu"],
        ["ABS modulis neatsako per magistralę",
         "prarastas ryšys su DSC bloku"]),
    "transmission": (
        ["dėžė kietai perjunginėja, avarinis režimas",
         "automatinė pavarų dėžė meta klaidą"],
        ["kėblai jungiasi pavaros, rašo transmisijos gedimas",
         "dėžė užstrigo vienoje pavaroje"]),
    "vss": (
        ["spidometras nerodo greičio",
         "greičio jutiklis neveikia"],
        ["greičio rodyklė stovi ant nulio važiuojant",
         "neveikia kruizas ir spidometras"]),
    "wheel_speed": (
        ["rato greičio daviklis, dega ABS",
         "ABS jutiklis prie rato"],
        ["dega ABS ir DSC po stebulės keitimo",
         "rato sensorius, neveikia stabilumo kontrolė"]),
}

CARS = ["BMW E90 320i", "E60 530i", "F30 320d", "X3 F25 20d", "E46 318i",
        "335i 2008 m.", "F10 520d", "E87 118d", "X5 E70 3.0d", "F20 116i"]
PREFIX = ["", "", "Sveiki, ", "Turiu {car}, ", "{car}: ", "Mano {car} - "]
SUFFIX = ["", "", " ką daryti?", ", ar galima važiuoti?", ", kas čia galėtų būti?",
          ". Kiek kainuos?"]

OFFTOPIC = (
    ["kaip pakeisti valytuvų gumas",
     "nemoka groti radijas per bluetooth",
     "kur pilti langų plovimo skystį",
     "kokias padangas rinktis žiemai",
     "kaip nustatyti laikrodį prietaisų skydelyje",
     "sedynių šildymas neveikia",
     "girgžda durys atidarant",
     "kiek kainuoja tepalų keitimas",
     "kaip atrakinti mašiną be rakto pultelio baterijos",
     "kodėl rasoja langai iš vidaus"],
    ["kaip sureguliuoti veidrodėlius",
     "nemoku prijungti telefono prie navigacijos",
     "kur yra salono filtras",
     "kaip išvalyti odinę sėdynę",
     "kokio dydžio valytuvai tinka",
     "ar verta pirkti žieminius ratlankius",
     "kaip pakeisti numerio lemputę",
     "kur dėti atsarginį ratą",
     "kaip atnaujinti navigacijos žemėlapius",
     "neužsidaro bagažinė iki galo"])


def _noise(text: str, rng: random.Random) -> str:
    if rng.random() < 0.5:
        text = text.translate(str.maketrans("ąčęėįšųūžĄČĘĖĮŠŲŪŽ", "aceeisuuzACEEISUUZ"))
    if rng.random() < 0.3:
        words = text.split()
        idx = [i for i, w in enumerate(words) if len(w) > 4 and w.isalpha()]
        if idx:
            i = rng.choice(idx)
            w = words[i]
            j = rng.randrange(len(w) - 1)
            words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
            text = " ".join(words)
    if rng.random() < 0.5:
        text = text.lower()
    return text


def _wrap(text: str, rng: random.Random) -> str:
    car = rng.choice(CARS)
    return rng.choice(PREFIX).format(car=car) + text + rng.choice(SUFFIX)


def _noisy_code(code: str, rng: random.Random) -> str:
    variants = [code.lower(), f"kodas {code.lower()}", f"klaida {code}"]
    if re.fullmatch(r"[PCBU][0-3][0-9A-F]{3}", code):
        variants += [f"{code[0]} {code[1:]}", f"{code[0]}-{code[1:]}",
                     code[0] + code[1:].replace("0", "O", 1),
                     f"{code[:2]} {code[2:]}".lower()]
    else:
        variants += ["0x" + code, code.lower() + " klaida"]
    return rng.choice(variants)


def _fill(template: str, n: int) -> str:
    return template.format(n=n, nth=NTH[n], nth_gen=NTH_GEN[n])


def _ood_codes(kb_codes: set[str], rng: random.Random, k: int) -> list[str]:
    out = set()
    while len(out) < k:
        kind = rng.random()
        if kind < 0.4:
            c = f"P{rng.choice('0123')}{rng.randrange(0x1000):03X}"
        elif kind < 0.6:
            c = f"{rng.choice('BU')}{rng.choice('0123')}{rng.randrange(0x1000):03X}"
        elif kind < 0.8:
            c = f"{rng.randrange(0x1000, 0x10000):04X}"
        else:
            c = f"{rng.randrange(0x100000, 0x1000000):06X}"
        if c not in kb_codes and any(ch.isalpha() for ch in c):
            out.add(c)
    return sorted(out)


def build(split: str, seed: int) -> list[dict]:
    rng = random.Random(seed)
    kb = json.loads((ROOT / "kb" / "dtc_kb.json").read_text(encoding="utf-8"))
    kb_codes = {c for e in kb for c in [e["code"], *e["aliases"]]}
    concept_codes: dict[str, list[str]] = {}
    for e in kb:
        concept_codes.setdefault(e["concept"], []).append(e["code"])
    si = 0 if split == "dev" else 1
    Q = []

    for e in kb:
        if e["tier"] == "sae":
            continue
        c = e["code"]
        Q.append(dict(type="code_exact", query=c, target=[c], system=e["system"]))
        Q.append(dict(type="code_noisy", query=_noisy_code(c, rng), target=[c],
                      system=e["system"]))
        ctx = rng.choice(["{car} meta {c}", "išmetė klaidą {c}", "{car}, klaida {c}",
                          "skaitytuvas rodo {c}"]).format(car=rng.choice(CARS),
                                                          c=_noisy_code(c, rng))
        Q.append(dict(type="code_context", query=_noise(_wrap(ctx, rng), rng),
                      target=[c], system=e["system"]))

    for concept, codes in concept_codes.items():
        if concept.rstrip("0123456789") not in PHRASES:
            continue
        system = next(e["system"] for e in kb if e["concept"] == concept)
        if concept[-1].isdigit():
            base, n = concept[:-1], int(concept[-1])
            phrases = [_fill(p, n) for p in PHRASES[base][si]]
        else:
            phrases = PHRASES[concept][si]
        for p in phrases:
            for _ in range(2):
                Q.append(dict(type="symptom", query=_noise(_wrap(p, rng), rng),
                              target=codes, system=system))

    for c in _ood_codes(kb_codes, rng, 40):
        q = rng.choice(["{c}", "klaida {c}", "{car} meta {c}"]).format(c=c, car=rng.choice(CARS))
        Q.append(dict(type="ood_code", query=_noise(q, rng), target=[], system=None))
    for p in OFFTOPIC[si]:
        for _ in range(2):
            Q.append(dict(type="ood_offtopic", query=_noise(_wrap(p, rng), rng),
                          target=[], system=None))
    return Q


def main():
    for split, seed in [("dev", 11), ("test", 2026)]:
        Q = build(split, seed)
        (ROOT / "data" / f"queries_{split}.json").write_text(
            json.dumps(Q, ensure_ascii=False, indent=1), encoding="utf-8")
        from collections import Counter
        print(split, len(Q), dict(Counter(q["type"] for q in Q)))


if __name__ == "__main__":
    main()
