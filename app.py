"""Streamlit demonstracija. Paleidimas: streamlit run app.py"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "code"))
from explain import load_model  # noqa: E402
from generator import compose  # noqa: E402
from obd_sim import SCENARIOS, ObdReader  # noqa: E402

st.set_page_config(page_title="BMW DTC paaiškinimas", page_icon="🔧")
st.title("BMW klaidų kodų paaiškinimas")
st.caption("RAG sistema: kodų paieška + simbolių n-gramų paieška žinių bazėje, atsakymas lietuviškai. "
           "Sistema pataria, bet nevaldo automobilio.")


@st.cache_resource
def model():
    return load_model()


m = model()
tab_text, tab_obd = st.tabs(["Įvesti kodą ar simptomus", "Nuskaityti iš automobilio (imitacija)"])

with tab_text:
    q = st.text_input("Kodas arba gedimo aprašymas",
                      placeholder="pvz. P0301, 2A82 arba „turbo nepučia, nėra traukos“")
    if q:
        r = m.search(q)
        st.markdown(compose(m.kb, r))
        if r.reason == "text" and not r.abstain:
            with st.expander("Kodėl šis rezultatas?"):
                st.write(f"Pasitikėjimas: {r.confidence:.2f} (slenkstis {m.tau:.2f})")
                st.table({"Žodis": [w for w, _ in m.explain(q, r.ranking[0])],
                          "Indėlis į panašumą": [round(s, 3) for _, s in m.explain(q, r.ranking[0])]})

with tab_obd:
    name = st.selectbox("Imituojamas automobilis ir gedimas", list(SCENARIOS))
    if st.button("Nuskaityti klaidas per ELM327"):
        data = ObdReader(SCENARIOS[name]).read()
        codes = data["sae"] + data["bmw"]
        st.write(f"**OBD-II (03 režimas):** {', '.join(data['sae']) or 'nėra'}  \n"
                 f"**BMW DME/DDE atmintis:** {', '.join(data['bmw']) or 'nėra'}  \n"
                 f"**Aušinimo skystis:** {data['coolant_c']} °C · **Apsukos:** {data['rpm']} aps./min")
        st.markdown(compose(m.kb, m.search(" ".join(codes)), codes))
