import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
from generator import compose  # noqa: E402
from obd_sim import (SCENARIOS, ObdReader, SimulatedBMW, decode_sae,  # noqa: E402
                     encode_sae)
from retrievers import HybridRetriever, load_kb  # noqa: E402
from text_norm import extract_codes  # noqa: E402

KB = load_kb()
MODEL = HybridRetriever(KB, 0.0, 0.14)


def test_sae_roundtrip_all_codes():
    for letter in "PCBU":
        for first in "0123":
            for rest in range(0x1000):
                code = f"{letter}{first}{rest:03X}"
                b = [int(x, 16) for x in encode_sae(code).split()]
                assert decode_sae(*b) == code


def test_random_cars_read_back_exactly():
    rng = random.Random(0)
    is_sae = re.compile(r"[PCBU][0-3][0-9A-F]{3}").fullmatch
    sae = [e["code"] for e in KB if is_sae(e["code"])]
    e_hex = [e["code"] for e in KB if len(e["code"]) == 4 and not is_sae(e["code"])]
    f_hex = [e["code"] for e in KB if len(e["code"]) == 6]
    for _ in range(500):
        series = rng.choice("EF")
        car = SimulatedBMW("test", "N", series, rng.sample(sae, rng.randint(0, 5)),
                           rng.sample(e_hex if series == "E" else f_hex, rng.randint(0, 4)))
        expected = (list(car.sae_codes), list(car.bmw_codes))
        data = ObdReader(car).read()
        assert (data["sae"], data["bmw"]) == expected


def test_scenarios_produce_answers():
    for car in SCENARIOS.values():
        data = ObdReader(car).read()
        codes = data["sae"] + data["bmw"]
        text = compose(KB, MODEL.search(" ".join(codes)), codes)
        for c in codes:
            assert c in text


def test_code_extraction_noise():
    known = {e["code"] for e in KB} | {a for e in KB for a in e["aliases"]}
    assert extract_codes("PO301", known)[0] == ["P0301"]
    assert extract_codes("p 0171 ir 0x2a82", known)[0] == ["P0171", "2A82"]
    assert extract_codes("F10 520d, 2008 m.", known) == ([], [])
    assert extract_codes("klaida P1234", known) == ([], ["P1234"])


def test_unknown_code_abstains():
    r = MODEL.search("meta P1234")
    assert r.abstain and "nėra" in compose(KB, r)


def test_vin_check_digit_and_year():
    from datetime import date
    from vin import decode
    d = decode("1M8GDM9AXKP042788", date(2026, 12, 2))
    assert d["check_digit_ok"] and d["model_year"] == 2019 and not d["is_bmw_group"]
    assert decode("wbaph5c55ba123456", date(2026, 12, 2))["manufacturer"] == "BMW AG"
    for bad in ["WBA123", "WBAPH5C55BA12345O"]:
        try:
            decode(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_every_entry_has_three_languages():
    for e in KB:
        for lang in ("lt", "en", "ru"):
            assert e["i18n"][lang]["title"], (e["code"], lang)
            if e["tier"] != "sae":
                t = e["i18n"][lang]
                assert t["description"] or t["causes"] or t["actions"], (e["code"], lang)
        assert e["i18n"]["lt"]["title"] == e["title"]


def test_dme_specific_code_has_both_meanings():
    r = MODEL.search("29CC")
    engines = {KB[i]["engines"][0] for i in r.matched if KB[i]["code"] == "29CC"}
    assert engines == {"N54 (MSD80)", "N55 (MEVD17.2)"}


def test_answers_in_english_and_russian():
    r = MODEL.search("P0171")
    assert "Possible causes" in compose(KB, r, lang="en")
    assert "Возможные причины" in compose(KB, r, lang="ru")
    r = MODEL.search("двигатель троит, пропуски зажигания")
    assert not r.abstain and KB[r.ranking[0]]["system"] == "Uždegimas ir kaitinimas"
