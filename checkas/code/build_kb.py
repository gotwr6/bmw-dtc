"""Sukuria DTC žinių bazę kb/dtc_kb.json.

Žinių bazė yra RAG sistemos "retrieval" dalis: kiekvienas įrašas yra vienas
dokumentas, kurį paieška grąžina, o generatorius iš jo sudaro atsakymą.

Laukai:
  code      - kodas, kaip jį rodo skaitytuvas (P0301, 2A82, 130108)
  aliases   - kiti to paties gedimo kodai (pvz. P0015 <-> 2A87 MSV80 DME)
  standard  - SAE J2012 arba BMW gamintojo kodas
  module    - valdymo blokas (DME benzinui, DDE dyzeliui, EGS, DSC)
  system    - sistemos kategorija (naudojama konfuzijos matricai)
  concept   - gedimo esmė; keli kodai gali aprašyti tą pačią esmę
  severity  - 1 galima važiuoti, 2 važiuoti atsargiai, 3 nevažiuoti
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SAE = "SAE J2012 (bendras OBD-II kodas)"
BMW_E = "BMW gamintojo kodas (E serija, 4 ženklų hex)"
BMW_F = "BMW gamintojo kodas (F/G serija, 6 ženklų hex)"

SYSTEMS = [
    "Uždegimas ir kaitinimas",
    "Kuro sistema ir mišinys",
    "Oro tiekimas ir pripūtimas",
    "Skirstymo velenai ir VANOS",
    "Išmetimas ir emisijos",
    "Aušinimas",
    "Elektra, valdymo blokai ir ryšys",
    "Transmisija ir važiuoklė",
]

KB = []


def add(code, standard, module, system, concept, title, description, symptoms,
        causes, actions, severity, engines, source, aliases=(), related=()):
    assert system in SYSTEMS, system
    assert severity in (1, 2, 3)
    KB.append(dict(code=code, aliases=list(aliases), standard=standard,
                   module=module, system=system, concept=concept, title=title,
                   description=description, symptoms=symptoms, causes=causes,
                   actions=actions, severity=severity, engines=engines,
                   source=source, related=list(related)))


ORD = {1: "pirmame", 2: "antrame", 3: "trečiame", 4: "ketvirtame",
       5: "penktame", 6: "šeštame"}
ORD_GEN = {1: "pirmojo", 2: "antrojo", 3: "trečiojo", 4: "ketvirtojo",
           5: "penktojo", 6: "šeštojo"}

# ---------------------------------------------------------------- Uždegimas
add("P0300", SAE, "DME", "Uždegimas ir kaitinimas", "misfire_multi",
    "Atsitiktiniai arba keli uždegimo praleidimai",
    "Variklio valdymo blokas užfiksavo degimo praleidimus keliuose cilindruose "
    "arba jų negali priskirti vienam cilindrui.",
    ["variklis dreba ir trūkčioja", "nelygios laisvosios apsukos",
     "mirksi variklio kontrolinė lemputė", "silpnesnė trauka"],
    ["nusidėvėjusios uždegimo žvakės", "silpnos uždegimo ritės",
     "oro nuotėkis įsiurbimo kolektoriuje", "per mažas kuro slėgis",
     "užsiteršę purkštukai"],
    ["nuskaityti, ar kartu nėra konkretaus cilindro kodų (P0301–P0306)",
     "patikrinti kuro slėgį ir oro nuotėkį", "apžiūrėti žvakes ir rites"],
    3, ["visi benzininiai"], "SAE J2012-DA", aliases=["29CC"],
    related=["P0087", "P0171"])

add("29CC", BMW_E, "DME", "Uždegimas ir kaitinimas", "misfire_multi",
    "Uždegimo praleidimai keliuose cilindruose (BMW)",
    "BMW DME užfiksavo degimo praleidimus keliuose cilindruose. Tai BMW "
    "atitikmuo bendram kodui P0300.",
    ["variklis dreba ir trūkčioja", "mirksi variklio lemputė",
     "galia gali būti apribota"],
    ["uždegimo žvakės ir ritės", "kuro slėgio problema",
     "oro nuotėkis", "purkštukai"],
    ["pirmiausia patikrinti kuro sistemos kodus (29DC, 29F2)",
     "sukeisti rites tarp cilindrų ir stebėti, ar gedimas keliauja"],
    3, ["N54 (MSD80)"], "BMW DME kodų sąrašas (revue-technique-auto.fr)",
    aliases=["P0300"], related=["29DC", "29F2"])

for n, hexcode in zip(range(1, 7), ["29CD", "29CE", "29CF", "29D0", "29D1", "29D2"]):
    add(f"P030{n}", SAE, "DME", "Uždegimas ir kaitinimas", f"misfire_cyl{n}",
        f"Uždegimo praleidimas {n} cilindre",
        f"Variklio valdymo blokas užfiksavo, kad {ORD[n]} cilindre mišinys "
        f"dega netolygiai arba visai neužsidega.",
        ["variklis trūkčioja", "dreba laisvosiomis apsukomis",
         "mirksi variklio lemputė", "padidėjusios kuro sąnaudos"],
        [f"{n} cilindro uždegimo žvakė", f"{n} cilindro uždegimo ritė",
         f"{n} cilindro purkštukas", "mažas kompresijos slėgis"],
        [f"sukeisti {n} cilindro ritę su gretimu cilindru ir patikrinti, ar "
         f"klaida persikelia", "patikrinti žvakę ir jos tarpelį",
         "jei klaida lieka tame pačiame cilindre, matuoti kompresiją"],
        3, ["visi benzininiai"], "SAE J2012-DA", aliases=[hexcode],
        related=[f"P020{n}"])
    add(hexcode, BMW_E, "DME", "Uždegimas ir kaitinimas", f"misfire_cyl{n}",
        f"Uždegimo praleidimas {n} cilindre (BMW)",
        f"BMW DME užfiksavo degimo praleidimą {ORD[n]} cilindre. "
        f"BMW atitikmuo bendram kodui P030{n}.",
        ["variklis trūkčioja", "mirksi variklio lemputė",
         "galia gali būti apribota"],
        [f"{n} cilindro uždegimo žvakė", f"{n} cilindro ritė",
         f"{n} cilindro purkštukas (N54 dažnai)"],
        [f"sukeisti {n} cilindro ritę su gretimu", "pakeisti žvakes",
         "N54 varikliui patikrinti purkštuką"],
        3, ["N54 (MSD80)"], "N54 kodų sąrašas (spoolstreet.com)",
        aliases=[f"P030{n}"])

add("29D9", BMW_E, "DME", "Uždegimas ir kaitinimas", "misfire_lowfuel",
    "Uždegimo praleidimas esant mažam kuro lygiui bake",
    "Degimo praleidimas užfiksuotas tuo metu, kai bake buvo labai mažai kuro, "
    "todėl kuro siurblys galėjo įsiurbti oro.",
    ["trūkčiojo, kai degė kuro rezervo lemputė", "variklio lemputė"],
    ["važiavimas su beveik tuščiu baku"],
    ["įpilti kuro", "ištrinti klaidą ir stebėti, ar kartojasi"],
    1, ["N54 (MSD80)"], "N54 kodų sąrašas (spoolstreet.com)")

add("P0325", SAE, "DME", "Uždegimas ir kaitinimas", "knock_sensor",
    "Detonacijos jutiklio 1 grandinė (1 cilindrų eilė)",
    "Valdymo blokas negauna tinkamo signalo iš detonacijos jutiklio, todėl "
    "apsaugai vėlina uždegimą.",
    ["silpnesnė trauka", "didesnės sąnaudos", "variklio lemputė"],
    ["pažeistas jutiklio laidas ar jungtis", "sugedęs jutiklis",
     "netinkamas priveržimo momentas"],
    ["patikrinti jungtį ir laidus", "matuoti jutiklio varžą",
     "keičiant laikytis priveržimo momento"],
    2, ["visi benzininiai"], "SAE J2012-DA")

add("P0380", SAE, "DDE", "Uždegimas ir kaitinimas", "glow_plugs",
    "Kaitinimo žvakių grandinė A",
    "Dyzelinio variklio valdymo blokas aptiko kaitinimo žvakių grandinės gedimą.",
    ["sunkiai užsiveda šaltas", "balti dūmai po užvedimo",
     "mirksi kaitinimo spiralės lemputė"],
    ["perdegusi kaitinimo žvakė", "kaitinimo valdymo blokas",
     "pažeisti laidai"],
    ["matuoti kiekvienos žvakės varžą", "patikrinti kaitinimo bloką"],
    1, ["N47", "N57", "B47"], "SAE J2012-DA", related=["P0670"])

add("P0670", SAE, "DDE", "Uždegimas ir kaitinimas", "glow_plugs",
    "Kaitinimo žvakių valdymo bloko grandinė",
    "Sutrikęs ryšys arba valdymas tarp variklio bloko ir kaitinimo žvakių "
    "valdymo bloko.",
    ["sunkiai užsiveda šaltame ore", "kaitinimo lemputė"],
    ["sugedęs kaitinimo valdymo blokas", "jungties korozija", "saugiklis"],
    ["patikrinti saugiklį ir maitinimą", "patikrinti bloko jungtį"],
    1, ["N47", "N57", "B47"], "SAE J2012-DA", related=["P0380"])

# ---------------------------------------------------- Kuro sistema ir mišinys
add("P0171", SAE, "DME", "Kuro sistema ir mišinys", "lean_mixture",
    "Per liesas mišinys (1 cilindrų eilė)",
    "Ilgalaikė kuro korekcija pasiekė ribą: į variklį patenka per daug oro "
    "arba per mažai kuro.",
    ["nelygios laisvosios apsukos", "trūkčiojimas įsibėgėjant",
     "švilpimas iš variklio skyriaus"],
    ["oro nuotėkis (vakuumo žarnos, karterio ventiliacijos vožtuvas)",
     "nešvarus arba sugedęs oro masės matuoklis", "silpnas kuro siurblys",
     "nuotėkis išmetimo kolektoriuje prieš lambda zondą"],
    ["dūmų testu ieškoti oro nuotėkio", "BMW varikliuose patikrinti karterio "
     "ventiliacijos vožtuvą ir alyvos pylimo dangtelį", "patikrinti kuro slėgį"],
    2, ["visi benzininiai"], "SAE J2012-DA", related=["P0174", "P0101"])

add("P0174", SAE, "DME", "Kuro sistema ir mišinys", "lean_mixture",
    "Per liesas mišinys (2 cilindrų eilė)",
    "Antroje cilindrų eilėje kuro korekcija pasiekė ribą dėl per lieso mišinio.",
    ["nelygios apsukos", "silpnesnė trauka"],
    ["oro nuotėkis", "oro masės matuoklis", "kuro slėgis"],
    ["jei kartu yra P0171, ieškoti bendros priežasties: oro nuotėkio arba "
     "kuro slėgio"],
    2, ["V8 ir V12 benzininiai (N62, N63)"], "SAE J2012-DA", related=["P0171"])

add("P0172", SAE, "DME", "Kuro sistema ir mišinys", "rich_mixture",
    "Per riebus mišinys (1 cilindrų eilė)",
    "Kuro korekcija pasiekė ribą, nes mišinyje per daug kuro.",
    ["benzino kvapas išmetamosiose dujose", "juodi dūmai",
     "padidėjusios kuro sąnaudos"],
    ["nesandarus purkštukas", "per didelis kuro slėgis",
     "sugedęs lambda zondas", "užsikimšęs oro filtras"],
    ["patikrinti purkštukų sandarumą", "patikrinti lambda zondo signalą"],
    2, ["visi benzininiai"], "SAE J2012-DA", related=["P0175"])

add("P0175", SAE, "DME", "Kuro sistema ir mišinys", "rich_mixture",
    "Per riebus mišinys (2 cilindrų eilė)",
    "Antroje cilindrų eilėje mišinyje per daug kuro.",
    ["benzino kvapas", "didelės sąnaudos"],
    ["purkštukai", "lambda zondas", "kuro slėgio reguliavimas"],
    ["patikrinti, ar kartu nėra P0172"],
    2, ["V8 ir V12 benzininiai (N62, N63)"], "SAE J2012-DA", related=["P0172"])

add("P2096", SAE, "DME", "Kuro sistema ir mišinys", "lean_mixture",
    "Korekcija po katalizatoriaus: per liesas (1 eilė)",
    "Antrasis lambda zondas už katalizatoriaus rodo, kad mišinys liesas, ir "
    "papildoma korekcija pasiekė ribą.",
    ["dažnai be juntamų simptomų", "variklio lemputė"],
    ["nuotėkis išmetimo sistemoje", "senstantis pirmasis lambda zondas",
     "oro nuotėkis įsiurbime"],
    ["patikrinti išmetimo sistemos sandarumą prieš zondus",
     "palyginti abiejų zondų signalus"],
    1, ["visi benzininiai"], "SAE J2012-DA")

add("P2097", SAE, "DME", "Kuro sistema ir mišinys", "rich_mixture",
    "Korekcija po katalizatoriaus: per riebus (1 eilė)",
    "Antrasis lambda zondas už katalizatoriaus rodo riebų mišinį.",
    ["dažnai be simptomų", "kartais sieros kvapas"],
    ["lambda zondas", "nesandarūs purkštukai", "katalizatoriaus būklė"],
    ["patikrinti lambda zondų signalus"],
    1, ["visi benzininiai"], "SAE J2012-DA")

add("P0087", SAE, "DME/DDE", "Kuro sistema ir mišinys", "fuel_low_pressure",
    "Per žemas kuro slėgis rampoje",
    "Kuro slėgis aukšto slėgio rampoje yra mažesnis už reikalingą.",
    ["sunkiai užsiveda", "trūkčioja spaudžiant akceleratorių",
     "variklio galia sumažinta"],
    ["silpnas žemo slėgio kuro siurblys bake", "aukšto slėgio kuro siurblys",
     "užsikimšęs kuro filtras", "slėgio jutiklis"],
    ["matuoti žemo slėgio sistemą prieš keičiant aukšto slėgio siurblį",
     "patikrinti kuro filtrą"],
    3, ["N54", "N55", "N20", "N47", "B47"], "SAE J2012-DA",
    related=["29DC", "29F2"])

add("P0088", SAE, "DME/DDE", "Kuro sistema ir mišinys", "fuel_high_pressure",
    "Per aukštas kuro slėgis rampoje",
    "Kuro slėgis rampoje viršija leistiną ribą.",
    ["nelygus darbas", "galia sumažinta", "kartais užgęsta"],
    ["slėgio reguliavimo vožtuvas", "rampos slėgio jutiklis",
     "valdymo bloko programinė įranga"],
    ["patikrinti rampos slėgio jutiklio signalą",
     "patikrinti slėgio reguliavimo vožtuvą"],
    2, ["N54", "N55", "N47", "B47"], "SAE J2012-DA")

add("29DC", BMW_E, "DME", "Kuro sistema ir mišinys", "fuel_low_pressure",
    "Purškimo išjungimas cilindre: per žemas aukšto slėgio sistemos slėgis",
    "DME išjungė purškimą, nes aukšto slėgio kuro sistemoje slėgis per mažas. "
    "Dažnai kartu būna 2FBF, 29F1, 29F2 ir uždegimo praleidimų kodai.",
    ["ilgai sukasi starteris", "trūkčioja ir dingsta galia",
     "pranešimas apie sumažintą variklio galią"],
    ["aukšto slėgio kuro siurblys (HPFP)", "žemo slėgio siurblys bake",
     "slėgio jutiklis ar jo laidai"],
    ["vykdyti BMW aukšto slėgio sistemos testą", "išmatuoti žemo slėgio "
     "sistemą manometru", "patikrinti, ar DME programinė įranga atnaujinta"],
    3, ["N54"], "NHTSA PE08032 / BMW SI dėl HPFP", related=["2FBF", "29F2", "29F1", "P0087"])

add("2FBF", BMW_E, "DME", "Kuro sistema ir mišinys", "fuel_low_pressure",
    "Kuro slėgis leidžiant purškimą: per žemas",
    "Užvedimo metu, kai DME leidžia pradėti purškimą, kuro slėgis buvo per mažas.",
    ["ilgai užsiveda", "ypač užvedant karštą variklį"],
    ["aukšto slėgio kuro siurblys", "DME programinė įranga",
     "žemo slėgio sistema"],
    ["atnaujinti DME programinę įrangą", "patikrinti HPFP pagal BMW testą"],
    2, ["N54"], "BMW SI B12 55 06; NHTSA PE08032", related=["29DC"])

add("29F1", BMW_E, "DME", "Kuro sistema ir mišinys", "fuel_low_pressure",
    "Aukštas kuro slėgis: signalas netikėtinas",
    "Aukšto slėgio jutiklio rodmuo neatitinka laukiamo pagal darbo režimą.",
    ["trūkčiojimas", "sunkus užvedimas"],
    ["aukšto slėgio jutiklis", "HPFP", "laidai"],
    ["patikrinti jutiklio jungtį", "vykdyti aukšto slėgio testą"],
    2, ["N54"], "NHTSA PE08032", related=["29DC", "29F2"])

add("29F2", BMW_E, "DME", "Kuro sistema ir mišinys", "fuel_low_pressure",
    "Aukštas kuro slėgis: slėgis nukrito žemiau ribos",
    "Slėgis aukšto slėgio rampoje nukrito žemiau leistinos ribos.",
    ["galia sumažinta", "trūkčioja spaudžiant gazą"],
    ["žemo slėgio siurblys bake", "aukšto slėgio siurblys"],
    ["pirma patikrinti žemo slėgio pusę, tada HPFP"],
    3, ["N54"], "NHTSA PE08032", related=["29DC"])

add("2AAF", BMW_E, "DME", "Kuro sistema ir mišinys", "fuel_low_pressure",
    "Kuro siurblio valdymo tikėtinumas: integralinė dalis už ribų",
    "Kuro siurblio valdymo reguliatoriaus integralinė dalis išėjo už ribų. "
    "Jei tai vienintelis kodas, BMW nurodo, kad tai dažnai DME jautrumas, o ne "
    "žemo slėgio sistemos gedimas.",
    ["dažnai be simptomų", "kartais kartu su uždegimo praleidimais"],
    ["DME diagnostikos jautrumas", "žemo slėgio kuro sistema (tik jei yra kitų kodų)"],
    ["jei tai vienintelis kodas, dalių nekeisti", "jei kartu yra 29DC ar "
     "uždegimo kodai, diagnozuoti kuro sistemą"],
    1, ["N54"], "BMW SI B13 05 09", related=["29DC"])

add("P0201", SAE, "DME/DDE", "Kuro sistema ir mišinys", "injector_cyl1",
    "Purkštuko grandinė / atvira grandinė, 1 cilindras", "", [], [], [], 3,
    ["visi"], "SAE J2012-DA")
for n in range(2, 7):
    add(f"P020{n}", SAE, "DME/DDE", "Kuro sistema ir mišinys", f"injector_cyl{n}",
        f"Purkštuko grandinė / atvira grandinė, {n} cilindras", "", [], [], [], 3,
        ["visi"], "SAE J2012-DA")
for e in KB:
    if e["concept"].startswith("injector_cyl"):
        n = int(e["concept"][-1])
        e["description"] = (f"Valdymo blokas aptiko {ORD_GEN[n]} cilindro purkštuko "
                            f"elektros grandinės gedimą: nutrūkęs laidas, "
                            f"trumpasis jungimas arba sugedusi apvija.")
        e["symptoms"] = [f"{n} cilindras nedirba", "variklis dreba",
                         "variklio lemputė", "silpna trauka"]
        e["causes"] = [f"{n} cilindro purkštuko jungtis", "pažeistas laidas",
                       "sugedęs purkštukas"]
        e["actions"] = ["patikrinti jungtį", "matuoti purkštuko varžą",
                        "patikrinti laidus iki valdymo bloko"]
        e["related"] = [f"P030{n}"]

# ------------------------------------------------ Oro tiekimas ir pripūtimas
add("P0101", SAE, "DME/DDE", "Oro tiekimas ir pripūtimas", "maf",
    "Oro masės matuoklio (MAF) diapazonas / veikimas",
    "Oro masės matuoklio signalas neatitinka pagal apsukas ir apkrovą "
    "apskaičiuoto oro kiekio.",
    ["silpna trauka", "trūkčioja", "dyzelyje juodi dūmai"],
    ["nešvarus matuoklis", "oro nuotėkis po matuoklio", "užsikimšęs oro filtras"],
    ["patikrinti oro žarnas tarp matuoklio ir droselio",
     "palyginti matuoklio rodmenis su norma"],
    2, ["visi"], "SAE J2012-DA", related=["P0171"])
add("P0102", SAE, "DME/DDE", "Oro tiekimas ir pripūtimas", "maf",
    "Oro masės matuoklio (MAF) grandinė: žemas signalas",
    "Oro masės matuoklio signalas per žemas arba jo nėra.",
    ["užgęsta po užvedimo", "silpna trauka", "avarinis režimas"],
    ["atjungta jungtis", "nutrūkęs laidas", "sugedęs matuoklis"],
    ["patikrinti jungtį ir maitinimą", "matuoti signalo įtampą"],
    2, ["visi"], "SAE J2012-DA")
add("P0103", SAE, "DME/DDE", "Oro tiekimas ir pripūtimas", "maf",
    "Oro masės matuoklio (MAF) grandinė: aukštas signalas",
    "Oro masės matuoklio signalas per aukštas.",
    ["nelygus darbas", "riebus mišinys"],
    ["trumpasis jungimas į maitinimą", "sugedęs matuoklis"],
    ["patikrinti laidus", "pakeisti matuoklį"],
    2, ["visi"], "SAE J2012-DA")
add("P0106", SAE, "DME", "Oro tiekimas ir pripūtimas", "map_sensor",
    "Įsiurbimo kolektoriaus slėgio (MAP) jutiklio diapazonas / veikimas",
    "Įsiurbimo kolektoriaus slėgio jutiklio rodmuo netikėtinas.",
    ["nelygios apsukos", "silpna trauka"],
    ["jutiklis", "vakuumo nuotėkis", "laidai"],
    ["patikrinti jutiklio rodmenį išjungus variklį (turi būti artimas "
     "atmosferos slėgiui)"],
    2, ["visi benzininiai"], "SAE J2012-DA")
add("195002", BMW_F, "DME", "Oro tiekimas ir pripūtimas", "map_sensor",
    "Diferencinio slėgio (įsiurbimo kolektoriaus slėgio) jutiklis",
    "N20 ir N26 varikliuose užfiksuotas įsiurbimo kolektoriaus slėgio jutiklio "
    "gedimas.",
    ["variklio lemputė", "kartais galia sumažinta"],
    ["įsiurbimo kolektoriaus slėgio jutiklis"],
    ["vykdyti testą ISTA programa", "pakeisti jutiklį pagal BMW nurodymą"],
    2, ["N20", "N26"], "BMW SI B12 01 15")
add("P0113", SAE, "DME/DDE", "Oro tiekimas ir pripūtimas", "iat",
    "Įsiurbiamo oro temperatūros jutiklis: aukštas signalas",
    "Įsiurbiamo oro temperatūros jutiklio signalas per aukštas, dažniausiai "
    "dėl atviros grandinės.",
    ["dažnai be simptomų", "sunkesnis užvedimas šaltame ore"],
    ["atjungta jungtis", "nutrūkęs laidas", "sugedęs jutiklis"],
    ["patikrinti jungtį", "palyginti rodmenį su lauko temperatūra"],
    1, ["visi"], "SAE J2012-DA")
add("P0234", SAE, "DME/DDE", "Oro tiekimas ir pripūtimas", "overboost",
    "Turbokompresoriaus perpūtimas",
    "Pripūtimo slėgis viršijo leistiną ribą.",
    ["staiga dingsta trauka važiuojant", "įsijungia avarinis režimas"],
    ["užstrigęs apėjimo vožtuvas (wastegate)", "valdymo vožtuvas",
     "slėgio jutiklis", "programinės įrangos keitimai (tiuningas)"],
    ["patikrinti wastegate valdymą", "patikrinti vakuumo žarnas"],
    2, ["N54", "N55", "N20", "N47", "B47"], "SAE J2012-DA")
add("P0299", SAE, "DME/DDE", "Oro tiekimas ir pripūtimas", "underboost",
    "Turbokompresoriaus nepakankamas pripūtimas",
    "Pripūtimo slėgis mažesnis už reikiamą.",
    ["nėra traukos", "švilpimas", "galia sumažinta"],
    ["oro nuotėkis tarp turbinos ir variklio (interkulerio žarnos)",
     "nusidėvėjęs turbokompresorius", "wastegate vožtuvas", "vakuumo sistema"],
    ["dūmų testu tikrinti pripūtimo traktą", "patikrinti wastegate"],
    2, ["N54", "N55", "N20", "N47", "B47"], "SAE J2012-DA",
    related=["30FF", "2C57"])
add("30FF", BMW_E, "DME", "Oro tiekimas ir pripūtimas", "underboost",
    "Turbokompresorius: per žemas pripūtimo slėgis",
    "N54 variklio DME nustatė, kad pripūtimo slėgis nepasiekia tikslinio.",
    ["silpna trauka", "nelygios apsukos", "barška wastegate"],
    ["wastegate vožtuvų tarpai", "boost valdymo solenoidai", "oro nuotėkis",
     "slėgio jutiklis"],
    ["dūmų testas", "patikrinti boost solenoidus", "patikrinti wastegate"],
    2, ["N54"], "bendruomenės šaltinis (bmwtuning.co), ne BMW SI",
    related=["P0299"])
add("2C57", BMW_E, "DME", "Oro tiekimas ir pripūtimas", "underboost",
    "Pripūtimo slėgio reguliavimas: slėgis per žemas (tikėtinumas)",
    "N55 DME nustatė, kad realus pripūtimo slėgis per žemas, ir gali įjungti "
    "avarinį režimą.",
    ["avarinis režimas", "galia sumažinta"],
    ["nuotėkis pripūtimo trakte", "wastegate", "turbokompresorius"],
    ["pirmiausia diagnozuoti kitus DME kodus (kuro slėgis, alkūninio veleno "
     "jutiklis)", "dūmų testas"],
    2, ["N55"], "BMW SI B12 16 11", aliases=["120308"])
add("120308", BMW_F, "DME", "Oro tiekimas ir pripūtimas", "underboost",
    "Pripūtimo slėgio reguliavimas: slėgis per žemas (F serija)",
    "F serijos N55 atitikmuo kodui 2C57.",
    ["avarinis režimas", "galia sumažinta"],
    ["nuotėkis pripūtimo trakte", "wastegate", "turbokompresorius"],
    ["dūmų testas", "patikrinti kitus DME kodus"],
    2, ["N55"], "BMW SI B12 16 11", aliases=["2C57"])
add("3100", BMW_E, "DME", "Oro tiekimas ir pripūtimas", "underboost",
    "Pripūtimo reguliavimas išjungtas: slėgio kėlimas uždraustas",
    "Antrinis N54 kodas: DME uždraudė kelti pripūtimo slėgį, dažniausiai po "
    "VANOS gedimo.",
    ["labai silpna trauka", "galia sumažinta"],
    ["pirminis gedimas kitoje sistemoje (dažniausiai VANOS 2A82 / 2A87)"],
    ["diagnozuoti pirminį kodą, tada ištrinti 3100"],
    2, ["N54"], "BMW SI B11 02 08", related=["2A82", "2A87"])
add("P0045", SAE, "DME/DDE", "Oro tiekimas ir pripūtimas", "boost_control_electrical",
    "Turbokompresoriaus pripūtimo valdymo grandinė A / atvira grandinė",
    "Aptiktas pripūtimo valdymo vožtuvo (solenoido) elektros grandinės gedimas.",
    ["galia sumažinta", "nėra pripūtimo"],
    ["solenoido jungtis", "laidai", "sugedęs solenoidas"],
    ["matuoti solenoido varžą", "patikrinti jungtį"],
    2, ["N54", "N55", "N47"], "SAE J2012-DA")
add("2ABC", BMW_E, "DME", "Oro tiekimas ir pripūtimas", "boost_control_electrical",
    "Pripūtimo slėgio jutiklis: elektros gedimas",
    "Pripūtimo slėgio jutiklio elektros grandinės gedimas.",
    ["galia sumažinta", "netolygus pripūtimas"],
    ["jutiklio jungtis", "laidai", "sugedęs jutiklis"],
    ["patikrinti jungtį", "patikrinti 5 V maitinimą"],
    2, ["N54"], "N54 kodų sąrašas (spoolstreet.com)")
add("P0505", SAE, "DME", "Oro tiekimas ir pripūtimas", "idle",
    "Laisvųjų apsukų valdymo sistema",
    "Laisvosios apsukos nesilaiko tikslinės reikšmės.",
    ["apsukos šokinėja", "užgęsta sustojus", "per aukštos laisvosios apsukos"],
    ["nešvari droselinė sklendė", "oro nuotėkis", "laisvųjų apsukų vožtuvas"],
    ["išvalyti droselį ir atlikti adaptaciją", "ieškoti oro nuotėkio"],
    1, ["visi benzininiai"], "SAE J2012-DA")

# ---------------------------------------------- Skirstymo velenai ir VANOS
add("P0010", SAE, "DME", "Skirstymo velenai ir VANOS", "intake_vanos",
    "Įsiurbimo skirstymo veleno reguliatoriaus grandinė (1 eilė)",
    "Įsiurbimo veleno reguliavimo (VANOS) solenoido elektros grandinės gedimas.",
    ["nelygios laisvosios apsukos", "silpna trauka apačioje"],
    ["VANOS solenoido jungtis", "sugedęs solenoidas", "laidai"],
    ["matuoti solenoido varžą", "patikrinti jungtį"],
    2, ["visi benzininiai"], "SAE J2012-DA")
add("P0011", SAE, "DME", "Skirstymo velenai ir VANOS", "intake_vanos",
    "Įsiurbimo velenas per daug paankstintas arba sistemos veikimas (1 eilė)",
    "Įsiurbimo skirstymo veleno padėtis neatitinka tikslinės: velenas per "
    "daug paankstintas arba reguliatorius nespėja.",
    ["nelygios apsukos", "silpna trauka", "variklio lemputė"],
    ["sena ar netinkama alyva", "užsikimšęs VANOS solenoido filtras",
     "VANOS mechanizmas", "ištempta grandinė"],
    ["patikrinti alyvos lygį ir būklę", "išvalyti arba pakeisti VANOS solenoidą"],
    2, ["visi benzininiai"], "SAE J2012-DA")
add("P0012", SAE, "DME", "Skirstymo velenai ir VANOS", "intake_vanos",
    "Įsiurbimo velenas per daug pavėlintas (1 eilė)",
    "Įsiurbimo skirstymo velenas lieka pavėlintoje padėtyje.",
    ["silpna trauka", "nelygios apsukos"],
    ["VANOS solenoidas", "alyvos slėgis", "VANOS mechanizmas"],
    ["patikrinti alyvą", "patikrinti solenoidą"],
    2, ["visi benzininiai"], "SAE J2012-DA")
add("P0013", SAE, "DME", "Skirstymo velenai ir VANOS", "exhaust_vanos",
    "Išmetimo skirstymo veleno reguliatoriaus grandinė (1 eilė)",
    "Išmetimo veleno VANOS solenoido elektros grandinės gedimas.",
    ["nelygios apsukos", "silpna trauka"],
    ["solenoido jungtis", "sugedęs solenoidas"],
    ["matuoti solenoido varžą"],
    2, ["visi benzininiai"], "SAE J2012-DA")
add("P0014", SAE, "DME", "Skirstymo velenai ir VANOS", "exhaust_vanos",
    "Išmetimo velenas per daug paankstintas arba sistemos veikimas (1 eilė)",
    "Išmetimo skirstymo veleno padėtis neatitinka tikslinės.",
    ["nelygios apsukos", "silpna trauka"],
    ["alyvos būklė", "VANOS solenoidas", "VANOS mechanizmas"],
    ["patikrinti alyvą", "sukeisti įsiurbimo ir išmetimo solenoidus vietomis "
     "ir stebėti, ar gedimas persikelia"],
    2, ["visi benzininiai"], "SAE J2012-DA")
add("P0015", SAE, "DME", "Skirstymo velenai ir VANOS", "exhaust_vanos",
    "Išmetimo velenas per daug pavėlintas (1 eilė)",
    "Išmetimo skirstymo velenas lieka pavėlintas. MSV80 DME (N51/N52) šį gedimą "
    "kaupia kaip 2A87.",
    ["silpna trauka", "nelygios apsukos", "variklio lemputė"],
    ["VANOS solenoidas", "išmetimo VANOS mechanizmas",
     "išmetimo veleno padėties jutiklis"],
    ["sukeisti solenoidus vietomis", "jei gedimas lieka, tikrinti jutiklį ir "
     "VANOS mechanizmą"],
    2, ["N51", "N52"], "SAE J2012-DA; e90post.com (MSV80 atitikmuo)",
    aliases=["2A87"])
add("2A82", BMW_E, "DME", "Skirstymo velenai ir VANOS", "intake_vanos",
    "VANOS įsiurbimas: užstrigęs mechaniškai",
    "Įsiurbimo velenas vėluoja arba nepasiekia tikslinės padėties. DME gali "
    "apriboti galią ir parodyti pranešimą; N54 varikliui kartu gali būti 3100.",
    ["sumažinta galia", "pranešimas prietaisų skydelyje",
     "po variklio išjungimo ir užvedimo dažnai vėl veikia normaliai"],
    ["VANOS solenoidas", "alyvos tiekimas į VANOS",
     "guolių juosta ir stačiakampiai žiedai ant veleno"],
    ["atlikti BMW testo planą", "keisti VANOS solenoidus, alyvą ir filtrą",
     "velenų nekeisti: BMW nurodo keisti tik guolių juostą ir žiedus, jei reikia"],
    2, ["N52", "N54"], "BMW SI B11 02 08", related=["3100"])
add("2A87", BMW_E, "DME", "Skirstymo velenai ir VANOS", "exhaust_vanos",
    "VANOS išmetimas: užstrigęs mechaniškai",
    "Išmetimo velenas vėluoja arba nepasiekia tikslinės padėties. MSV80 DME "
    "šis kodas atitinka P0015.",
    ["sumažinta galia", "pranešimas prietaisų skydelyje",
     "nelygios apsukos"],
    ["VANOS solenoidas", "alyvos tiekimas į VANOS", "išmetimo VANOS mechanizmas"],
    ["atlikti BMW testo planą", "keisti VANOS solenoidus, alyvą ir filtrą"],
    2, ["N52", "N54"], "BMW SI B11 02 08", related=["3100"],
    aliases=["P0015"])
add("2A7C", BMW_E, "DME", "Skirstymo velenai ir VANOS", "intake_vanos",
    "VANOS įsiurbimas: šalto užvedimo metu",
    "Šalto užvedimo metu įsiurbimo VANOS nepasiekė reikiamos padėties.",
    ["barškesys po šalto užvedimo", "nelygios apsukos šaltam varikliui"],
    ["VANOS mechanizmas", "alyvos klampumas", "VANOS solenoidas"],
    ["patikrinti alyvos specifikaciją", "patikrinti VANOS mechanizmą"],
    2, ["E serijos benzininiai"], "BMW SI B12 14 12")
add("2A7A", BMW_E, "DME", "Skirstymo velenai ir VANOS", "exhaust_vanos",
    "VANOS išmetimas: šalto užvedimo metu",
    "Šalto užvedimo metu išmetimo VANOS nepasiekė reikiamos padėties.",
    ["barškesys po šalto užvedimo", "nelygios apsukos šaltam varikliui"],
    ["VANOS mechanizmas", "alyvos klampumas", "VANOS solenoidas"],
    ["patikrinti alyvą", "patikrinti išmetimo VANOS mechanizmą"],
    2, ["E serijos benzininiai"], "BMW SI B12 14 12")
add("2D5A", BMW_E, "DME", "Skirstymo velenai ir VANOS", "intake_vanos",
    "VANOS įsiurbimas: valdymo klaida, velenas užstrigęs",
    "DME nustatė, kad įsiurbimo velenas užstrigęs ir nereaguoja į valdymą.",
    ["variklio lemputė", "galia sumažinta"],
    ["sugedęs VANOS mechanizmas", "atsilaisvinę ar nutrūkę VANOS varžtai"],
    ["patikrinti VANOS mechanizmo varžtus", "keisti VANOS mechanizmą"],
    2, ["E serijos benzininiai"], "BMW SI B12 14 12; SI B12 15 13",
    aliases=["130104"])
add("2D5B", BMW_E, "DME", "Skirstymo velenai ir VANOS", "intake_vanos",
    "VANOS įsiurbimas: valdymo klaida, padėtis nepasiekta",
    "Įsiurbimo velenas nepasiekia tikslinės padėties.",
    ["variklio lemputė", "nelygus darbas"],
    ["VANOS mechanizmas", "solenoidas", "alyvos slėgis"],
    ["vykdyti ISTA testą", "patikrinti VANOS mechanizmą"],
    2, ["E serijos benzininiai"], "BMW SI B12 14 12", aliases=["130108"])
add("2D60", BMW_E, "DME", "Skirstymo velenai ir VANOS", "exhaust_vanos",
    "VANOS išmetimas: valdymo klaida, velenas užstrigęs",
    "Išmetimo velenas užstrigęs ir nereaguoja į valdymą.",
    ["variklio lemputė", "galia sumažinta"],
    ["sugedęs VANOS mechanizmas", "atsilaisvinę VANOS varžtai"],
    ["patikrinti VANOS varžtus", "keisti išmetimo VANOS mechanizmą"],
    2, ["E serijos benzininiai"], "BMW SI B12 14 12", aliases=["130304"])
add("2D61", BMW_E, "DME", "Skirstymo velenai ir VANOS", "exhaust_vanos",
    "VANOS išmetimas: valdymo klaida, padėtis nepasiekta",
    "Išmetimo velenas nepasiekia tikslinės padėties.",
    ["variklio lemputė", "nelygus darbas"],
    ["VANOS mechanizmas", "solenoidas"],
    ["vykdyti ISTA testą"],
    2, ["E serijos benzininiai"], "BMW SI B12 14 12", aliases=["130308"])
add("130104", BMW_F, "DME", "Skirstymo velenai ir VANOS", "intake_vanos",
    "VANOS įsiurbimas: valdymo klaida, velenas užstrigęs (F serija)",
    "F serijos atitikmuo kodui 2D5A.",
    ["variklio lemputė", "galia sumažinta"],
    ["VANOS mechanizmas", "VANOS varžtai"],
    ["keisti VANOS mechanizmą pagal BMW instrukciją 11 36 046"],
    2, ["F serija (pvz. F10, F25, F30)"], "BMW SI B12 15 13", aliases=["2D5A"])
add("130108", BMW_F, "DME", "Skirstymo velenai ir VANOS", "intake_vanos",
    "VANOS įsiurbimas: valdymo klaida, padėtis nepasiekta (F serija)",
    "F serijos atitikmuo kodui 2D5B.",
    ["variklio lemputė", "nelygus darbas", "galia sumažinta"],
    ["VANOS solenoidas", "VANOS mechanizmas", "alyvos tiekimas"],
    ["vykdyti ISTA testą", "keisti solenoidą arba mechanizmą"],
    2, ["F serija (pvz. F10, F25, F30)"], "BMW SI B11 02 08; SI B12 15 13",
    aliases=["2D5B"])
add("130304", BMW_F, "DME", "Skirstymo velenai ir VANOS", "exhaust_vanos",
    "VANOS išmetimas: valdymo klaida, velenas užstrigęs (F serija)",
    "F serijos atitikmuo kodui 2D60.",
    ["variklio lemputė", "galia sumažinta"],
    ["VANOS mechanizmas", "VANOS varžtai"],
    ["keisti išmetimo VANOS mechanizmą"],
    2, ["F serija (pvz. F10, F25, F30)"], "BMW SI B12 15 13", aliases=["2D60"])
add("130308", BMW_F, "DME", "Skirstymo velenai ir VANOS", "exhaust_vanos",
    "VANOS išmetimas: valdymo klaida, padėtis nepasiekta (F serija)",
    "F serijos atitikmuo kodui 2D61.",
    ["variklio lemputė", "nelygus darbas"],
    ["VANOS solenoidas", "VANOS mechanizmas"],
    ["vykdyti ISTA testą"],
    2, ["F serija (pvz. F10, F25, F30)"], "BMW SI B11 02 08; SI B12 15 13",
    aliases=["2D61"])
add("P0016", SAE, "DME/DDE", "Skirstymo velenai ir VANOS", "timing_chain",
    "Alkūninio ir skirstymo veleno padėčių nesutapimas (1 eilė, jutiklis A)",
    "Alkūninio ir skirstymo velenų signalų tarpusavio padėtis išėjo iš "
    "leistinų ribų.",
    ["barškesys užvedant", "sunkus užvedimas", "silpna trauka"],
    ["ištempta skirstymo grandinė", "grandinės įtempėjas",
     "jutiklio gedimas", "netiksliai sumontuoti velenai po remonto"],
    ["nedelsiant tikrinti grandinės ištempimą", "N47 ir N20 varikliuose "
     "grandinės gedimas gali sugadinti variklį"],
    3, ["N47", "N20", "visi"], "SAE J2012-DA")
add("P0340", SAE, "DME/DDE", "Skirstymo velenai ir VANOS", "cam_sensor",
    "Skirstymo veleno padėties jutiklio grandinė A (1 eilė)",
    "Valdymo blokas negauna tinkamo skirstymo veleno padėties jutiklio signalo.",
    ["ilgai užsiveda", "kartais užgęsta", "variklio lemputė"],
    ["sugedęs jutiklis", "alyva jungtyje", "laidai"],
    ["patikrinti jungtį (ar nėra alyvos)", "pakeisti jutiklį"],
    2, ["visi"], "SAE J2012-DA")
add("2A9A", BMW_E, "DME", "Skirstymo velenai ir VANOS", "cam_sensor",
    "Įsiurbimo skirstymo veleno jutiklis: signalas",
    "Įsiurbimo skirstymo veleno jutiklio signalo gedimas.",
    ["ilgai užsiveda", "nelygus darbas"],
    ["jutiklis", "jungtis", "laidai"],
    ["patikrinti jungtį", "pakeisti jutiklį"],
    2, ["N54"], "N54 kodų sąrašas (spoolstreet.com)")
add("2AA1", BMW_E, "DME", "Skirstymo velenai ir VANOS", "cam_sensor",
    "Išmetimo skirstymo veleno jutiklis: signalas",
    "Išmetimo skirstymo veleno jutiklio signalo gedimas.",
    ["ilgai užsiveda", "nelygus darbas"],
    ["jutiklis", "jungtis", "laidai"],
    ["patikrinti jungtį", "pakeisti jutiklį"],
    2, ["N54"], "N54 kodų sąrašas (spoolstreet.com)")
add("2D9F", BMW_E, "DME", "Skirstymo velenai ir VANOS", "cam_sensor",
    "Įsiurbimo skirstymo veleno jutiklis: signalas netikėtinas",
    "Įsiurbimo veleno jutiklio signalas neatitinka alkūninio veleno signalo.",
    ["ilgai užsiveda", "variklio lemputė"],
    ["jutiklis", "VANOS mechanizmas", "jutiklio ratas"],
    ["vykdyti ISTA testą"],
    2, ["E serijos benzininiai"], "BMW SI B12 14 12")
add("2DA1", BMW_E, "DME", "Skirstymo velenai ir VANOS", "cam_sensor",
    "Išmetimo skirstymo veleno jutiklis: signalas netikėtinas",
    "Išmetimo veleno jutiklio signalas neatitinka alkūninio veleno signalo.",
    ["ilgai užsiveda", "variklio lemputė"],
    ["jutiklis", "VANOS mechanizmas"],
    ["vykdyti ISTA testą"],
    2, ["E serijos benzininiai"], "BMW SI B12 14 12")
add("P0335", SAE, "DME/DDE", "Skirstymo velenai ir VANOS", "crank_sensor",
    "Alkūninio veleno padėties jutiklio grandinė A",
    "Nėra arba netinkamas alkūninio veleno padėties jutiklio signalas.",
    ["variklis neužsiveda", "staiga užgęsta važiuojant",
     "tachometras nerodo apsukų sukant starteriu"],
    ["sugedęs jutiklis", "pažeisti laidai", "pažeistas jutiklio ratas"],
    ["patikrinti jutiklio signalą", "pakeisti jutiklį"],
    3, ["visi"], "SAE J2012-DA")

# ---------------------------------------------- Išmetimas ir emisijos
add("P0420", SAE, "DME", "Išmetimas ir emisijos", "catalyst",
    "Katalizatoriaus efektyvumas žemiau ribos (1 eilė)",
    "Lambda zondas už katalizatoriaus rodo, kad katalizatorius nebesaugo "
    "pakankamai deguonies, t. y. blogai valo išmetamąsias dujas.",
    ["dažnai be juntamų simptomų", "sieros (supuvusių kiaušinių) kvapas",
     "nepraeina techninės apžiūros"],
    ["susidėvėjęs katalizatorius", "sugedęs antrasis lambda zondas",
     "nuotėkis išmetime", "ilgalaikiai uždegimo praleidimai"],
    ["pirmiausia sutvarkyti uždegimo ir mišinio kodus",
     "patikrinti antrojo zondo signalą"],
    1, ["visi benzininiai"], "SAE J2012-DA", related=["P0430"])
add("P0430", SAE, "DME", "Išmetimas ir emisijos", "catalyst",
    "Katalizatoriaus efektyvumas žemiau ribos (2 eilė)",
    "Antros cilindrų eilės katalizatorius blogai valo išmetamąsias dujas.",
    ["dažnai be simptomų", "nepraeina techninės apžiūros"],
    ["katalizatorius", "lambda zondas", "nuotėkis išmetime"],
    ["patikrinti zondus ir išmetimo sandarumą"],
    1, ["6 cilindrų su dviem katalizatoriais, V8"], "SAE J2012-DA",
    related=["P0420"])
add("P0030", SAE, "DME", "Išmetimas ir emisijos", "o2_sensor",
    "Lambda zondo šildymo valdymo grandinė (1 eilė, 1 zondas)",
    "Pirmojo lambda zondo šildytuvo grandinės gedimas.",
    ["dažnai be simptomų", "didesnės sąnaudos šaltam varikliui"],
    ["sugedęs zondo šildytuvas", "saugiklis", "laidai"],
    ["patikrinti saugiklį", "matuoti šildytuvo varžą", "pakeisti zondą"],
    1, ["visi benzininiai"], "SAE J2012-DA")
add("P0130", SAE, "DME", "Išmetimas ir emisijos", "o2_sensor",
    "Lambda zondo grandinė (1 eilė, 1 zondas)",
    "Pirmojo lambda zondo signalas neteisingas arba jo nėra.",
    ["padidėjusios sąnaudos", "nelygus darbas"],
    ["sugedęs zondas", "laidai", "nuotėkis išmetime prieš zondą"],
    ["patikrinti zondo signalą", "pakeisti zondą"],
    1, ["visi benzininiai"], "SAE J2012-DA")
add("P0133", SAE, "DME", "Išmetimas ir emisijos", "o2_sensor",
    "Lambda zondas lėtai reaguoja (1 eilė, 1 zondas)",
    "Pirmasis lambda zondas per lėtai reaguoja į mišinio pokyčius.",
    ["padidėjusios sąnaudos"],
    ["pasenęs zondas", "užterštas zondas"],
    ["pakeisti zondą"],
    1, ["visi benzininiai"], "SAE J2012-DA")
add("P0134", SAE, "DME", "Išmetimas ir emisijos", "o2_sensor",
    "Lambda zondas: nėra aktyvumo (1 eilė, 1 zondas)",
    "Pirmojo lambda zondo signalas nekinta.",
    ["padidėjusios sąnaudos", "variklio lemputė"],
    ["sugedęs zondas", "nutrūkęs laidas", "neveikia šildytuvas"],
    ["patikrinti laidus ir šildytuvą", "pakeisti zondą"],
    1, ["visi benzininiai"], "SAE J2012-DA")
add("P0442", SAE, "DME", "Išmetimas ir emisijos", "evap",
    "Garų surinkimo sistema: nedidelis nuotėkis",
    "Kuro garų surinkimo (EVAP) sistemoje aptiktas nedidelis nuotėkis.",
    ["jokių važiavimo simptomų", "kartais kuro kvapas"],
    ["nesandarus bako dangtelis", "įtrūkusi žarna", "nuotėkio diagnostikos modulis"],
    ["patikrinti bako dangtelį ir jo tarpinę", "dūmų testas"],
    1, ["visi benzininiai"], "SAE J2012-DA")
add("P0455", SAE, "DME", "Išmetimas ir emisijos", "evap",
    "Garų surinkimo sistema: didelis nuotėkis",
    "EVAP sistemoje aptiktas didelis nuotėkis.",
    ["kuro kvapas", "variklio lemputė"],
    ["neuždarytas bako dangtelis", "nukritusi žarna", "anglies filtras"],
    ["užsukti dangtelį ir ištrinti klaidą", "dūmų testas"],
    1, ["visi benzininiai"], "SAE J2012-DA")
add("P0456", SAE, "DME", "Išmetimas ir emisijos", "evap",
    "Garų surinkimo sistema: labai mažas nuotėkis",
    "EVAP sistemoje aptiktas labai mažas nuotėkis.",
    ["jokių simptomų"],
    ["bako dangtelio tarpinė", "smulkus žarnos įtrūkimas"],
    ["pakeisti dangtelį", "dūmų testas"],
    1, ["visi benzininiai"], "SAE J2012-DA")
add("P0491", SAE, "DME", "Išmetimas ir emisijos", "secondary_air",
    "Antrinio oro įpūtimo sistema: nepakankamas srautas (1 eilė)",
    "Šalto užvedimo metu antrinio oro siurblys nepučia pakankamai oro į "
    "išmetimą.",
    ["ūžimas po šalto užvedimo", "dažnai be simptomų"],
    ["sugedęs antrinio oro siurblys", "užstrigęs vožtuvas",
     "užsikimšę kanalai galvutėje"],
    ["patikrinti siurblio veikimą šaltam varikliui", "patikrinti vožtuvą"],
    1, ["N52", "N62", "senesni benzininiai"], "SAE J2012-DA")
add("P0401", SAE, "DDE", "Išmetimas ir emisijos", "egr",
    "Išmetamųjų dujų recirkuliacija (EGR): nepakankamas srautas",
    "EGR sistema grąžina per mažai išmetamųjų dujų.",
    ["juodi dūmai", "silpna trauka", "avarinis režimas"],
    ["apsinešęs EGR vožtuvas", "užsikimšęs EGR aušintuvas", "vakuumo valdymas"],
    ["išvalyti arba pakeisti EGR vožtuvą", "patikrinti EGR aušintuvą"],
    2, ["N47", "N57", "B47"], "SAE J2012-DA")
add("P2002", SAE, "DDE", "Išmetimas ir emisijos", "dpf",
    "Kietųjų dalelių filtro (DPF) efektyvumas žemiau ribos (1 eilė)",
    "DDE pagal slėgio skirtumą prieš filtrą ir už jo nustatė, kad dalelių "
    "filtras veikia netinkamai: per mažas skirtumas rodo pažeistą filtrą, per "
    "didelis ir ilgas rodo, kad filtras užsikimšęs ir nesiregeneruoja.",
    ["silpna trauka", "avarinis režimas", "dažna regeneracija"],
    ["dažni trumpi važiavimai", "slėgio skirtumo jutiklis ar jo žarnos",
     "pažeistas filtras", "aušinimo sistemos gedimas, trukdantis regeneracijai"],
    ["važiuoti greitkeliu regeneracijai", "patikrinti slėgio jutiklį ir žarnas",
     "neskubėti keisti filtro"],
    2, ["N47", "B47"], "SAE J2012-DA; go-parts.com (F30/F25 N47/B47)")
add("P2463", SAE, "DDE", "Išmetimas ir emisijos", "dpf",
    "Kietųjų dalelių filtro (DPF) apribojimas: suodžių sankaupos",
    "Dalelių filtre susikaupė per daug suodžių.",
    ["silpna trauka", "dalelių filtro lemputė"],
    ["trumpi važiavimai", "nepavykusios regeneracijos", "EGR ar purkštukų gedimai"],
    ["priverstinė regeneracija", "ištirti, kodėl nevyko regeneracija"],
    2, ["N47", "N57", "B47"], "SAE J2012-DA")
add("480A", BMW_E, "DDE", "Išmetimas ir emisijos", "dpf",
    "Dalelių filtras (DPF) užsikimšęs: aukštas išmetamųjų dujų slėgis",
    "M57 dyzelio DDE nustatė, kad dalelių filtras užsikimšęs suodžiais.",
    ["silpna trauka", "avarinis režimas"],
    ["netinkamas važiavimo profilis", "išmetimo sistemos gedimai, trukdantys "
     "stebėsenai"],
    ["patikrinti slėgio žarną į filtrą", "palyginti temperatūros jutiklius",
     "atlikti regeneraciją pagal BMW"],
    2, ["M57"], "BMW SI B18 03 10", related=["481A"], aliases=["245700"])
add("481A", BMW_E, "DDE", "Išmetimas ir emisijos", "dpf",
    "Dalelių filtras (DPF) smarkiai užsikimšęs: slėgis viršija maksimumą",
    "Po 480A ilgai važiuota toliau, filtras smarkiai užsikimšęs.",
    ["labai silpna trauka", "avarinis režimas"],
    ["ilgai ignoruotas 480A", "regeneracija nevyko"],
    ["nevažinėti toliau", "servise atlikti regeneraciją arba valyti filtrą"],
    3, ["M57"], "BMW SI B18 03 10", aliases=["245800"])
add("245700", BMW_F, "DDE", "Išmetimas ir emisijos", "dpf",
    "Dalelių filtro (DPF) sistema: filtras labai apkrautas (didelis slėgis)",
    "N47T/N57T DDE nustatė didelį išmetamųjų dujų slėgį prieš dalelių filtrą.",
    ["silpna trauka", "avarinis režimas"],
    ["trumpi važiavimai", "slėgio jutiklis", "pripūtimo trūkumas"],
    ["patikrinti slėgio jutiklį ir žarnas", "regeneracija pagal BMW"],
    2, ["N47T", "N57T"], "BMW SI B18 03 10; B18 01 17", aliases=["480A"])
add("245800", BMW_F, "DDE", "Išmetimas ir emisijos", "dpf",
    "Dalelių filtro (DPF) sistema: filtras smarkiai užterštas",
    "Išmetamųjų dujų slėgis prieš filtrą viršija maksimumą.",
    ["labai silpna trauka", "avarinis režimas"],
    ["ilgai ignoruotas 245700"],
    ["kreiptis į servisą, toliau nevažinėti"],
    3, ["N47T", "N57T"], "BMW SI B18 03 10", aliases=["481A"])
add("258300", BMW_F, "DDE", "Išmetimas ir emisijos", "exhaust_pressure_sensor",
    "Išmetamųjų dujų priešslėgio jutiklis: signalas per aukštas",
    "Priešslėgio jutiklio signalas per aukštas.",
    ["dalelių filtro įspėjimai", "silpna trauka"],
    ["jutiklis", "užsikimšusi jutiklio žarnelė", "laidai"],
    ["patikrinti jutiklio žarnelę", "patikrinti jutiklį"],
    2, ["N47T", "N57T"], "BMW SI B18 01 17")
add("28DE00", BMW_F, "DDE", "Išmetimas ir emisijos", "exhaust_pressure_sensor",
    "Išmetamųjų dujų slėgio jutiklis prieš turbiną: signalas netikėtinas",
    "Slėgis prieš turbiną dinamiškai netikėtinas. Dažna priežastis po remonto: "
    "sukeistos vienodai koduotos slėgio skirtumo ir slėgio jutiklių jungtys.",
    ["variklio lemputė po remonto"],
    ["sukeistos jutiklių jungtys", "jutiklis"],
    ["patikrinti, ar jungtys nesukeistos", "remontuojant pažymėti jungtis"],
    1, ["N57T"], "BMW SI B18 03 16")
add("2BA100", BMW_F, "DDE", "Išmetimas ir emisijos", "particulate_sensor",
    "Kietųjų dalelių jutiklis: temperatūros matavimo elektros gedimas",
    "N47T dalelių jutiklio diagnostikos klaida. BMW nurodo, kad variklio darbui "
    "įtakos neturi; priežastis yra DDE programinė įranga.",
    ["jokių važiavimo simptomų", "variklio lemputė"],
    ["nepalanki DDE programinė įranga"],
    ["atnaujinti DDE programinę įrangą ISTA/P"],
    1, ["N47T"], "BMW TSB N47T (F30/F31)")

# ---------------------------------------------- Aušinimas
add("P0116", SAE, "DME/DDE", "Aušinimas", "ect_sensor",
    "Aušinimo skysčio temperatūros jutiklio diapazonas / veikimas",
    "Aušinimo skysčio temperatūros jutiklio signalas netikėtinas.",
    ["temperatūros rodmuo šokinėja", "ventiliatorius sukasi be reikalo"],
    ["sugedęs jutiklis", "oras aušinimo sistemoje"],
    ["nuorinti aušinimo sistemą", "pakeisti jutiklį"],
    2, ["visi"], "SAE J2012-DA")
add("P0117", SAE, "DME/DDE", "Aušinimas", "ect_sensor",
    "Aušinimo skysčio temperatūros jutiklis: žemas signalas",
    "Jutiklio signalas per žemas (dažniausiai trumpasis jungimas į masę).",
    ["ventiliatorius sukasi visu greičiu", "sunkus užvedimas"],
    ["trumpasis jungimas", "sugedęs jutiklis"],
    ["patikrinti laidus", "pakeisti jutiklį"],
    2, ["visi"], "SAE J2012-DA")
add("P0118", SAE, "DME/DDE", "Aušinimas", "ect_sensor",
    "Aušinimo skysčio temperatūros jutiklis: aukštas signalas",
    "Jutiklio signalas per aukštas (dažniausiai atvira grandinė).",
    ["ventiliatorius sukasi visu greičiu", "temperatūros rodmuo neteisingas"],
    ["atjungta jungtis", "nutrūkęs laidas", "sugedęs jutiklis"],
    ["patikrinti jungtį", "pakeisti jutiklį"],
    2, ["visi"], "SAE J2012-DA")
add("P0128", SAE, "DME/DDE", "Aušinimas", "thermostat",
    "Aušinimo skysčio temperatūra žemesnė už termostato reguliavimo temperatūrą",
    "Variklis per ilgai nepasiekia darbinės temperatūros, dažniausiai dėl "
    "atvirai užstrigusio termostato.",
    ["variklis ilgai šyla", "šildymas silpnas", "didesnės sąnaudos"],
    ["atvirai užstrigęs termostatas", "temperatūros jutiklis"],
    ["pakeisti termostatą", "patikrinti temperatūros jutiklį"],
    1, ["visi"], "SAE J2012-DA", related=["P0597"])
add("P0597", SAE, "DME", "Aušinimas", "thermostat",
    "Termostato šildytuvo valdymo grandinė / atvira grandinė",
    "BMW naudoja elektra valdomą (žemėlapinį) termostatą; aptiktas jo "
    "šildytuvo grandinės gedimas.",
    ["variklio lemputė", "temperatūra gali būti aukštesnė nei įprasta"],
    ["sugedęs termostato šildytuvas", "jungtis", "laidai"],
    ["patikrinti jungtį", "pakeisti termostatą"],
    1, ["N52", "N54", "N55", "N20"], "SAE J2012-DA", related=["P0128"])

# ---------------------------------------------- Elektra, blokai, ryšys
add("P0562", SAE, "DME/DDE", "Elektra, valdymo blokai ir ryšys", "low_voltage",
    "Sistemos įtampa žema",
    "Valdymo blokas užfiksavo per žemą borto tinklo įtampą.",
    ["sunkiai sukasi starteris", "dega kelios kontrolinės lemputės",
     "elektronikos trikdžiai"],
    ["išsikrovęs ar senas akumuliatorius", "generatorius",
     "neužregistruotas naujas akumuliatorius (BMW)", "blogas masės kontaktas"],
    ["patikrinti akumuliatorių ir generatoriaus įkrovimą",
     "pakeitus akumuliatorių, jį užregistruoti"],
    2, ["visi"], "SAE J2012-DA")
add("P0563", SAE, "DME/DDE", "Elektra, valdymo blokai ir ryšys", "high_voltage",
    "Sistemos įtampa aukšta",
    "Borto tinklo įtampa viršija normą.",
    ["perdega lemputės", "elektronikos trikdžiai"],
    ["generatoriaus reguliatorius", "netinkamas krovimas iš išorės"],
    ["matuoti įkrovimo įtampą užvestam varikliui"],
    2, ["visi"], "SAE J2012-DA")
add("P0606", SAE, "DME/DDE", "Elektra, valdymo blokai ir ryšys", "ecu_internal",
    "Valdymo bloko procesoriaus gedimas",
    "Variklio valdymo blokas aptiko vidinį savo procesoriaus gedimą.",
    ["užgęsta", "neužsiveda", "avarinis režimas"],
    ["vidinis bloko gedimas", "programinės įrangos klaida",
     "maitinimo ar masės problema"],
    ["patikrinti bloko maitinimą ir masę", "atnaujinti programinę įrangą",
     "tik tada svarstyti bloko keitimą"],
    3, ["visi"], "SAE J2012-DA")
add("U0100", SAE, "Visi blokai", "Elektra, valdymo blokai ir ryšys", "lost_comm_ecm",
    "Prarastas ryšys su variklio valdymo bloku",
    "Kitas blokas CAN magistrale nebegauna pranešimų iš variklio valdymo bloko.",
    ["dega daug kontrolinių lempučių", "variklis gali neužsivesti"],
    ["variklio bloko maitinimas", "CAN laidai", "drėgmė jungtyse"],
    ["patikrinti variklio bloko saugiklius ir masę",
     "patikrinti CAN magistralę"],
    3, ["visi"], "SAE J2012-DA")
add("U0121", SAE, "Visi blokai", "Elektra, valdymo blokai ir ryšys", "lost_comm_abs",
    "Prarastas ryšys su ABS valdymo bloku",
    "Kiti blokai negauna pranešimų iš ABS / DSC bloko.",
    ["dega ABS ir DSC lemputės", "spidometras gali neveikti"],
    ["ABS bloko maitinimas", "CAN laidai", "ABS blokas"],
    ["patikrinti ABS bloko saugiklius", "patikrinti CAN jungtis"],
    3, ["visi"], "SAE J2012-DA")

# ---------------------------------------------- Transmisija ir važiuoklė
add("P0700", SAE, "EGS", "Transmisija ir važiuoklė", "transmission",
    "Pavarų dėžės valdymo sistema (prašymas įjungti lemputę)",
    "Pavarų dėžės blokas turi savo klaidą ir paprašė įjungti variklio lemputę. "
    "Tikrasis kodas yra pavarų dėžės bloke.",
    ["kietai perjungia pavaras", "avarinis režimas", "pavarų dėžės pranešimas"],
    ["bet koks pavarų dėžės gedimas", "žemas alyvos lygis dėžėje"],
    ["nuskaityti pavarų dėžės bloką (EGS) atskirai"],
    2, ["visi su automatine dėže"], "SAE J2012-DA")
add("P0500", SAE, "DME/DSC", "Transmisija ir važiuoklė", "vss",
    "Transporto priemonės greičio jutiklis A",
    "Valdymo blokas negauna tinkamo greičio signalo.",
    ["spidometras nerodo", "kruizo kontrolė neveikia"],
    ["rato greičio jutiklis", "ABS blokas", "laidai"],
    ["nuskaityti ABS/DSC bloką", "patikrinti rato greičio jutiklius"],
    2, ["visi"], "SAE J2012-DA")
add("C0035", SAE, "DSC", "Transmisija ir važiuoklė", "wheel_speed",
    "Kairiojo priekinio rato greičio jutiklio grandinė",
    "Kairiojo priekinio rato greičio jutiklio signalas neteisingas arba jo nėra.",
    ["dega ABS ir DSC lemputės", "neveikia stabilumo kontrolė"],
    ["sugedęs jutiklis", "pažeistas laidas", "pažeistas jutiklio žiedas"],
    ["patikrinti jutiklį ir laidą", "patikrinti žiedą stebulėje"],
    2, ["visi"], "SAE J2012-DA")
add("C0040", SAE, "DSC", "Transmisija ir važiuoklė", "wheel_speed",
    "Dešiniojo priekinio rato greičio jutiklio grandinė",
    "Dešiniojo priekinio rato greičio jutiklio signalas neteisingas arba jo nėra.",
    ["dega ABS ir DSC lemputės", "neveikia stabilumo kontrolė"],
    ["sugedęs jutiklis", "pažeistas laidas", "pažeistas jutiklio žiedas"],
    ["patikrinti jutiklį ir laidą"],
    2, ["visi"], "SAE J2012-DA")


def main():
    by = {e["code"]: e for e in KB}
    for e in KB:
        for a in e["aliases"]:
            assert e["code"] in by[a]["aliases"], f"nesimetriškas sinonimas {e['code']} -> {a}"
    codes = [e["code"] for e in KB]
    assert len(codes) == len(set(codes)), "kodai kartojasi"
    for e in KB:
        assert e["description"] and e["symptoms"] and e["causes"] and e["actions"], e["code"]
    out = ROOT / "kb" / "base_kb.json"
    out.write_text(json.dumps(KB, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(KB)} įrašų -> {out}")


if __name__ == "__main__":
    main()
