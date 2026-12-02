"""Checkas: BMW klaidų kodų paaiškinimas (Streamlit). Paleidimas: streamlit run app.py"""
import html
import re
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "code"))
from explain import load_model  # noqa: E402
from generator import T as GT, relations, tr  # noqa: E402
from obd_sim import SCENARIOS, ObdReader  # noqa: E402
from text_norm import extract_codes  # noqa: E402
import vin as vinlib  # noqa: E402

st.set_page_config(page_title="Checkas · BMW DTC", page_icon="◆", layout="centered")

LANGS = {"lt": "LT", "en": "EN", "ru": "RU"}
ENGINES = ["N20", "N26", "N47", "N47T", "N51", "N52", "N54", "N55", "N57", "N57T",
           "N62", "N63", "M57", "B47"]
TOP = ["P0300", "P0171", "29CC", "2A82", "30FF", "P0087", "P0299", "120308",
       "P0011", "P2463", "480A", "P0420", "P0597", "P0128", "U0100", "P0700"]

UI = {
    "lt": {
        "tagline": "BMW klaidų kodų paaiškinimas",
        "tabs": ["Paieška", "OBD imitacija", "Populiarūs kodai", "Apie"],
        "placeholder": "Kodas arba gedimo aprašymas, pvz. P0301, 2A82, „turbo nepučia“",
        "engine": "Variklis", "all_engines": "Visi varikliai",
        "vin": "VIN kodas (neprivaloma)", "vin_ph": "17 ženklų, pvz. WBA…",
        "vin_maker": "Gamintojas", "vin_year": "Modelio metai", "vin_check": "Kontrolinis skaitmuo",
        "vin_ok": "sutampa", "vin_bad": "nesutampa (Europoje BMW jo dažnai nenaudoja)",
        "vin_nhtsa": "Ieškoti NHTSA duomenų", "vin_none": "NHTSA šiam VIN duomenų neturi.",
        "vin_err": "NHTSA nepasiekiama", "not_bmw": "ne BMW grupės WMI",
        "other_engines": "Kiti varikliai ir BMW atitikmenys",
        "why": "Kodėl šis rezultatas?", "confidence": "Pasitikėjimas", "threshold": "slenkstis",
        "word": "Žodis", "weight": "Indėlis",
        "scenario": "Imituojamas automobilis", "read": "Nuskaityti per ELM327",
        "obd_sae": "OBD-II (03 režimas)", "obd_bmw": "BMW DME/DDE atmintis",
        "coolant": "Aušinimo skystis", "rpm": "Apsukos", "none": "nėra",
        "copy": "Nuoroda į šį kodą",
        "tier": {"bmw": "Patikrinta", "n55": "BMW testavimo planas", "sae": "Tik SAE pavadinimas"},
        "sev": {1: "Galima važiuoti", 2: "Atsargiai", 3: "Nevažiuoti"},
        "about": """
**Checkas** paaiškina BMW variklio klaidų kodus lietuvių, anglų ir rusų kalbomis.
Įveskite kodą, kurį rodo skaitytuvas, arba aprašykite, kas vyksta su automobiliu.

**Kaip tai veikia.** Sistema yra RAG (paieška + generavimas). Pirmiausia iš teksto
išskiriami klaidų kodai, net jei parašyti su klaidomis (`po301`, `0x2a82`). Jei kodo nėra,
aprašymas lyginamas su žinių bazės įrašais pagal simbolių n-gramas. Atsakymas
sudaromas tik iš rasto įrašo, todėl sistema nieko neišgalvoja. Jei pasitikėjimas per mažas,
ji atsisako atsakyti.

**Duomenys.** {bmw} rankomis aprašytų ir šaltiniais patikrintų įrašų, {n55} įrašų iš BMW
N55 (MEVD17.2) testavimo plano ir {sae} bendrų SAE J2012 pavadinimų. Tas pats BMW kodas
skirtinguose varikliuose gali reikšti skirtingus gedimus (pvz. 29CC N54 variklyje yra
uždegimo praleidimai, o N55 – įsiurbiamo oro temperatūra), todėl įrašai susieti su varikliu.

**Svarbu.** Checkas pataria, bet nepakeičia diagnostikos servise. Prieš keisdami dalis
patikrinkite gedimą BMW ISTA ar kita gamintojo įranga.
""",
    },
    "en": {
        "tagline": "BMW fault code explainer",
        "tabs": ["Search", "OBD simulation", "Popular codes", "About"],
        "placeholder": "Code or fault description, e.g. P0301, 2A82, “no boost”",
        "engine": "Engine", "all_engines": "All engines",
        "vin": "VIN (optional)", "vin_ph": "17 characters, e.g. WBA…",
        "vin_maker": "Manufacturer", "vin_year": "Model year", "vin_check": "Check digit",
        "vin_ok": "matches", "vin_bad": "does not match (European BMWs often do not use it)",
        "vin_nhtsa": "Look up NHTSA data", "vin_none": "NHTSA has no data for this VIN.",
        "vin_err": "NHTSA unreachable", "not_bmw": "not a BMW Group WMI",
        "other_engines": "Other engines and BMW equivalents",
        "why": "Why this result?", "confidence": "Confidence", "threshold": "threshold",
        "word": "Word", "weight": "Contribution",
        "scenario": "Simulated car", "read": "Read via ELM327",
        "obd_sae": "OBD-II (mode 03)", "obd_bmw": "BMW DME/DDE memory",
        "coolant": "Coolant", "rpm": "Engine speed", "none": "none",
        "copy": "Link to this code",
        "tier": {"bmw": "Verified", "n55": "BMW test plan", "sae": "SAE name only"},
        "sev": {1: "OK to drive", 2: "Drive carefully", 3: "Do not drive"},
        "about": """
**Checkas** explains BMW engine fault codes in Lithuanian, English and Russian.
Enter the code your scanner shows, or describe what the car is doing.

**How it works.** The system is RAG (retrieval + generation). It first extracts fault codes
from the text, even when they are mistyped (`po301`, `0x2a82`). Without a code, the
description is matched against the knowledge base by character n-grams. The answer is built
only from the retrieved entry, so nothing is made up. If confidence is too low, it declines
to answer.

**Data.** {bmw} hand-written entries checked against sources, {n55} entries from the BMW N55
(MEVD17.2) test plan and {sae} generic SAE J2012 names. The same BMW code can mean different
faults on different engines (29CC is a misfire on the N54 but intake air temperature on the
N55), so entries are tied to engines.

**Important.** Checkas advises; it does not replace a workshop diagnosis. Confirm the fault
with BMW ISTA or other manufacturer tools before replacing parts.
""",
    },
    "ru": {
        "tagline": "Расшифровка кодов ошибок BMW",
        "tabs": ["Поиск", "Симуляция OBD", "Популярные коды", "О проекте"],
        "placeholder": "Код или описание неисправности, напр. P0301, 2A82, «нет наддува»",
        "engine": "Двигатель", "all_engines": "Все двигатели",
        "vin": "VIN (необязательно)", "vin_ph": "17 символов, напр. WBA…",
        "vin_maker": "Производитель", "vin_year": "Модельный год", "vin_check": "Контрольная цифра",
        "vin_ok": "совпадает", "vin_bad": "не совпадает (в Европе BMW её часто не использует)",
        "vin_nhtsa": "Найти данные NHTSA", "vin_none": "У NHTSA нет данных по этому VIN.",
        "vin_err": "NHTSA недоступна", "not_bmw": "WMI не BMW Group",
        "other_engines": "Другие двигатели и аналоги BMW",
        "why": "Почему этот результат?", "confidence": "Уверенность", "threshold": "порог",
        "word": "Слово", "weight": "Вклад",
        "scenario": "Симулируемый автомобиль", "read": "Считать через ELM327",
        "obd_sae": "OBD-II (режим 03)", "obd_bmw": "Память BMW DME/DDE",
        "coolant": "Охлаждающая жидкость", "rpm": "Обороты", "none": "нет",
        "copy": "Ссылка на этот код",
        "tier": {"bmw": "Проверено", "n55": "План проверки BMW", "sae": "Только название SAE"},
        "sev": {1: "Можно ехать", 2: "Осторожно", 3: "Не ехать"},
        "about": """
**Checkas** расшифровывает коды ошибок двигателей BMW на литовском, английском и русском.
Введите код со сканера или опишите, что происходит с автомобилем.

**Как это работает.** Система построена по схеме RAG (поиск + генерация). Сначала из текста
извлекаются коды ошибок, даже с опечатками (`po301`, `0x2a82`). Если кода нет, описание
сравнивается с базой знаний по символьным n-граммам. Ответ составляется только из найденной
записи, поэтому ничего не выдумывается. При низкой уверенности система отказывается отвечать.

**Данные.** {bmw} записей, написанных вручную и проверенных по источникам, {n55} записей из
плана проверки BMW N55 (MEVD17.2) и {sae} общих названий SAE J2012. Один и тот же код BMW на
разных двигателях может означать разное (29CC на N54 – пропуски воспламенения, на N55 –
температура всасываемого воздуха), поэтому записи привязаны к двигателям.

**Важно.** Checkas даёт совет, но не заменяет диагностику в сервисе. Перед заменой деталей
подтвердите неисправность в BMW ISTA или другим оборудованием производителя.
""",
    },
}
SCEN = {
    "E90 335i N54: kuro slėgis": ("E90 335i N54: fuel pressure", "E90 335i N54: давление топлива"),
    "E90 325i N52: išmetimo VANOS": ("E90 325i N52: exhaust VANOS", "E90 325i N52: VANOS выпуска"),
    "F30 320d N47T: dalelių filtras": ("F30 320d N47T: particulate filter", "F30 320d N47T: сажевый фильтр"),
    "F10 535i N55: pripūtimas": ("F10 535i N55: boost", "F10 535i N55: наддув"),
    "E60 530i N52: liesas mišinys": ("E60 530i N52: lean mixture", "E60 530i N52: бедная смесь"),
    "F30 320i N20: įsiurbimo VANOS": ("F30 320i N20: intake VANOS", "F30 320i N20: VANOS впуска"),
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, [class*="css"], .stMarkdown, input, textarea, button {font-family: 'Inter', system-ui, sans-serif;}
.block-container {padding-top: 2.2rem; max-width: 860px;}
#MainMenu, footer, header [data-testid="stToolbar"] {visibility: hidden;}
.ck-hero {display:flex; align-items:center; justify-content:space-between; margin-bottom:.4rem;}
.ck-logo {font-weight:800; font-size:2.1rem; letter-spacing:-.04em; line-height:1;}
.ck-logo span {background: linear-gradient(90deg,#5B8CFF,#22D3EE); -webkit-background-clip:text; background-clip:text; color:transparent;}
.ck-tag {color:#8B98A9; font-size:.95rem; margin-top:.35rem;}
.ck-card {background: linear-gradient(180deg, rgba(255,255,255,.035), rgba(255,255,255,.015));
  border:1px solid rgba(148,163,184,.16); border-radius:18px; padding:1.25rem 1.35rem 1.1rem; margin:.9rem 0;
  box-shadow: 0 10px 30px -18px rgba(0,0,0,.6);}
.ck-top {display:flex; flex-wrap:wrap; align-items:center; gap:.5rem; margin-bottom:.55rem;}
.ck-code {font-family:'JetBrains Mono', monospace; font-weight:700; font-size:1.05rem; padding:.22rem .6rem;
  border-radius:10px; background:rgba(91,140,255,.14); color:#9DB8FF; border:1px solid rgba(91,140,255,.35);}
.ck-chip {font-size:.74rem; font-weight:600; padding:.2rem .55rem; border-radius:999px; letter-spacing:.01em;
  background:rgba(148,163,184,.12); color:#B6C2D1; border:1px solid rgba(148,163,184,.18);}
.ck-sev1 {background:rgba(34,197,94,.12); color:#86EFAC; border-color:rgba(34,197,94,.35);}
.ck-sev2 {background:rgba(245,158,11,.12); color:#FCD34D; border-color:rgba(245,158,11,.35);}
.ck-sev3 {background:rgba(239,68,68,.13); color:#FCA5A5; border-color:rgba(239,68,68,.4);}
.ck-title {font-size:1.22rem; font-weight:700; letter-spacing:-.01em; margin:.1rem 0 .35rem; color:#EEF2F7;}
.ck-meta {color:#8B98A9; font-size:.84rem; margin-bottom:.7rem;}
.ck-desc {color:#D3DAE3; font-size:.98rem; line-height:1.55; margin-bottom:.8rem;}
.ck-grid {display:grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap:.9rem;}
.ck-sec h4 {font-size:.74rem; text-transform:uppercase; letter-spacing:.08em; color:#7F8EA3; margin:.2rem 0 .4rem; font-weight:700;}
.ck-sec ul {margin:0; padding-left:1.05rem;} .ck-sec li {color:#D3DAE3; font-size:.92rem; margin:.18rem 0;}
.ck-drive {margin-top:.9rem; padding:.7rem .85rem; border-radius:12px; font-size:.92rem; color:#E6EDF3;}
.ck-drive.s1 {background:rgba(34,197,94,.08); border-left:3px solid #22C55E;}
.ck-drive.s2 {background:rgba(245,158,11,.08); border-left:3px solid #F59E0B;}
.ck-drive.s3 {background:rgba(239,68,68,.09); border-left:3px solid #EF4444;}
.ck-note {margin-top:.55rem; color:#B6C2D1; font-size:.88rem;}
.ck-foot {display:flex; justify-content:space-between; gap:.6rem; flex-wrap:wrap; margin-top:.8rem; color:#6B7A8F; font-size:.78rem;}
.ck-foot a {color:#7FA2FF; text-decoration:none;} .ck-foot a:hover {text-decoration:underline;}
.ck-msg {border:1px dashed rgba(148,163,184,.3); border-radius:14px; padding:1rem 1.1rem; color:#C8D1DC; margin:.9rem 0;}
.ck-list {margin:.6rem 0; } .ck-list a {display:flex; gap:.7rem; align-items:center; padding:.6rem .8rem; border-radius:12px;
  color:#D3DAE3; text-decoration:none; border:1px solid transparent;}
.ck-list a:hover {background:rgba(255,255,255,.04); border-color:rgba(148,163,184,.16);}
.ck-tiles {display:grid; grid-template-columns: repeat(auto-fill, minmax(190px,1fr)); gap:.7rem; margin-top:.6rem;}
.ck-tile {display:block; padding:.85rem .9rem; border-radius:14px; text-decoration:none !important;
  border:1px solid rgba(148,163,184,.16); background:rgba(255,255,255,.025); transition: all .15s ease;}
.ck-tile:hover {border-color:rgba(91,140,255,.55); transform: translateY(-2px);}
.ck-tile .c {font-family:'JetBrains Mono',monospace; font-weight:700; color:#9DB8FF;}
.ck-tile .t {color:#C8D1DC; font-size:.84rem; margin-top:.3rem; line-height:1.35;}
.ck-pills {display:flex; gap:.4rem; flex-wrap:wrap; margin:.3rem 0 .2rem;}
div[data-testid="stTextInput"] input {font-size:1.05rem; padding:.85rem 1rem; border-radius:14px;}
div[data-testid="stMetric"] {background:rgba(255,255,255,.03); border:1px solid rgba(148,163,184,.14); border-radius:14px; padding:.7rem .9rem;}
button[data-baseweb="tab"] p {font-weight:600;}
</style>
"""

e_ = html.escape


@st.cache_resource
def model():
    return load_model()


@st.cache_data(ttl=86400, show_spinner=False)
def nhtsa(v):
    return vinlib.nhtsa(v)


def engine_match(e, engine):
    if engine is None:
        return True
    specific = [x for x in e["engines"] if re.search(r"\b[NMB]\d{2}", x)]
    return not specific or any(re.search(rf"\b{engine}\b", x) for x in specific)


def card(e, lang):
    u, s, t = UI[lang], GT[lang], e["i18n"][lang]
    chips = [f'<span class="ck-code">{e_(e["code"])}</span>']
    if e["severity"]:
        chips.append(f'<span class="ck-chip ck-sev{e["severity"]}">{u["sev"][e["severity"]]}</span>')
    chips.append(f'<span class="ck-chip">{e_(tr("systems", e["system"], lang))}</span>')
    chips.append(f'<span class="ck-chip">{u["tier"][e["tier"]]}</span>')
    meta = [tr("standards", e["standard"], lang)]
    if e["module"]:
        meta.append(e["module"])
    if e["engines"]:
        meta.append(", ".join(tr("engines", x, lang) for x in e["engines"]))
    out = [f'<div class="ck-card"><div class="ck-top">{"".join(chips)}</div>',
           f'<div class="ck-title">{e_(t["title"])}</div>',
           f'<div class="ck-meta">{e_(" · ".join(meta))}</div>']
    if e["tier"] == "sae":
        out.append(f'<div class="ck-desc">{e_(s["sae_only"])}</div>')
    else:
        if t["description"]:
            out.append(f'<div class="ck-desc">{e_(t["description"])}</div>')
        secs = [f'<div class="ck-sec"><h4>{s[k]}</h4><ul>{"".join(f"<li>{e_(x)}</li>" for x in t[k])}</ul></div>'
                for k in ("symptoms", "causes", "actions") if t[k]]
        out.append(f'<div class="ck-grid">{"".join(secs)}</div>')
        out.append(f'<div class="ck-drive s{e["severity"]}"><b>{s["drive"]}:</b> {e_(s["sev"][e["severity"]])}</div>')
        if t["note"]:
            out.append(f'<div class="ck-note"><b>{s["note"]}:</b> {e_(t["note"])}</div>')
        if e["aliases"]:
            out.append(f'<div class="ck-note"><b>{s["alias"]}:</b> {e_(", ".join(e["aliases"]))}</div>')
    out.append(f'<div class="ck-foot"><span>{s["source"]}: {e_(tr("sources", e["source"], lang))}</span>'
               f'<a href="?code={e_(e["code"])}&lang={lang}" target="_self">{u["copy"]} ↗</a></div></div>')
    return "".join(out)


def msg(text):
    st.markdown(f'<div class="ck-msg">{e_(text)}</div>', unsafe_allow_html=True)


def show(m, query, lang, engine, read_codes=None):
    u, s = UI[lang], GT[lang]
    r = m.search(query)
    if r.reason == "unknown_code":
        msg(s["unknown"].format(codes=", ".join(r.unknown_codes)))
        return
    if r.abstain:
        msg(s["abstain"])
        return
    kb = m.kb
    if r.reason == "code":
        shown = [i for k, i in enumerate(r.matched)
                 if not any(kb[i]["code"] in kb[j]["aliases"] for j in r.matched[:k])]
        asked = set(read_codes or extract_codes(query, m.known)[0])
        # Pagrindinis atsakymas: įrašai su tuo pačiu kodu, tinkami pasirinktam varikliui.
        # BMW atitikmenys kitu kodu rodomi pagrindiniame sąraše tik pasirinkus jų variklį.
        mine = [i for i in shown if engine_match(kb[i], engine)
                and (kb[i]["code"] in asked or engine is not None)]
        other = [i for i in shown if i not in mine]
        for i in mine or other:
            st.markdown(card(kb[i], lang), unsafe_allow_html=True)
        if mine and other:
            with st.expander(f"{u['other_engines']} ({len(other)})"):
                for i in other:
                    st.markdown(card(kb[i], lang), unsafe_allow_html=True)
        rel = relations(kb, read_codes or [kb[i]["code"] for i in r.matched], lang)
        if rel:
            st.markdown(rel)
        if len({kb[i]["code"] for i in r.matched}) == 1:
            st.query_params.update(code=kb[r.matched[0]]["code"], lang=lang)
        return
    ranking = [i for i in r.ranking if engine_match(kb[i], engine)][:3]
    items = "".join(
        f'<a href="?code={e_(kb[i]["code"])}&lang={lang}" target="_self"><span class="ck-code">{e_(kb[i]["code"])}</span>'
        f'<span>{e_(kb[i]["i18n"][lang]["title"])}</span></a>' for i in ranking[1:])
    st.markdown(f'<div class="ck-tag">{e_(s["top"])}</div>', unsafe_allow_html=True)
    st.markdown(card(kb[ranking[0]], lang), unsafe_allow_html=True)
    if items:
        st.markdown(f'<div class="ck-list">{items}</div>', unsafe_allow_html=True)
    with st.expander(u["why"]):
        st.caption(f"{u['confidence']}: {r.confidence:.2f} ({u['threshold']} {m.tau:.2f})")
        ex = m.explain(query, ranking[0])
        st.dataframe({u["word"]: [w for w, _ in ex], u["weight"]: [round(v, 3) for _, v in ex]},
                     hide_index=True, use_container_width=True)


# ------------------------------------------------------------------ puslapis
st.markdown(CSS, unsafe_allow_html=True)
qp = st.query_params
if "lang" not in st.session_state:
    st.session_state.lang = qp.get("lang") if qp.get("lang") in LANGS else "lt"

head_l, head_r = st.columns([3, 1.2], vertical_alignment="center")
with head_r:
    lang = st.segmented_control("lang", list(LANGS), format_func=LANGS.get, key="lang",
                                label_visibility="collapsed")
lang = lang or "lt"
u = UI[lang]
with head_l:
    st.markdown(f'<div class="ck-logo"><span>Checkas</span></div><div class="ck-tag">{u["tagline"]}</div>',
                unsafe_allow_html=True)

m = model()
tab_search, tab_obd, tab_top, tab_about = st.tabs(u["tabs"])

with tab_search:
    q = st.text_input("q", value=qp.get("code", ""), placeholder=u["placeholder"],
                      label_visibility="collapsed")
    c1, c2 = st.columns([1, 1.4])
    with c1:
        eng = st.selectbox(u["engine"], [None] + ENGINES, format_func=lambda x: x or u["all_engines"])
    with c2:
        v = st.text_input(u["vin"], placeholder=u["vin_ph"], max_chars=17)
    if v:
        try:
            d = vinlib.decode(v)
        except ValueError as err:
            st.warning(str(err))
        else:
            k1, k2, k3 = st.columns(3)
            k1.metric(u["vin_maker"], d["manufacturer"] or u["not_bmw"])
            k2.metric(u["vin_year"], d["model_year"] or "–")
            k3.metric(u["vin_check"], u["vin_ok"] if d["check_digit_ok"] else "✕")
            if not d["check_digit_ok"]:
                st.caption(f"{u['vin_check']}: {u['vin_bad']}")
            if st.button(u["vin_nhtsa"]):
                try:
                    info = nhtsa(d["vin"])
                except OSError as err:
                    st.error(f"{u['vin_err']}: {err}")
                else:
                    if info:
                        st.json(info)
                    else:
                        st.info(u["vin_none"])
    if q:
        show(m, q, lang, eng)

with tab_obd:
    names = list(SCENARIOS)
    name = st.selectbox(u["scenario"], names,
                        format_func=lambda n: n if lang == "lt" else SCEN[n][0 if lang == "en" else 1])
    if st.button(u["read"], type="primary"):
        data = ObdReader(SCENARIOS[name]).read()
        codes = data["sae"] + data["bmw"]
        a, b = st.columns(2)
        a.metric(u["coolant"], f"{data['coolant_c']} °C")
        b.metric(u["rpm"], f"{data['rpm']} rpm")
        pills = "".join(f'<span class="ck-code">{e_(c)}</span>' for c in codes)
        st.markdown(f'<div class="ck-meta">{u["obd_sae"]}: {", ".join(data["sae"]) or u["none"]} · '
                    f'{u["obd_bmw"]}: {", ".join(data["bmw"]) or u["none"]}</div>'
                    f'<div class="ck-pills">{pills}</div>', unsafe_allow_html=True)
        show(m, " ".join(codes), lang, SCENARIOS[name].engine, codes)

with tab_top:
    by_code = {e["code"]: e for e in reversed(m.kb)}
    tiles = "".join(
        f'<a class="ck-tile" href="?code={c}&lang={lang}" target="_self"><div class="c">{c}</div>'
        f'<div class="t">{e_(by_code[c]["i18n"][lang]["title"])}</div></a>' for c in TOP)
    st.markdown(f'<div class="ck-tiles">{tiles}</div>', unsafe_allow_html=True)

with tab_about:
    tiers = {t: sum(e["tier"] == t for e in m.kb) for t in ("bmw", "n55", "sae")}
    st.markdown(u["about"].format(**tiers))
