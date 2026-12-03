const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun,
  HeadingLevel, AlignmentType, WidthType, ShadingType, LevelFormat, PageBreak,
  Footer, PageNumber, BorderStyle,
} = require("docx");

const ROOT = path.join(__dirname, "..");
const R = JSON.parse(fs.readFileSync(path.join(ROOT, "data/results.json"), "utf8"));
const pct = (v) => (v * 100).toFixed(1).replace(".", ",") + " %";
const num = (v, d = 3) => v.toFixed(d).replace(".", ",");
const B = R.baseline, P = R.proposed, A = R.ablation;
const KB = JSON.parse(fs.readFileSync(path.join(ROOT, "kb/dtc_kb.json"), "utf8"));
const NT = (t) => KB.filter((e) => e.tier === t).length;
const NBMW = NT("bmw"), NN55 = NT("n55"), NSAE = NT("sae"), NTEXT = NBMW + NN55;
const NCONC = new Set(KB.filter((e) => e.tier === "bmw").map((e) => e.concept)).size;
const CM = R.confusion_proposed, CML = CM.labels;
const cmCell = (a, b) => CM.matrix[CML.indexOf(a)][CML.indexOf(b)];
const CODE_N = ["code_exact", "code_noisy", "code_context"].reduce((a, t) => a + P[t].n, 0);
const CODE_ERR = Math.round(["code_exact", "code_noisy", "code_context"].reduce((a, t) => a + (1 - P[t].accuracy) * P[t].n, 0));

const FONT = "Arial";
const W = 9638; // A4 su 2 cm paraštėmis

const p = (text, opts = {}) => new Paragraph({
  spacing: { after: 120, line: 276 }, alignment: opts.align || AlignmentType.JUSTIFIED,
  children: runs(text, opts),
});
function runs(text, opts = {}) {
  // **paryškinta** žymėjimas
  return text.split(/(\*\*[^*]+\*\*)/).filter(Boolean).map((s) =>
    s.startsWith("**") ? new TextRun({ text: s.slice(2, -2), bold: true, font: FONT, size: 22 })
      : new TextRun({ text: s, font: FONT, size: 22, italics: opts.italics }));
}
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const bullet = (t) => new Paragraph({ numbering: { reference: "bul", level: 0 },
  spacing: { after: 60, line: 276 }, children: runs(t) });
const numbered = (t, ref = "num") => new Paragraph({ numbering: { reference: ref, level: 0 },
  spacing: { after: 60, line: 276 }, children: runs(t) });

let figNo = 0, tabNo = 0;
function figure(file, caption, widthCm = 16.5) {
  figNo++;
  const buf = fs.readFileSync(path.join(ROOT, "figures", file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const wpx = widthCm / 2.54 * 96;
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 },
      children: [new ImageRun({ type: "png", data: buf,
        transformation: { width: wpx, height: wpx * h / w } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
      children: [new TextRun({ text: `${figNo} pav. `, bold: true, font: FONT, size: 20 }),
        new TextRun({ text: caption, font: FONT, size: 20, italics: true })] }),
  ];
}

const border = { style: BorderStyle.SINGLE, size: 4, color: "BFBFBF" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(caption, header, rows, widths) {
  tabNo++;
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (t, i, head) => new TableCell({
    borders, width: { size: widths[i], type: WidthType.DXA },
    shading: head ? { fill: "DCE9F7", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({ children: [new TextRun({ text: String(t), font: FONT, size: 19, bold: head })] })],
  });
  return [
    new Paragraph({ spacing: { before: 160, after: 80 }, keepNext: true,
      children: [new TextRun({ text: `${tabNo} lentelė. `, bold: true, font: FONT, size: 20 }),
        new TextRun({ text: caption, font: FONT, size: 20, italics: true })] }),
    new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths,
      rows: [new TableRow({ tableHeader: true, children: header.map((t, i) => cell(t, i, true)) }),
        ...rows.map((r) => new TableRow({ children: r.map((t, i) => cell(t, i, false)) }))] }),
    new Paragraph({ spacing: { after: 120 }, children: [] }),
  ];
}

// ------------------------------------------------------------------ turinys
const title = [
  new Paragraph({ spacing: { before: 1800, after: 200 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "INDIVIDUALUS PROJEKTAS · TEMA NR. 3", font: FONT, size: 22, color: "666666" })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 300 },
    children: [new TextRun({ text: "Klaidų kodų (DTC) paaiškinimo generatorius su RAG architektūra", font: FONT, size: 40, bold: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1200 },
    children: [new TextRun({ text: "BMW automobilių diagnostikos kodų paaiškinimas lietuvių, anglų ir rusų kalbomis: OBD-II nuskaitymas, paieška žinių bazėje ir atsakymo sudarymas", font: FONT, size: 24, color: "444444" })] }),
  p("**Autorius:** [Vardas Pavardė]", { align: AlignmentType.CENTER }),
  p("**Dalykas:** Dirbtinio intelekto metodai, grupinis / individualus projektas", { align: AlignmentType.CENTER }),
  p("**Data:** [Pateikimo data]", { align: AlignmentType.CENTER }),
  new Paragraph({ spacing: { before: 600 }, children: [] }),
  ...table("Pasidalijimas darbais", ["Autorius", "Atsakomybė", "Skyriai"],
    [["[Vardas Pavardė]", "Visa sistema: žinių bazė, OBD imitatorius, paieška, eksperimentai, sąsaja, ataskaita", "I–X"]],
    [2600, 5038, 2000]),
  new Paragraph({ children: [new PageBreak()] }),
  new Paragraph({ children: [new TextRun({ text: "Turinys", font: FONT, size: 28, bold: true })], spacing: { after: 200 } }),
  ...["I. Titulinis lapas", "II. Santrauka", "III. Problemos analizė", "IV. Duomenų rinkimas",
    "V. Sisteminė architektūra", "VI. Modelio kūrimas", "VII. Eksperimentai", "VIII. Ribotumai",
    "IX. Literatūra", "X. Priedai"].map((t) => new Paragraph({ spacing: { after: 80 },
      children: [new TextRun({ text: t, font: FONT, size: 22 })] })),
  new Paragraph({ children: [new PageBreak()] }),
];

const s2 = [
  h1("II. Santrauka"),
  p("Kai užsidega variklio kontrolinė lemputė, vairuotojas OBD-II skaitytuvu gauna kodą, pavyzdžiui, P0301 arba BMW gamintojo kodą 2A82, bet ne paaiškinimą. Interneto forumuose atsakymai prieštaringi, dažniausiai angliški, o BMW šešioliktainių kodų reikšmės išbarstytos po serviso biuletenius. Šio projekto tikslas yra sistema, kuri iš kodo arba laisvo simptomų aprašymo pateikia gedimo paaiškinimą, galimas priežastis, rekomenduojamus veiksmus ir įvertinimą, ar galima toliau važiuoti. Atsakymas pateikiamas lietuvių, anglų arba rusų kalba."),
  p(`Sistema sukurta pagal RAG (Retrieval-Augmented Generation) principą. Žinių bazėje yra ${R.kb_size} įrašų trijuose patikimumo lygiuose: ${NBMW} rankomis aprašyti įrašai su BMW serviso biuletenių (SI) šaltiniais, ${NN55} įrašai iš BMW N55 variklio DME (MEVD17.2) testavimo plano ir ${NSAE} bendri SAE J2012 pavadinimai be BMW specifinių patarimų. Svarbus duomenų radinys: tas pats BMW kodas skirtinguose valdymo blokuose reiškia skirtingus gedimus (29CC N54 variklyje yra uždegimo praleidimai, N55 variklyje įsiurbiamo oro temperatūra), todėl įrašai susieti su varikliu, o vienas kodas gali turėti kelis įrašus. Paieškos dalis pirmiausia iš teksto išskiria ir normalizuoja kodą (pvz., „PO301“ paverčia „P0301“), o kai kodo nėra, ieško pagal simbolių n-gramas, todėl atlaiko rašybos klaidas ir tekstą be lietuviškų raidžių. Generavimo dalis atsakymą sudaro tik iš rastų įrašų, o kai pasitikėjimas per mažas arba kodo bazėje nėra, sistema atsisako atsakyti, užuot spėjusi. Automobilis imituojamas: imitatorius atsako ELM327 adapterio formatu per OBD-II 03 režimą, KWP2000 0x18 (E serija) ir UDS 0x19 (F serija).`),
  p(`Sintetiniame test rinkinyje (${R.n_test} užklausų) siūloma sistema teisingai elgėsi ${pct(P.ALL.accuracy)} atvejų, o bazinis žodžių TF-IDF metodas ${pct(B.ALL.accuracy)}. ${CODE_ERR === 0 ? `Su kodais (${CODE_N} užklausų) sistema nesuklydo nė karto, įskaitant kodus su klaidomis.` : `Su kodais sistema suklydo ${CODE_ERR} kartus iš ${CODE_N}.`} Silpnoji vieta yra užklausos be kodo, tik su simptomais: teisingas gedimas pirmoje vietoje ${pct(P.symptom.top1)}, tarp trijų pirmųjų ${pct(P.symptom.recall3)}. Todėl sistema, gavusi tik simptomus, pateikia tris tikėtiniausius variantus ir paprašo nuskaityti kodą.`),
];

const s3 = [
  h1("III. Problemos analizė"),
  h2("3.1. Kodėl tai aktualu"),
  p("OBD-II skaitytuvai su ELM327 lustu kainuoja kelis eurus ir yra populiarūs tarp vairuotojų, tačiau jie parodo tik kodą. Bendras SAE kodas pasako, kuri sistema sutriko, bet ne kodėl ir ką daryti. BMW atveju problema didesnė: E serijos DME saugo 4 ženklų šešioliktainius kodus (pvz., 2A87), F serijos 6 ženklų (pvz., 130308), o bendri skaitytuvai jų dažnai nerodo arba nepaaiškina. Be to, keli kodai gali reikšti tą patį gedimą: MSV80 DME (N51/N52 varikliai) kodas 2A87 atitinka bendrą P0015. Lietuviškai suprantamas, šaltiniais paremtas paaiškinimas padeda vairuotojui nuspręsti, ar važiuoti į servisą iš karto, ir neleidžia keisti brangių dalių be reikalo (pvz., BMW SI B13 05 09 nurodo, kad vienas kodas 2AAF be kitų kodų nėra priežastis keisti kuro sistemos dalis)."),
  h2("3.2. Vartotojai"),
  bullet("**Vairuotojas** su pigiu OBD-II skaitytuvu: nori suprasti kodą ir sužinoti, ar galima važiuoti."),
  bullet("**Mėgėjas mechanikas:** nori priežasčių sąrašo ir diagnostikos eiliškumo, kad nekeistų dalių aklai."),
  bullet("**Nedidelis servisas:** nori greitai paaiškinti klientui gedimą lietuviškai."),
  h2("3.3. Funkciniai ir nefunkciniai reikalavimai"),
  p("**Funkciniai:** (1) nuskaityti kodus per ELM327 adapterį: bendrus OBD-II kodus ir BMW gamintojo atminties kodus; (2) priimti kodą arba laisvą tekstą lietuviškai, taip pat su rašybos klaidomis ir be lietuviškų raidžių; (3) pateikti gedimo paaiškinimą, priežastis, veiksmus ir važiavimo saugumo įvertinimą; (4) nurodyti kitą to paties gedimo kodą (BMW ⇄ SAE); (5) kai nuskaityti keli kodai, nurodyti, kurie susiję ir kurį diagnozuoti pirmiausia; (6) atsisakyti atsakyti, kai kodo bazėje nėra arba klausimas ne apie gedimus; (7) pateikti atsakymą lietuvių, anglų ir rusų kalbomis ir priimti užklausas šiomis kalbomis; (8) kai kodo reikšmė priklauso nuo variklio, leisti pasirinkti variklį arba įvesti VIN."),
  p("**Nefunkciniai:** veikimas be interneto ir be uždaro kodo API (kursų reikalavimas); atsakymas per mažiau nei 200 ms įprastu nešiojamuoju kompiuteriu; atkuriamumas (fiksuotos atsitiktinumo sėklos, requirements.txt); kiekvienas atsakymo teiginys turi šaltinį žinių bazėje."),
  h2("3.4. Etika, sauga ir privatumas"),
  bullet("**Asmens duomenys.** Sistema apdoroja kodus ir techninius parametrus (aušinimo skysčio temperatūra, apsukos). VIN laukas neprivalomas: VIN struktūra, kontrolinis skaitmuo ir modelio metai iššifruojami vietoje, o į NHTSA vPIC paslaugą VIN siunčiamas tik vartotojui paspaudus mygtuką. VIN identifikuoja automobilį, todėl jis niekur nesaugomas, kaip ir vartotojų užklausos."),
  bullet("**Sistema tik pataria.** Ji neištrina klaidų, nekeičia valdymo blokų nustatymų ir nevaldo automobilio. Imitatorius palaiko klaidų trynimo komandą 04, bet sąsaja jos nesiunčia, laikantis kurso taisyklės nevaldyti realių objektų be žmogaus patvirtinimo."),
  bullet("**Klaidingo patarimo rizika.** Pavojingiausia būtų užtikrintai pasakyti, kad gedimas nekenksmingas, kai jis gali sugadinti variklį (pvz., ištempta skirstymo grandinė, P0016). Todėl kiekvienas įrašas turi saugumo lygį (1 galima važiuoti, 2 atsargiai, 3 nevažiuoti), o nežinomam kodui sistema neatspėja reikšmės pagal panašų tekstą, o aiškiai pasako, kad kodo nežino."),
  bullet("**Haliucinacijos.** Atsakymas sudaromas tik iš rastų įrašų laukų, todėl sistema negali išgalvoti priežasties ar remonto veiksmo, kurio nėra žinių bazėje."),
  bullet("**Šaltinių patikimumas.** Kiekvienas įrašas turi šaltinį ir patikimumo lygį, kuris rodomas sąsajoje („Patikrinta“, „BMW testavimo planas“, „Tik SAE pavadinimas“). Vienas kodas (30FF) paremtas tik bendruomenės šaltiniu, ir tai pažymėta pačiame atsakyme. SAE lygio įrašams sistema sąmoningai nepateikia priežasčių ir patarimų, nes BMW šaltinio jiems nėra."),
  h2("3.5. Privalomas pradinis klasifikavimas"),
  ...table("Projekto klasifikavimas pagal metodikos 1 skyrių",
    ["Kriterijus", "Pasirinkimas", "Poveikis metodikai"],
    [["Duomenų pobūdis", "Tekstas (NLP) ir OBD signalai (kodai)", "scikit-learn tekstui, savas OBD parseris; transformerių nereikia"],
     ["Duomenų šaltinis", "Žinių bazė iš BMW SI biuletenių, BMW N55 testavimo plano ir SAE pavadinimų; sintetinės užklausos; imituotas automobilis", "VIN nesaugomas; sintetinių duomenų pagrindimas 4.4 skyriuje"],
     ["Realus laikas", "Taip, interaktyvus atsakymas < 200 ms", "Lengvi modeliai (TF-IDF), jokio didelio kalbos modelio"],
     ["Aparatūra", "ELM327 adapteris (imituotas)", "Pridėtas techninės integracijos skyrius 5.3"],
     ["Sprendimo kritiškumas", "Informacinis (pataria)", "Sistema nevaldo automobilio ir netrina klaidų"]],
    [2200, 3600, 3838]),
];

const s4 = [
  h1("IV. Duomenų rinkimas"),
  h2("4.1. Žinių bazė"),
  p(`Žinių bazė (kb/dtc_kb.json) sudaroma dviem žingsniais: code/build_kb.py sukuria rankomis aprašytus įrašus, o code/merge_kb.py prijungia kitus du lygius ir vertimus. Kiekvienas įrašas turi kodą, kitus to paties gedimo kodus, standartą, valdymo bloką (DME benzinui, DDE dyzeliui, EGS pavarų dėžei, DSC stabilumo sistemai), sistemos kategoriją, pavadinimą, aprašymą, simptomus, priežastis, veiksmus, saugumo lygį, variklius, šaltinį ir tekstus trimis kalbomis. Iš viso ${R.kb_size} įrašų:`),
  bullet(`**Patikrinti įrašai (${NBMW}).** 69 bendri SAE J2012 kodai ir 42 BMW gamintojo kodai. BMW kodų reikšmės paimtos iš BMW serviso biuletenių, paskelbtų NHTSA svetainėje (SI B11 02 08, SI B12 14 12, SI B12 15 13, SI B13 05 09, SI B12 16 11, SI B18 03 10, SI B18 03 16, SI B12 01 15), ir iš viešų N54 kodų sąrašų. Tik šie įrašai turi simptomus.`),
  bullet(`**BMW N55 testavimo planas (${NN55}).** BMW dokumento „N55 Diagnostic Fault Codes“ (DME MEVD17.2) lentelė iš PDF ištraukta pdfplumber biblioteka: 673 eilutės po 26 stulpelius (kodas, aprašymas, P kodas, gedimo sąlygos, priežastys, remontas, lemputės, pastaba vairuotojui). Iš jų atmestos eilutės be turinio ir dublikatai. Saugumo lygis nustatytas pagal BMW pastabą vairuotojui (pvz., „apsukos apribotos iki 1300“ – nevažiuoti; avarinis režimas – atsargiai), o kai pastabos nėra, pagal tai, ar blokas mažina galią. Kai N55 kodo P atitikmuo jau yra patikrintuose įrašuose, įrašas paveldi jo gedimo esmę.`),
  bullet(`**Tik SAE pavadinimai (${NSAE}).** Bendri P0xxx kodų pavadinimai iš pateikto data.json failo, išskyrus hibridinių ir elektromobilių sistemų bei 7–12 cilindrų kodus ir kodus, kurie jau yra kituose lygiuose. Šie įrašai randami tik pagal kodą, o sistema aiškiai sako, kad BMW specifinių priežasčių neturi.`),
  ...figure("fig2_ziniu_baze.png", "Žinių bazės įrašai pagal sistemą ir patikimumo lygį", 15),
  p(`**Duomenų kokybės patikra.** Iš keturių pateiktų papildomų šaltinių naudoti du. data.json faile visiems kodams pateikti tie patys bendri patarimai („Perform standard diagnostic procedures“), o rusiški pavadinimai yra prasti mašininiai vertimai (P0171 „Система слишком бережлива“), todėl paimti tik angliški SAE pavadinimai. codes.json įrašai neturi šaltinių ir kai kurie prieštarauja BMW biuleteniams, todėl atmesti. p_error_codes.pdf atmestas, nes jame skaitiniai kodai susilieja su tekstu ir jų nepavyksta patikimai atskirti.`),
  p("**DME priklausomi kodai.** Lyginant N55 planą su patikrintais įrašais paaiškėjo, kad kodai 29CC–29D2, 29D9 ir 29DC N54 variklio MSD80 bloke reiškia uždegimo praleidimus ir kuro gedimus, o N55 MEVD17.2 bloke įsiurbiamo oro temperatūros gedimus. Ankstesnėje žinių bazės versijoje šie įrašai buvo klaidingai priskirti N52, N54 ir N55 varikliams; dabar jie priskirti tik N54, o N55 reikšmė yra atskiras įrašas. Septynių kodų (2C57, 2D5A, 2D5B, 2D60, 2D61, 2D9F, 2DA1) reikšmė abiejuose šaltiniuose sutampa, todėl N55 eilutė nedubliuojama, o patikrintam įrašui pridėtas antras šaltinis."),
  p("**Vertimai.** Lietuviški tekstai patikrintiems įrašams parašyti tiesiogiai, ne mašininiu vertimu. Kad N55 plano tekstų nereikėtų versti po vieną, pavadinimai išskaidyti į komponentą ir gedimą („Throttle valve, function“ + „jammed permanently“), o cilindro numeris pakeistas kintamuoju; taip 673 eilutės virto 1598 unikaliais vertimo vienetais. SAE pavadinimai sudaromi iš 437 komponentų ir 24 gedimo tipų. Visi įrašai turi lietuvišką, anglišką ir rusišką tekstą; tai tikrina testas test_every_entry_has_three_languages."),
  p(`Patikrinti įrašai sugrupuoti į ${NCONC} „gedimo esmių“ (concept). Pavyzdžiui, P0301 ir BMW 29CD aprašo tą patį gedimą (uždegimo praleidimas 1 cilindre), o P0010, P0011, 2A82, 2D5A ir 130108 yra įvairūs įsiurbimo VANOS gedimai, kurių vairuotojas pagal simptomus neatskirtų. Esmės naudojamos vertinant užklausas be kodo.`),
  h2("4.2. Užklausų rinkinys"),
  p("Realių vartotojų užklausų su teisingais atsakymais viešai nėra, todėl vertinimo rinkinys sukurtas sintetiškai (code/make_queries.py). Kiekvienam patikrinto ir N55 lygio įrašo kodui (SAE lygis neįtrauktas, nes jo kodų paieška triviali) sukurtos trys užklausos: tikslus kodas, kodas su tipinėmis vartotojo klaidomis („po301“, „p 0301“, „0x2a82“) ir kodas sakinyje su automobilio modeliu. Kiekvienai patikrintų įrašų gedimo esmei parašytos trys šnekamosios kalbos frazės („turbina nebeduoda slėgio, važiuoja kaip atmosferinis“, „kolenvalo daviklis, motoras išsijungia važiuojant“), kurios apgaubiamos atsitiktiniais priedais („Turiu F30 320d, ...“, „... ar galima važiuoti?“). Atsakymas turi būti atsisakymas 40 užklausų su kodais, kurių bazėje nėra, ir 20 užklausų ne į temą („kur yra salono filtras“)."),
  p("Triukšmas imituoja realų rašymą: 50 % užklausų be lietuviškų raidžių, 30 % su sukeistomis dviem gretimomis raidėmis viename žodyje, 50 % mažosiomis raidėmis."),
  ...figure("fig3_uzklausos.png", "Test rinkinio sudėtis ir užklausų ilgis"),
  h2("4.3. Duomenų padalijimas ir valymas"),
  p(`Sukurti du rinkiniai po ${R.n_test} užklausų: dev (sėkla 11) hiperparametrams derinti ir test (sėkla 2026) galutiniam vertinimui. Svarbiausia: simptomų frazės dev ir test rinkiniams parašytos atskirai, kitais žodžiais, todėl derinant dev rinkinyje neįmanoma „išmokti“ test frazių. Žinių bazės vientisumą tikrina build_kb.py: kodai nesikartoja, visi laukai užpildyti, sinonimai simetriški (jei P0015 nurodo 2A87, tai 2A87 nurodo P0015). merge_kb.py sustoja su klaida, jei kuriam nors tekstui trūksta vertimo.`),
  h2("4.4. Kodėl sintetiniai duomenys yra validūs"),
  p("Užklausų struktūra (kodas, kodas su klaidomis, simptomai šnekamąja kalba) atitinka tai, ką vairuotojai rašo forumuose, o kodų klaidų tipai (raidė O vietoj nulio, tarpai, mažosios raidės) kyla iš to, kaip kodas perrašomas iš skaitytuvo ekrano. Kodų užklausų teisingi atsakymai yra objektyvūs: kodas arba atitinka įrašą, arba ne. Simptomų užklausų silpnoji vieta ta, kad frazes ir žinių bazę parašė tas pats autorius, todėl rezultatai gali būti optimistiškesni nei su tikrais vartotojais. Tai aptarta VIII skyriuje."),
];

const s5 = [
  h1("V. Sisteminė architektūra"),
  h2("5.1. Blokinė schema ir duomenų srautas"),
  ...figure("fig1_architektura.png", "Sistemos blokinė schema"),
  numbered("**Įvestis.** Kodai iš imituoto automobilio per ELM327 arba vartotojo tekstas.", "flow"),
  numbered("**Kodų išskyrimas (text_norm.py).** Reguliariosios išraiškos randa SAE formato kodus (raidė P/C/B/U ir 4 ženklai, leidžiami tarpai, brūkšnelis ir raidė O vietoj nulio) bei 4 arba 6 ženklų šešioliktainius BMW kodus. Grynai dešimtainiai skaičiai (metai „2008“) ir BMW modelių žymėjimai („320d“, „520d“) kodu laikomi tik tada, kai yra žinių bazėje.", "flow"),
  numbered("**Tikslus atitikmuo.** Jei kodas yra bazėje, grąžinami visi jo įrašai (skirtingiems varikliams gali būti keli), po jų kiti to paties gedimo kodai. Jei kodas atpažintas, bet bazėje jo nėra, sistema atsisako atsakyti.", "flow"),
  numbered("**Teksto paieška.** Jei kodo nėra, užklausa normalizuojama (mažosios raidės, be diakritikų, ё → е) ir lyginama su patikrintų ir N55 įrašų tekstais simbolių n-gramų (3–5 ženklai) TF-IDF vektoriais. Kiekviena kalba turi atskirą dokumentų matricą, o įrašo balas yra didžiausias iš trijų kosinusinių panašumų, todėl užklausa gali būti lietuviška, angliška arba rusiška.", "flow"),
  numbered("**Atsisakymas.** Jei geriausio įrašo panašumas mažesnis už slenkstį τ, sistema paprašo nuskaityti kodą.", "flow"),
  numbered("**Atsakymo sudarymas (generator.py).** Iš rasto įrašo pasirinkta kalba sudaromas atsakymas: paaiškinimas, priežastys, veiksmai, ar galima važiuoti, kitas to paties gedimo kodas ir šaltinis. Kai nuskaityti keli susiję kodai, pridedama pastaba apie jų ryšį. Kai užklausa be kodo, pateikiami trys tikėtiniausi gedimai.", "flow"),
  h2("5.2. Bibliotekos"),
  p("numpy, scikit-learn (TfidfVectorizer, metrikos), matplotlib (paveikslai), pytest (testai), streamlit (sąsaja), pdfplumber (tik vieną kartą ištraukiant N55 lentelę). Visi paketai atviro kodo, GPU nereikia. Internetas reikalingas tik pasirinktinai NHTSA VIN užklausai. Žr. X priedo B dalį."),
  h2("5.3. Techninė integracija: OBD-II ir BMW protokolai"),
  p("Modulis obd_sim.py imituoja BMW automobilį su ELM327 adapteriu ir atsako tomis pačiomis eilutėmis kaip tikras adapteris, todėl parseriai veiktų nekeisti. Palaikomos trys užklausos:"),
  bullet("**OBD-II 03 režimas (ISO 15765, CAN):** atsakymas „43 NN“ ir po 2 baitus kiekvienam kodui. Pirmieji 2 bitai koduoja raidę (P, C, B, U), kiti 2 bitai pirmą skaitmenį, likę 12 bitų tris šešioliktainius ženklus. Pvz., P0301 = 03 01, P2463 = 24 63."),
  bullet("**KWP2000 0x18 (E serijos DME):** atsakymas „58 NN“ ir po 3 baitus: 2 baitų BMW kodas ir būsenos baitas."),
  bullet("**UDS 0x19 02 (ISO 14229, F serijos DME/DDE):** atsakymas „59 02 FF“ ir po 4 baitus: 3 baitų kodas ir būsenos baitas."),
  p("Papildomai nuskaitoma aušinimo skysčio temperatūra (PID 05) ir apsukos (PID 0C). Paruošti 6 scenarijai, pavyzdžiui, „E90 335i N54: kuro slėgis“ (P0087, P0302, 29DC, 29F2, 29CE) ir „F30 320d N47T: dalelių filtras“ (P2463, 245700). Testas test_random_cars_read_back_exactly sugeneruoja 500 atsitiktinių automobilių su atsitiktiniais kodais ir patikrina, kad visi nuskaityti tiksliai; kitas testas patikrina visų 65 536 galimų SAE kodų kodavimą ir dekodavimą."),
  h2("5.4. Vartotojo sąsaja „Checkas“"),
  p("Streamlit sąsaja pavadinta „Checkas“. Ji turi tamsią temą (.streamlit/config.toml) ir savo CSS stilius: kiekvienas gedimas rodomas kortele su kodu, saugumo lygio žyma (spalva ir tekstas, kad informacija nebūtų perteikiama vien spalva), sistema, patikimumo lygiu, priežasčių ir veiksmų stulpeliais bei šaltiniu. Kalba perjungiama viršuje (LT, EN, RU). Kiekvienas kodas turi savo nuorodą (?code=2A82&lang=en), kurią galima nusiųsti kitam žmogui. Skirtukai: paieška, OBD imitacija, populiarūs kodai ir aprašymas."),
  p("Paieškos skirtuke galima pasirinkti variklį. Tada to variklio įrašai rodomi pirmi, o kitiems varikliams skirti įrašai ir BMW atitikmenys kitu kodu suskleidžiami atskirame bloke. VIN laukas (code/vin.py) patikrina VIN formą, apskaičiuoja ISO 3779 kontrolinį skaitmenį, nustato gamintoją pagal WMI ir modelio metus pagal 10 ženklą. Europoje BMW kontrolinio skaitmens dažnai nenaudoja, todėl nesutapimas rodomas kaip informacija, o ne klaida. Mygtukas „Ieškoti NHTSA duomenų“ kreipiasi į NHTSA vPIC API, o atsakymas laikomas podėlyje parą."),
];

const s6 = [
  h1("VI. Modelio kūrimas"),
  h2("6.1. Architektūros pasirinkimo pagrindimas"),
  p(`Žinių bazėje ${R.kb_size} dokumentai, o vertinimui ${R.n_dev + R.n_test} užklausų, todėl pagal metodikos 3 skyrių tai „mažai duomenų“ atvejis: tinka taisyklės ir scikit-learn metodai, o gilieji modeliai būtų perlenkti. Be to, atsakymas turi būti greitesnis nei 200 ms ir veikti be interneto. Paieškai pasirinkti TF-IDF metodai, generavimui šablonas, užpildomas rastais faktais. Didelis kalbos modelis (pvz., GPT-4 per API) nenaudotas dėl trijų priežasčių: metodika baudžia už uždaro kodo API be atsarginio varianto, sistema turi veikti be interneto, o laisvai generuojantis modelis gali išgalvoti priežastį ar remonto veiksmą, ko saugos požiūriu negalima leisti.`),
  h2("6.2. Bazinis ir patobulintas modeliai"),
  p("**Baseline:** žodžių TF-IDF (scikit-learn numatytieji nustatymai) ir kosinusinis panašumas; įrašo tekstas yra kodas, sinonimai, sistema ir visų trijų kalbų pavadinimas, aprašymas, simptomai bei priežastys viename dokumente. Atsisakymo slenkstis τ derinamas taip pat kaip patobulintam modeliui, kad palyginimas būtų sąžiningas."),
  p("**Proposed:** kodų išskyrimas ir tikslus atitikmuo, simbolių n-gramų TF-IDF (analyzer=char_wb, 3–5 ženklai, sublinear_tf, normalizavimas be diakritikų) ir atsisakymo slenkstis τ. Simbolių n-gramos pasirinktos, nes lietuvių kalba turi daug galūnių: „cilindras“, „cilindre“, „cilindro“ turi bendras n-gramas „cil“, „ili“, „lin“, o žodžių TF-IDF jas laiko skirtingais žodžiais. Tas pats galioja rašybos klaidoms ir tekstui be lietuviškų raidžių."),
  h2("6.3. Hiperparametrai ir derinimas"),
  p(`Derinti du parametrai, tik dev rinkinyje: BM25 svoris w sujungime per RRF (reciprocal rank fusion, k = 60) nuo 0 iki 1 kas 0,1 ir atsisakymo slenkstis τ nuo 0 iki 0,40 kas 0,01. Tikslo funkcija: teisingų elgesių dalis visame dev rinkinyje (teisingas atsakymas pirmoje vietoje arba teisingas atsisakymas). Geriausi parametrai: Proposed w = ${num(R.tuned.proposed.w, 1)}, τ = ${num(R.tuned.proposed.tau, 2)} (dev tikslumas ${pct(R.tuned.proposed.acc)}); Baseline τ = ${num(R.tuned.baseline.tau, 2)} (dev tikslumas ${pct(R.tuned.baseline.acc)}).`),
  ...figure("fig6_derinimas.png", "Atsisakymo slenksčio ir BM25 svorio derinimas dev rinkinyje"),
  p("Paieškos modelis nėra treniruojamas gradientiniu nusileidimu, todėl vietoj mokymosi kreivių pateikiamos derinimo kreivės. Kairėje matyti, kad per mažas τ leidžia atsakinėti į klausimus ne į temą, o per didelis atmeta teisingus simptomų atsakymus. Baseline geriausias slenkstis beveik nulinis: jo panašumo balai neatskiria teisingų atsakymų nuo atsitiktinių."),
  h2("6.4. Nesėkmės ir pakeitimai"),
  p("**Trys kalbos viename dokumente sumažino panašumą.** Pirmoje daugiakalbėje versijoje kiekvieno įrašo lietuviškas, angliškas ir rusiškas tekstai buvo sujungti į vieną dokumentą. Lietuviška užklausa tada sutapdavo tik su trečdaliu dokumento, todėl kosinusinis panašumas sumažėjo, derinimas parinko τ = 0,08, o sistema atsisakė atsakyti tik į 40 % klausimų ne į temą. Sprendimas: kiekvienai kalbai atskira dokumentų matrica ir didžiausias panašumas iš trijų. Po šio pakeitimo derinimas parinko τ = " + num(R.tuned.proposed.tau, 2) + ", o atsisakymų ne į temą dalis padidėjo iki " + pct(P.ood_offtopic.abstain_rate) + "."),
  p("**N55 kodai be skaitmenų.** N55 plane yra CAN ryšio kodai, sudaryti vien iš raidžių (CDAA, CDAB). Kodų išskyrimas hex kodu laikė tik ženklų sekas su bent vienu skaitmeniu, kad paprasti žodžiai nebūtų palaikyti kodais, todėl „klaida cdab“ buvo ieškoma kaip tekstas. Taisyklė pakeista: vien raidžių seka laikoma kodu tik tada, kai ji yra žinių bazėje. Tokie kodai prasideda raide C, todėl užklausų generatorius juos klaidingai laikė SAE važiuoklės kodais; generatorius dabar SAE formatą tikrina pilna reguliariąja išraiška."),
  p("**BM25 nepasiteisino.** Pradinis planas buvo hibridinė paieška: BM25 per lietuviškai sustemintus žodžius (savas galūnių nukirpimo algoritmas) ir simbolių n-gramos, sujungtos per RRF. Derinimas parodė, kad kiekvienas BM25 svorio padidinimas mažina tikslumą (6 pav. dešinėje), todėl galutinėje konfigūracijoje w = 0. Tikėtina priežastis: paprastas galūnių kirpimas klysta (pvz., „pučia“ ir „pūtimas“ lieka skirtingais kamienais), o n-gramos tą patį pasiekia be taisyklių. BM25 kodas paliktas, kad abliacijos eksperimentas būtų atkuriamas."),
  p("**Modelių žymėjimai buvo atpažįstami kaip klaidų kodai.** Pirmojo paleidimo metu sistema atsisakė atsakyti į daug simptomų užklausų, kuriose minimas automobilis „F10 520d“ ar „F30 320d“. Priežastis: „520D“ ir „320D“ yra taisyklingi 4 ženklų šešioliktainiai skaičiai, todėl buvo palaikyti nežinomais BMW kodais. Pridėta taisyklė: trys skaitmenys ir D raidė kodu laikomi tik tada, kai toks kodas yra bazėje."),
  p("**Santrumpos.** Dev klaidų analizė parodė, kad „užsidegė DPF lemputė“ buvo susiejama su kuro rezervo lempute (29D9), nes santrumpos DPF žinių bazėje nebuvo. Į atitinkamų įrašų pavadinimus įrašytos santrumpos DPF, MAF, MAP."),
  h2("6.5. Paaiškinamumas (XAI)"),
  p("Kosinusinis panašumas yra n-gramų svorių sandaugų suma, todėl jį galima tiksliai išskaidyti: kiekvienam užklausos žodžiui sumuojamos jame esančių n-gramų sandaugos. Sąsaja rodo, kurie žodžiai lėmė rezultatą. Pavyzdžiui, užklausai „turbo nepucia, nera traukos“ rastas P0299, o daugiausia prisidėjo žodžiai „traukos“ (0,080) ir „turbo“ (0,074). Rusiškai užklausai „нет тяги, турбина не дует“ rastas tas pats P0299, daugiausia dėl žodžio „турбина“ (0,138). Tai leidžia vartotojui patikrinti, ar sistema suprato teisingai, ir paaiškina klaidas (žr. 7.4)."),
];

const T = ["code_exact", "code_noisy", "code_context", "symptom"];
const TL = { code_exact: "Tikslus kodas", code_noisy: "Kodas su klaidomis", code_context: "Kodas sakinyje", symptom: "Tik simptomai" };
const s7 = [
  h1("VII. Eksperimentai"),
  h2("7.1. Metrikos"),
  bullet("**Tikslumas:** teisingų elgesių dalis. Žinių bazėje esančiam gedimui teisinga, kai sistema atsako ir teisingas įrašas yra pirmas; užklausai be atsakymo teisinga, kai sistema atsisako."),
  bullet("**Top-1, Recall@3, MRR:** paieškos kokybė nepriklausomai nuo atsisakymo. Kodų užklausose teisingas tik tas pats kodas; simptomų užklausose bet kuris tos pačios gedimo esmės kodas."),
  bullet("**Macro F1 pagal sistemą:** simptomų užklausose lyginama, ar pirmo rezultato sistema (uždegimas, kuras ir t. t.) sutampa su tikrąja."),
  h2("7.2. Rezultatai: Baseline ir Proposed"),
  ...table(`Rezultatai test rinkinyje (${R.n_test} užklausų)`,
    ["Užklausų tipas", "n", "Baseline tikslumas", "Proposed tikslumas", "Baseline MRR", "Proposed MRR"],
    [...T.map((t) => [TL[t], B[t].n, pct(B[t].accuracy), pct(P[t].accuracy), num(B[t].mrr), num(P[t].mrr)]),
     ["Nežinomas kodas (atsisakymas)", B.ood_code.n, pct(B.ood_code.abstain_rate), pct(P.ood_code.abstain_rate), "–", "–"],
     ["Ne į temą (atsisakymas)", B.ood_offtopic.n, pct(B.ood_offtopic.abstain_rate), pct(P.ood_offtopic.abstain_rate), "–", "–"],
     ["Iš viso", B.ALL.n, pct(B.ALL.accuracy), pct(P.ALL.accuracy), num(B.ALL_IN_KB.mrr), num(P.ALL_IN_KB.mrr)]],
    [2700, 700, 1600, 1600, 1500, 1538]),
  ...table("Papildomos metrikos",
    ["Metrika", "Baseline", "Proposed"],
    [["Recall@3 (visi žinomi gedimai)", pct(B.ALL_IN_KB.recall3), pct(P.ALL_IN_KB.recall3)],
     ["Recall@3 (tik simptomai)", pct(B.symptom.recall3), pct(P.symptom.recall3)],
     ["Macro F1 pagal sistemą (tik simptomai)", num(B.symptom_macro_f1_system, 2), num(P.symptom_macro_f1_system, 2)],
     ["Klaidingi atsisakymai (žinomi gedimai)", pct(B.ALL_IN_KB.false_abstain), pct(P.ALL_IN_KB.false_abstain)]],
    [4638, 2500, 2500]),
  ...figure("fig4_palyginimas.png", "Teisingų atsakymų dalis pagal užklausos tipą"),
  p(`Proposed modelis viršija kurso reikalavimą (≥ 80 % tikslumas arba ≥ 0,70 F1): bendras tikslumas ${pct(P.ALL.accuracy)}, simptomų macro F1 ${num(P.symptom_macro_f1_system, 2)}.`),
  p(`**Kodėl Proposed geresnis su kodais.** Baseline net tikslų kodą pirmoje vietoje randa tik ${pct(B.code_exact.accuracy)} atvejų, nes, pavyzdžiui, „P0301“ yra ir P0301, ir 29CD įrašų tekste (kaip sinonimas), o TF-IDF jų neišskiria. Kodų su klaidomis Baseline beveik neatpažįsta: „PO301“ arba „p 0301“ yra kitokie žodžiai nei „P0301“. Proposed kodą išskiria ir normalizuoja prieš paiešką, todėl ${CODE_ERR === 0 ? `nė vienoje iš ${CODE_N} kodų užklausų nesuklydo` : `iš ${CODE_N} kodų užklausų suklydo ${CODE_ERR} kartus`}.`),
  p(`**Kodėl Proposed geresnis su simptomais.** Simbolių n-gramos sieja skirtingas to paties žodžio formas ir atlaiko rašybos klaidas. Top-1 pakilo nuo ${pct(B.symptom.top1)} iki ${pct(P.symptom.top1)}, Recall@3 nuo ${pct(B.symptom.recall3)} iki ${pct(P.symptom.recall3)}.`),
  p(`**Atsisakymas.** Nežinomų kodų atveju abu modeliai atsisakė atsakyti (${pct(B.ood_code.abstain_rate)} ir ${pct(P.ood_code.abstain_rate)}), tačiau Baseline tai pasiekia aukštu slenksčiu, dėl kurio atmeta ir ${pct(B.ALL_IN_KB.false_abstain)} užklausų apie žinomus gedimus. Proposed nežinomą kodą atpažįsta kaip kodą ir atsisako nepriklausomai nuo slenksčio, o klausimų ne į temą atmeta ${pct(P.ood_offtopic.abstain_rate)} (Baseline ${pct(B.ood_offtopic.abstain_rate)}).`),
  p(`**Didesnė žinių bazė apsunkina paiešką pagal simptomus.** Ankstesnėje versijoje su 111 įrašų simptomų top-1 buvo 66,8 %, dabar ${pct(P.symptom.top1)}. Teksto paieškoje dabar ${NTEXT} įrašai, iš jų ${NN55} N55 įrašai, kurių aprašymai techniniai ir dažnai panašūs į patikrintų įrašų tekstą (pvz., N55 „Misfire, cylinder 4: injection switched off“ konkuruoja su P0304). Tai realistiškas kainos ir naudos santykis: kodų aprėptis išaugo daugiau nei 13 kartų, o simptomų atveju sistema vis tiek rodo tris variantus ir prašo nuskaityti kodą.`),
  h2("7.3. Konfuzijos matrica"),
  ...figure("fig5_konfuzijos_matrica.png", "Konfuzijos matricos pagal sistemą (tik simptomų užklausos, test rinkinys)"),
  p(`Dažniausia Proposed klaida yra atsisakymas: ${cmCell("Uždegimas ir kaitinimas", "Atsisakyta atsakyti")} uždegimo sistemos užklausų ir ${cmCell("Elektra, valdymo blokai ir ryšys", "Atsisakyta atsakyti")} elektros sistemos užklausų atmestos dėl per mažo pasitikėjimo. Tai daugiausia šnekamosios kalbos frazės („puodas nedirba“, „kreivai dirba motoras“), turinčios mažai bendrų n-gramų su įrašų tekstu. Dar ${cmCell("Uždegimas ir kaitinimas", "Kuro sistema ir mišinys")} uždegimo užklausos priskirtos kuro sistemai: užklausai „N cilindras nedirba“ grąžinamas to cilindro purkštuko grandinės kodas (P020N), o ne uždegimo praleidimas (P030N). Abu gedimai turi tą patį simptomą, todėl be kodo jų atskirti neįmanoma.`),
  h2("7.4. Abliacija"),
  ...table("Komponentų abliacija test rinkinyje",
    ["Variantas", "Tikslumas", "Simptomai top-1", "Kodas su klaidomis", "Atsisakymas (nežinomi)"],
    Object.entries(A).map(([k, v]) => [k, pct(v.accuracy), pct(v.symptom_top1), pct(v.code_noisy_top1), pct(v.ood_abstain)]),
    [3238, 1500, 1600, 1700, 1600]),
  p("Didžiausią naudą duoda kodų išskyrimas: be jo tikslumas krinta iki " + pct(A["be kodo išskyrimo"].accuracy) + ". Simbolių n-gramas pakeitus BM25, simptomų top-1 krinta iki " + pct(A["BM25 vietoj simbolių n-gramų"].symptom_top1) + ". Pridėjus BM25 per RRF, rezultatas nepagerėja. Be atsisakymo slenksčio sistema atsakinėja į trečdalį klausimų, į kuriuos atsakyti neturėtų."),
  h2("7.6. Daugiakalbiškumas"),
  p("Užklausų rinkinys yra lietuviškas, todėl angliška ir rusiška paieška formaliai nevertinta. Ji patikrinta testais: P0171 atsakymas angliškai ir rusiškai turi skyrių „Possible causes“ ir „Возможные причины“, o rusiška užklausa „двигатель троит, пропуски зажигания“ randa uždegimo sistemos įrašą. Rankiniai pavyzdžiai: „no boost, turbo underboost“ ir „нет тяги, турбина не дует“ abu randa P0299."),
  h2("7.5. Sėkmės ir nesėkmės pavyzdžiai"),
  p("**Sėkmė:** užklausos su kodais, net „PO175“ ar „e46 318i: ismete klaida 30ff“, visada išsprendžiamos teisingai. Imituotas scenarijus „E90 335i N54: kuro slėgis“ nuskaito P0087, P0302, 29DC, 29F2, 29CE; sistema paaiškina kiekvieną kodą ir pažymi, kad P0087 ir 29DC susiję, todėl pirmiausia reikia tikrinti kuro slėgį, nes uždegimo praleidimai gali būti jo pasekmė."),
  p("**Nesėkmė, klaidingas atsakymas:** „kur yra salono filtras“ buvo susieta su dalelių filtro (DPF) gedimais, nes sutampa žodis „filtras“. XAI sluoksnis tai parodo: beveik visas panašumas kilo iš vieno žodžio."),
  p("**Nesėkmė, nereikalingas atsisakymas:** „sugedo motoro smegenys“ ir „skaitytuvas nemato variklio kompiuterio“ neturi bendrų žodžių su įrašais P0606 ir U0100 („valdymo blokas“, „ryšys“). Šnekamosios kalbos sinonimų (smegenys, kompiuteris → valdymo blokas) n-gramos neaprėpia."),
];

const s8 = [
  h1("VIII. Ribotumai"),
  numbered("**Sintetinės užklausos.** Simptomų frazes ir žinių bazę parašė tas pats autorius, todėl tikrų vartotojų užklausose simptomų tikslumas tikriausiai būtų mažesnis. Sekantis žingsnis: surinkti 100–200 tikrų užklausų iš lietuviškų automobilių forumų ir jas anotuoti.", "lim"),
  numbered("**Test rinkinys nėra visiškai nepaliestas.** Modelių žymėjimų („520d“) klaida, trijų kalbų viename dokumente problema ir vien raidžių kodų klaida (6.4) pastebėtos pilno paleidimo išvestyje, kurioje buvo ir test rezultatai. Pataisymai yra bendros taisyklės, o ne derinimas, o τ ir w kiekvieną kartą derinti tik dev rinkinyje, tačiau griežtai vertinant test rinkinys nebėra visiškai nepaliestas.", "lim"),
  numbered(`**Ribota žinių bazė.** Išsamūs BMW aprašymai yra ${NBMW} patikrintiems įrašams ir ${NN55} N55 įrašų. N55 planas aprašo tik vieną DME (MEVD17.2), todėl kitų variklių BMW kodai, kurių nėra patikrintuose įrašuose, lieka nepaaiškinti. ${NSAE} SAE įrašų turi tik pavadinimą. Kodo, kurio bazėje nėra, sistema nepaaiškins, bet ir nepateiks klaidingo atsakymo.`, "lim"),
  numbered("**Vertimų kokybė.** Angliški N55 tekstai yra BMW originalai, o lietuviški ir rusiški vertimai sudaryti iš vertimo vienetų ir nebuvo peržiūrėti gimtakalbių. Sudedant komponentą ir gedimą kartais gaunamos gramatiškai nesklandžios frazės.", "lim"),
  numbered("**VIN dekodavimas.** Modelio metai pagal 10 VIN ženklą kartojasi kas 30 metų, todėl imami artimiausi praeities metai. NHTSA vPIC duomenys europinėms BMW dažnai neišsamūs, todėl variklį vartotojas pasirenka pats.", "lim"),
  numbered("**Simptomų dviprasmiškumas.** Vienodus simptomus turintys gedimai (purkštuko grandinė ir uždegimo praleidimas tame pačiame cilindre) pagal tekstą neatskiriami. Todėl simptomų atveju rodomi trys variantai ir prašoma nuskaityti kodą.", "lim"),
  numbered("**Šnekamosios kalbos sinonimai.** Žodžiai „forsunkė“, „kolenvalas“, „smegenys“ atpažįstami tik tiek, kiek jų yra įrašų tekste. Galimas sprendimas: sinonimų žodynas arba nedidelis daugiakalbis sakinių įterpinių modelis (pvz., multilingual-e5-small), paleidžiamas vietoje.", "lim"),
  numbered("**Atsakymas iš šablono.** Generatorius nesudaro laisvo teksto, todėl atsakymai patikimi, bet vienodo stiliaus. Galimas tęsinys: vietoje veikiantis atviras kalbos modelis, kuriam pateikiami tik rasti įrašai, su patikra, kad atsakyme nėra faktų, kurių nėra įrašuose.", "lim"),
  numbered("**Imituotas automobilis.** Tikro ELM327 su BMW nebandyta. BMW DME/DDE atminčiai per ELM327 reikia nustatyti bloko adresą, o kai kurie pigūs adapteriai KWP2000 per K liniją palaiko nepatikimai; praktikoje tam naudojamas K+DCAN arba ENET kabelis.", "lim"),
  numbered("**BMW kodų reikšmės priklauso nuo DME versijos.** Tas pats šešioliktainis kodas skirtinguose blokuose gali reikšti skirtingus dalykus (pvz., 2A87 skirtinguose biuleteniuose aprašomas šiek tiek skirtingai). Žinių bazėje naudojamas konkretaus biuletenio aprašymas ir nurodyti varikliai.", "lim"),
];

const refs = [
  "Lewis, P., Perez, E., Piktus, A. ir kt. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. Advances in Neural Information Processing Systems 33.",
  "Robertson, S., Zaragoza, H. (2009). The Probabilistic Relevance Framework: BM25 and Beyond. Foundations and Trends in Information Retrieval, 3(4), 333–389.",
  "Cormack, G. V., Clarke, C. L. A., Büttcher, S. (2009). Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods. SIGIR 2009.",
  "McNamee, P., Mayfield, J. (2004). Character N-Gram Tokenization for European Language Text Retrieval. Information Retrieval, 7, 73–97.",
  "Manning, C. D., Raghavan, P., Schütze, H. (2008). Introduction to Information Retrieval. Cambridge University Press.",
  "Pedregosa, F. ir kt. (2011). Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research, 12, 2825–2830.",
  "SAE International. SAE J2012-DA: Digital Annex of Diagnostic Trouble Code Definitions and Failure Type Byte Definitions.",
  "ISO 15031-6 (OBD-II diagnostikos kodų apibrėžimai); ISO 15765-4 (diagnostika per CAN); ISO 14229-1 (UDS); ISO 14230 (KWP2000).",
  "Elm Electronics. ELM327 OBD to RS232 Interpreter, duomenų lapas.",
  "BMW of North America. Service Information bulletins SI B11 02 08, SI B12 14 12, SI B12 15 13, SI B13 05 09, SI B12 16 11, SI B18 03 10, SI B18 03 16, SI B12 01 15 (paskelbti NHTSA svetainėje static.nhtsa.gov).",
  "BMW AG. N55 Diagnostic Fault Codes (DME MEVD17.2) testavimo planas.",
  "NHTSA. Vehicle Product Information Catalog (vPIC) API, vpic.nhtsa.dot.gov/api.",
  "ISO 3779:2009. Road vehicles – Vehicle identification number (VIN) – Content and structure.",
  "Kurso metodinis dokumentas „Metodiniai reikalavimai: AI grupinis / individualus projektas“.",
];

const s9 = [h1("IX. Literatūra"), ...refs.map((r) => numbered(r, "ref"))];

const s10 = [
  h1("X. Priedai"),
  h2("A. Repozitorijos struktūra"),
  p("GitHub nuoroda: [įrašyti sukūrus repozitoriją]"),
  ...table("Failai", ["Kelias", "Turinys"],
    [["README.md", "Paleidimo instrukcija"], ["requirements.txt", "Priklausomybės"],
     ["code/build_kb.py", "Patikrinti įrašai (111) su šaltiniais"],
     ["code/merge_kb.py", "N55 ir SAE lygiai, vertimai, kb/dtc_kb.json ir kb/meta.json"],
     ["code/sources/", "N55 PDF lentelės ištraukimas ir vertimo vienetų skaidymas"],
     ["i18n/", "Vertimai: patikrinti įrašai, N55 vienetai, SAE komponentai, BMW pastabos"],
     ["code/vin.py", "VIN patikra, kontrolinis skaitmuo, modelio metai, NHTSA vPIC"],
     ["code/obd_sim.py", "BMW + ELM327 imitatorius, OBD-II / KWP2000 / UDS parseriai"],
     ["code/text_norm.py", "Normalizavimas, kodų išskyrimas"],
     ["code/retrievers.py", "Baseline ir Proposed paieška, XAI"],
     ["code/generator.py", "Atsakymo sudarymas LT / EN / RU"],
     ["code/make_queries.py", "Dev ir test užklausos"],
     ["code/evaluate.py", "Derinimas, metrikos, abliacija"],
     ["code/make_figures.py", "Paveikslai"], ["code/explain.py", "Komandinės eilutės demonstracija"],
     ["app.py", "Streamlit sąsaja „Checkas“"], [".streamlit/config.toml", "Sąsajos tema"],
     ["tests/test_system.py", "9 testai"],
     ["data/", "Užklausos, rezultatai, klaidų sąrašai"], ["figures/", "1–6 paveikslai"]],
    [3200, 6438]),
  h2("B. requirements.txt ir paleidimas"),
  p("numpy>=2.0, scikit-learn>=1.5, matplotlib>=3.9, pytest>=8.0, streamlit>=1.40"),
  p("Paleidimo eiliškumas: python code/build_kb.py → python code/merge_kb.py → python code/make_queries.py → python code/evaluate.py → python code/make_figures.py → python -m pytest -q tests → streamlit run app.py. Ilgiausiai trunka evaluate.py (apie 6 minutes, dėl BM25 derinimo tinklelio)."),
  h2("C. Įsivertinimas pagal vertinimo kriterijus"),
  ...table("Kur atsakyta į kiekvieną kriterijų", ["Kriterijus", "Svoris", "Kur aprašyta"],
    [["1. Problemos analizė", "15", "III skyrius: aktualumas, vartotojai, reikalavimai, klasifikavimas"],
     ["2. Duomenų paruošimas", "15", "IV skyrius: žinių bazė, užklausos, padalijimas, sintetinių duomenų pagrindimas"],
     ["3. Techninis įgyvendinimas", "25", `V–VI skyriai; kodas veikia, 9 testai, tikslumas ${pct(P.ALL.accuracy)}`],
     ["4. Eksperimentai", "15", "VII skyrius: Baseline ir Proposed, metrikų lentelės, konfuzijos matrica, abliacija"],
     ["5. Etika, sauga, privatumas", "10", "3.4 skyrius"],
     ["6. Ataskaitos kokybė", "10", "Universali struktūra I–X"],
     ["7. Demonstracija", "10", "app.py (Streamlit „Checkas“, 3 kalbos), code/explain.py, 6 imituoti scenarijai"]],
    [3000, 1000, 5638]),
];

const doc = new Document({
  creator: "[Vardas Pavardė]", title: "DTC paaiškinimo generatorius su RAG",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: "1F3864" },
        paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 24, bold: true, color: "2F5496" },
        paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [
    { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 567, hanging: 283 } } } }] },
    ...["num", "flow", "lim", "ref"].map((r) => ({ reference: r, levels: [{ level: 0, format: LevelFormat.DECIMAL,
      text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 397 } } } }] })),
  ] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 },
      margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 18, color: "666666" })] })] }) },
    children: [...title, ...s2, ...s3, ...s4, ...s5, ...s6, ...s7, ...s8, ...s9, ...s10],
  }],
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(__dirname, "DTC_RAG_ataskaita.docx");
  fs.writeFileSync(out, buf);
  console.log("ok", out);
});
