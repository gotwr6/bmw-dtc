"""Imituotas BMW automobilis su ELM327 adapteriu ir klaidų nuskaitymas.

Imitatorius atsako tomis pačiomis eilutėmis, kokias grąžina tikras ELM327
adapteris, todėl parseriai (decode_mode03, decode_kwp18, decode_uds19) veiktų
ir su tikru adapteriu per nuoseklųjį prievadą.

Protokolai:
  OBD-II 03 režimas (ISO 15765 CAN) - bendri SAE kodai, atsakymas 43 NN ...
  KWP2000 0x18 (E serijos DME)      - 2 baitų BMW kodai + būsenos baitas
  UDS 0x19 02 (F/G serijos DME/DDE) - 3 baitų BMW kodai + būsenos baitas
"""
from dataclasses import dataclass, field

_LETTERS = "PCBU"


def encode_sae(code: str) -> str:
    """P0301 -> '03 01'. Pirmi 2 bitai raidė, kiti 2 bitai pirmas skaitmuo."""
    letter = _LETTERS.index(code[0])
    first = int(code[1])
    rest = int(code[2:], 16)
    value = (letter << 14) | (first << 12) | rest
    return f"{value >> 8:02X} {value & 0xFF:02X}"


def decode_sae(b1: int, b2: int) -> str:
    value = (b1 << 8) | b2
    return f"{_LETTERS[value >> 14]}{(value >> 12) & 0x3}{value & 0xFFF:03X}"


def _bytes(resp: str) -> list[int]:
    return [int(x, 16) for x in resp.split()]


def decode_mode03(resp: str) -> list[str]:
    data = _bytes(resp)
    if data[0] != 0x43:
        raise ValueError(f"ne 03 režimo atsakymas: {resp}")
    count = data[1]
    pairs = data[2:2 + 2 * count]
    return [decode_sae(pairs[i], pairs[i + 1]) for i in range(0, len(pairs), 2)]


def decode_kwp18(resp: str) -> list[str]:
    data = _bytes(resp)
    if data[0] != 0x58:
        raise ValueError(f"ne KWP2000 0x18 atsakymas: {resp}")
    count = data[1]
    body = data[2:2 + 3 * count]
    return [f"{body[i]:02X}{body[i + 1]:02X}" for i in range(0, len(body), 3)]


def decode_uds19(resp: str) -> list[str]:
    data = _bytes(resp)
    if data[0:2] != [0x59, 0x02]:
        raise ValueError(f"ne UDS 19 02 atsakymas: {resp}")
    body = data[3:]
    return [f"{body[i]:02X}{body[i + 1]:02X}{body[i + 2]:02X}"
            for i in range(0, len(body), 4)]


@dataclass
class SimulatedBMW:
    chassis: str                      # pvz. "E90 335i"
    engine: str                       # pvz. "N54"
    series: str                       # "E" arba "F"
    sae_codes: list[str] = field(default_factory=list)
    bmw_codes: list[str] = field(default_factory=list)
    coolant_c: int = 88
    rpm: int = 780

    def __post_init__(self):
        assert self.series in ("E", "F")
        want = 4 if self.series == "E" else 6
        for c in self.bmw_codes:
            assert len(c) == want, f"{self.series} serijos kodas turi būti {want} ženklų: {c}"

    def handle(self, cmd: str) -> str:
        cmd = cmd.strip().upper()
        if cmd == "ATZ":
            return "ELM327 v1.5"
        if cmd.startswith("AT"):
            return "OK"
        if cmd == "03":
            body = " ".join(encode_sae(c) for c in self.sae_codes)
            return f"43 {len(self.sae_codes):02X} {body}".strip()
        if cmd == "04":
            self.sae_codes, self.bmw_codes = [], []
            return "44"
        if cmd == "0105":
            return f"41 05 {self.coolant_c + 40:02X}"
        if cmd == "010C":
            v = self.rpm * 4
            return f"41 0C {v >> 8:02X} {v & 0xFF:02X}"
        if cmd == "18 02 FF FF" and self.series == "E":
            body = " ".join(f"{c[:2]} {c[2:]} E0" for c in self.bmw_codes)
            return f"58 {len(self.bmw_codes):02X} {body}".strip()
        if cmd == "19 02 FF" and self.series == "F":
            body = " ".join(f"{c[:2]} {c[2:4]} {c[4:]} 2F" for c in self.bmw_codes)
            return f"59 02 FF {body}".strip()
        return "NO DATA"


class ObdReader:
    """Skaito klaidas iš bet kokio objekto, turinčio handle(cmd) -> str."""

    def __init__(self, transport):
        self.t = transport
        if not self.t.handle("ATZ").startswith("ELM327"):
            raise ConnectionError("adapteris neatsako kaip ELM327")
        self.t.handle("ATE0")
        self.t.handle("ATSP6")

    def read(self) -> dict:
        sae = decode_mode03(self.t.handle("03"))
        if self.t.series == "E":
            bmw = decode_kwp18(self.t.handle("18 02 FF FF"))
        else:
            bmw = decode_uds19(self.t.handle("19 02 FF"))
        coolant = _bytes(self.t.handle("0105"))[2] - 40
        r = _bytes(self.t.handle("010C"))
        rpm = ((r[2] << 8) | r[3]) // 4
        return {"sae": sae, "bmw": bmw, "coolant_c": coolant, "rpm": rpm}


SCENARIOS = {
    "E90 335i N54: kuro slėgis": SimulatedBMW(
        "E90 335i", "N54", "E", ["P0087", "P0302"], ["29DC", "29F2", "29CE"]),
    "E90 325i N52: išmetimo VANOS": SimulatedBMW(
        "E90 325i", "N52", "E", ["P0015"], ["2A87"]),
    "F30 320d N47T: dalelių filtras": SimulatedBMW(
        "F30 320d", "N47T", "F", ["P2463"], ["245700"], coolant_c=91),
    "F10 535i N55: pripūtimas": SimulatedBMW(
        "F10 535i", "N55", "F", ["P0299"], ["120308"]),
    "E60 530i N52: liesas mišinys": SimulatedBMW(
        "E60 530i", "N52", "E", ["P0171"], [], coolant_c=60),
    "F30 320i N20: įsiurbimo VANOS": SimulatedBMW(
        "F30 320i", "N20", "F", ["P0011"], ["130108"]),
}
