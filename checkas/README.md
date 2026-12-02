# Checkas: BMW klaidų kodų (DTC) paaiškinimas su RAG

Tema Nr. 3. Sistema nuskaito klaidų kodus per OBD-II (ELM327) arba priima vartotojo tekstą,
žinių bazėje suranda gedimą ir pateikia paaiškinimą, galimas priežastis, remonto
rekomendacijas ir ar galima važiuoti. Kalbos: lietuvių, anglų, rusų. Automobilis imituojamas
(BMW E ir F serijos).

## Paleidimas

```bash
pip install -r requirements.txt
streamlit run app.py           # sąsaja „Checkas“
```

Visas duomenų ir eksperimentų ciklas:

```bash
python code/build_kb.py        # patikrinti įrašai -> kb/base_kb.json (111)
python code/merge_kb.py        # + N55 planas + SAE pavadinimai + vertimai -> kb/dtc_kb.json
python code/make_queries.py    # dev ir test užklausos -> data/
python code/evaluate.py        # derinimas dev, rezultatai test -> data/results.json (~6 min.)
python code/make_figures.py    # paveikslai -> figures/
python -m pytest -q tests      # 9 testai
node report/build_report.js    # ataskaita -> report/DTC_RAG_ataskaita.docx
```

Komandinė eilutė:

```bash
python code/explain.py "PO301"
python code/explain.py "turbo nepučia, nėra traukos"
python code/explain.py --scenario "E90 335i N54: kuro slėgis"
```

## Žinių bazė

| Lygis | Įrašų | Šaltinis | Turinys |
|---|---|---|---|
| Patikrinti | 111 | BMW SI biuleteniai, SAE J2012, N54 sąrašai | Aprašymas, simptomai, priežastys, veiksmai |
| BMW N55 | 548 | BMW N55 (MEVD17.2) testavimo planas | Aprašymas, priežastys, remontas, BMW pastaba |
| SAE | 814 | SAE J2012 pavadinimai | Tik pavadinimas, randamas tik pagal kodą |

Tas pats BMW kodas skirtinguose DME reiškia skirtingus gedimus (29CC: N54 uždegimo
praleidimai, N55 įsiurbiamo oro temperatūra), todėl įrašai susieti su varikliu.

## Struktūra

| Kelias | Turinys |
|---|---|
| `code/build_kb.py` | Patikrinti įrašai su šaltiniais |
| `code/merge_kb.py` | N55 ir SAE lygiai, vertimai, `kb/meta.json` |
| `code/sources/` | N55 PDF lentelės ištraukimas, vertimo vienetai |
| `i18n/` | Vertimai (LT / EN / RU) |
| `code/obd_sim.py` | Imituotas BMW + ELM327: 03 režimas, KWP2000 0x18, UDS 0x19 02 |
| `code/text_norm.py` | Normalizavimas, kodų išskyrimas iš teksto |
| `code/retrievers.py` | Baseline (žodžių TF-IDF) ir Proposed (kodai + simbolių n-gramos) |
| `code/generator.py` | Atsakymas tik iš rastų įrašų, 3 kalbos |
| `code/vin.py` | VIN patikra, kontrolinis skaitmuo, modelio metai, NHTSA vPIC |
| `app.py`, `.streamlit/` | Streamlit sąsaja ir tema |
| `tests/test_system.py` | Testai |

## Viešas paleidimas (nemokamai)

1. Įkelkite repozitoriją į GitHub.
2. [share.streamlit.io](https://share.streamlit.io) → „Create app“ → pasirinkite repozitoriją,
   `main` šaką ir `app.py`.
3. Gausite nuorodą `https://<vardas>.streamlit.app`. Konkretaus kodo nuoroda:
   `https://<vardas>.streamlit.app/?code=2A82&lang=en`.

## Ribotumai

Užklausos sintetinės; EN ir RU paieška tikrinta tik testais. N55 planas aprašo vieną DME.
Vertimai nebuvo peržiūrėti gimtakalbių. Sistema tik pataria ir nevaldo automobilio.
