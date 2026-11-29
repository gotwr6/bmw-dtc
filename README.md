# BMW klaidų kodų (DTC) paaiškinimo generatorius su RAG

Tema Nr. 3. Sistema nuskaito klaidų kodus per OBD-II (ELM327) arba priima vartotojo tekstą,
žinių bazėje suranda atitinkamą gedimą ir pateikia paaiškinimą, galimas priežastis ir
remonto rekomendacijas lietuvių kalba. Automobilis imituojamas (BMW E ir F serijos).

## Paleidimas

```bash
pip install -r requirements.txt
python code/build_kb.py        # žinių bazė -> kb/dtc_kb.json (111 įrašų)
python code/make_queries.py    # dev ir test užklausos -> data/
python code/evaluate.py        # derinimas dev, rezultatai test -> data/results.json
python code/make_figures.py    # paveikslai -> figures/
python -m pytest -q tests      # 5 testai (OBD kodavimas, imitatorius, kodų išskyrimas)
streamlit run app.py           # grafinė sąsaja
```

Komandinė eilutė:

```bash
python code/explain.py "PO301"
python code/explain.py "turbo nepučia, nėra traukos"
python code/explain.py --scenario "E90 335i N54: kuro slėgis"
```

## Struktūra

| Kelias | Turinys |
|---|---|
| `code/build_kb.py` | Žinių bazė: SAE J2012 ir BMW gamintojo kodai su šaltiniais |
| `code/obd_sim.py` | Imituotas BMW + ELM327: 03 režimas, KWP2000 0x18, UDS 0x19 02 |
| `code/text_norm.py` | Lietuviško teksto normalizavimas, kodų išskyrimas iš teksto |
| `code/retrievers.py` | Baseline (žodžių TF-IDF) ir Proposed (hibridinė paieška) |
| `code/generator.py` | Atsakymo sudarymas lietuviškai tik iš rastų įrašų |
| `code/make_queries.py` | Sintetinės užklausos (1238: dev 619, test 619) |
| `code/evaluate.py` | Derinimas, metrikos, abliacija, konfuzijos matricos |
| `code/make_figures.py` | Ataskaitos paveikslai |
| `code/explain.py` | Komandinės eilutės demonstracija |
| `app.py` | Streamlit sąsaja |
| `tests/test_system.py` | Testai |

## Prijungimas prie tikro automobilio

`ObdReader` priima bet kokį objektą su metodu `handle(cmd) -> str`. Tikram ELM327
adapteriui reikia klasės, kuri komandą rašo į nuoseklųjį prievadą (pvz. `pyserial`) ir
grąžina atsakymo eilutę iki `>` ženklo. BMW DME/DDE atminčiai pasiekti dar reikia nustatyti
bloko adresą (ATSH), todėl tam patikimiau naudoti K+DCAN arba ENET kabelį.

## Ribotumai

Užklausos sintetinės, žinių bazė apima 111 kodų, BMW kodų reikšmės paimtos iš BMW SI
biuletenių ir viešų sąrašų. Sistema tik pataria ir nevaldo automobilio.
