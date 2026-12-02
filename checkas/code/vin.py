"""VIN dekodavimas: struktūros patikra, kontrolinis skaitmuo (ISO 3779),
gamintojas pagal WMI, modelio metai ir, jei reikia, NHTSA vPIC duomenys."""
import json
import re
import urllib.request
from datetime import date

_TRANS = {**{str(d): d for d in range(10)},
          **dict(zip("ABCDEFGH", range(1, 9))), **dict(zip("JKLMN", range(1, 6))), "P": 7, "R": 9,
          **dict(zip("STUVWXYZ", range(2, 10)))}
_WEIGHTS = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2]
_YEAR = "ABCDEFGHJKLMNPRSTVWXY123456789"   # 1980 + indeksas, kartojasi kas 30 metų
WMI = {
    "WBA": "BMW AG", "WBS": "BMW M GmbH", "WBY": "BMW i", "WBX": "BMW (X serija)",
    "4US": "BMW Manufacturing (JAV)", "5UX": "BMW Manufacturing (JAV)", "5UM": "BMW M (JAV)",
    "5YM": "BMW M (JAV)", "WMW": "MINI", "WMZ": "MINI", "LBV": "BMW Brilliance (Kinija)",
}
_VIN = re.compile(r"[A-HJ-NPR-Z0-9]{17}")


def check_digit(vin: str) -> str:
    r = sum(_TRANS[c] * w for c, w in zip(vin, _WEIGHTS)) % 11
    return "X" if r == 10 else str(r)


def decode(vin: str, today: date | None = None) -> dict:
    vin = vin.strip().upper()
    if not _VIN.fullmatch(vin):
        raise ValueError("VIN turi būti 17 ženklų be raidžių I, O ir Q")
    today = today or date.today()
    i = _YEAR.index(vin[9]) if vin[9] in _YEAR else None
    year = None
    if i is not None:
        year = 1980 + i
        while year + 30 <= today.year + 1:
            year += 30
    return {
        "vin": vin,
        "wmi": vin[:3],
        "manufacturer": WMI.get(vin[:3]),
        "is_bmw_group": vin[:3] in WMI,
        "check_digit_ok": vin[8] == check_digit(vin),
        "model_year": year,
        "plant": vin[10],
        "serial": vin[11:],
    }


def nhtsa(vin: str, timeout: float = 10) -> dict:
    """NHTSA vPIC duomenys (modelis, variklis). Europinėms BMW dažnai neišsamūs."""
    url = f"https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/{vin}?format=json"
    with urllib.request.urlopen(url, timeout=timeout) as r:
        data = json.load(r)["Results"][0]
    keys = {"Make": "make", "Model": "model", "ModelYear": "year", "Series": "series",
            "BodyClass": "body", "DisplacementL": "displacement_l",
            "EngineCylinders": "cylinders", "EngineModel": "engine", "FuelTypePrimary": "fuel",
            "DriveType": "drive", "TransmissionStyle": "transmission", "PlantCountry": "plant_country"}
    return {v: data[k] for k, v in keys.items() if data.get(k)}
