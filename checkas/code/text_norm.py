"""Lietuviško teksto normalizavimas ir DTC kodų išskyrimas iš laisvo teksto."""
import re

_DIACR = str.maketrans("ąčęėįšųūžĄČĘĖĮŠŲŪŽёЁ", "aceeisuuzACEEISUUZеЕ")

# Lietuvių kalbos galūnės be diakritikų, ilgiausios pirmos.
_SUFFIXES = sorted("""
iuose iams iems uose iais iose ymas imas iasi ams oms ems ims yse ose ese iai
ius iui ais ias ios iam osi esi asi iu ia as is ys us os es ai ei ui au ti si
a e i o u y
""".split(), key=len, reverse=True)

_WORD = re.compile(r"[a-z0-9а-я]+")


def strip_diacritics(text: str) -> str:
    return text.translate(_DIACR)


def normalize(text: str) -> str:
    return strip_diacritics(text.lower())


def stem(token: str) -> str:
    """Lengvas galūnių nukirpimas: kamienas turi likti bent 3 raidžių."""
    if token.isdigit():
        return token
    for suf in _SUFFIXES:
        if token.endswith(suf) and len(token) - len(suf) >= 3:
            return token[: -len(suf)]
    return token


def tokens(text: str) -> list[str]:
    return [stem(t) for t in _WORD.findall(normalize(text))]


# --- DTC kodų išskyrimas ----------------------------------------------------
# SAE: raidė + 4 ženklai; leidžiame tarpą/brūkšnelį ir raidę O vietoj nulio.
_SAE = re.compile(r"(?<![A-Z0-9])([PCBU])[\s\-]?([0-3O])[\s\-]?([0-9A-FO]{3})(?![A-Z0-9])")
# BMW: 4 arba 6 hex ženklai, galimas 0x priešdėlis.
_HEX = re.compile(r"(?<![A-Z0-9])(?:0X)?([0-9A-F]{6}|[0-9A-F]{4})(?![A-Z0-9])")
# BMW dyzelinių modelių žymėjimai (320d, 520d, 118d) atrodo kaip hex kodai.
_MODEL = re.compile(r"^\d{3}D$")


def extract_codes(text: str, known: set[str]) -> tuple[list[str], list[str]]:
    """Grąžina (žinomi kodai, nežinomi kodai) eilės tvarka.

    Grynai dešimtainis skaičius (pvz. metai 2008), BMW modelio žymėjimas
    (pvz. 320d) ir vien raidžių hex (pvz. CDAB) laikomi kodu tik tada, kai jie
    yra žinių bazėje; kiti hex su skaitmenimis ir raidėmis bei SAE formatas
    laikomi kodais visada.
    """
    up = text.upper()
    found_known, found_unknown = [], []

    def push(code):
        target = found_known if code in known else found_unknown
        if code not in target:
            target.append(code)

    for m in _SAE.finditer(up):
        code = (m.group(1) + m.group(2) + m.group(3)).replace("O", "0")
        push(code)
    sae_free = _SAE.sub(" ", up)
    for m in _HEX.finditer(sae_free):
        code = m.group(1)
        # Vien raidžių hex (pvz. CDAB) yra kodas tik tada, kai jis yra bazėje,
        # kitaip žodžiai kaip „FACE“ būtų laikomi nežinomais kodais.
        if not any(c.isdigit() for c in code) and code not in known:
            continue
        if (code.isdigit() or _MODEL.match(code)) and code not in known:
            continue
        push(code)
    return found_known, found_unknown
