import json
from datetime import date, timedelta

def nacti_konfiguraci(cesta):
    with cesta.open(encoding="utf-8") as soubor:
        konfigurace = json.load(soubor)

    if not isinstance(konfigurace, dict):
        raise ValueError("Konfigurace musi byt JSON objekt.")

    datum_od = konfigurace.get("datum_od")

    if not isinstance(datum_od, str):
        raise ValueError("Datum od musi byt text ve formatu RRRR-MM-DD.")

    try:
        zacatek = date.fromisoformat(datum_od)
    except ValueError:
        raise ValueError("Neplatne datum od. Pouzij format RRRR-MM-DD.")

    if zacatek.isoformat() != datum_od:
        raise ValueError("Datum od musi mit format RRRR-MM-DD.")

    pocet_dnu = konfigurace.get("pocet_dnu")

    if type(pocet_dnu) is not int or pocet_dnu < 1:
        raise ValueError("Pocet dnu musi byt kladne cele cislo.")

    dny = []

    for posun in range(pocet_dnu):
        den = zacatek + timedelta(days=posun)
        dny.append(den.isoformat())

    konfigurace["dny"] = dny

    for polozka in ("lekari", "dny"):
        hodnoty = konfigurace.get(polozka)

        if not isinstance(hodnoty, list) or not hodnoty:
            raise ValueError(
                f"Polozka '{polozka}' musi byt neprazdny seznam."
            )

        for hodnota in hodnoty:
            if not isinstance(hodnota, str) or not hodnota.strip():
                raise ValueError(
                    f"Polozka '{polozka}' musi obsahovat neprazdne texty."
                )

        if len(hodnoty) != len(set(hodnoty)):
            raise ValueError(
                f"Polozka '{polozka}' obsahuje duplicitni hodnoty."
            )

    nedostupnost = konfigurace.get("nedostupnost", {})

    if not isinstance(nedostupnost, dict):
        raise ValueError("Nedostupnost musi byt JSON objekt.")

    for lekar, zakazane_dny in nedostupnost.items():
        if lekar not in konfigurace["lekari"]:
            raise ValueError(f"Neznamy lekar v nedostupnosti: {lekar}")

        if not isinstance(zakazane_dny, list):
            raise ValueError(
                f"Nedostupnost lekare {lekar} musi byt seznam."
            )

        for den in zakazane_dny:
            if den not in konfigurace["dny"]:
                raise ValueError(f"Neznamy den v nedostupnosti: {den}")

    konfigurace["nedostupnost"] = nedostupnost

    odpocinek = konfigurace.get("odpocinek_po_nocni", False)

    if not isinstance(odpocinek, bool):
        raise ValueError("Odpocinek po nocni musi byt true nebo false.")

    konfigurace["odpocinek_po_nocni"] = odpocinek

    obsazeni = konfigurace.get("obsazeni", {"denni": 1, "nocni": 1})

    if not isinstance(obsazeni, dict):
        raise ValueError("Obsazeni musi byt JSON objekt.")

    for typ in ("denni", "nocni"):
        pocet = obsazeni.get(typ)

        if type(pocet) is not int or pocet < 1:
            raise ValueError(f"Obsazeni '{typ}' musi byt kladne cele cislo.")

    povolene = konfigurace.get("povolene_sluzby", {})

    if not isinstance(povolene, dict):
        raise ValueError("Povolene sluzby musi byt JSON objekt.")

    for lekar, sluzby in povolene.items():
        if lekar not in konfigurace["lekari"]:
            raise ValueError(f"Neznamy lekar: {lekar}")

        if not isinstance(sluzby, list) or not sluzby:
            raise ValueError(f"Povolene sluzby lekare {lekar} musi byt seznam.")

        for typ in sluzby:
            if typ not in ("denni", "nocni"):
                raise ValueError(f"Neznamy typ sluzby: {typ}")

    pracovni = konfigurace.get("jen_pracovni_dny", [])

    if not isinstance(pracovni, list):
        raise ValueError("Jen pracovni dny musi byt seznam.")

    for lekar in pracovni:
        if lekar not in konfigurace["lekari"]:
            raise ValueError(f"Neznamy lekar: {lekar}")

    konfigurace["obsazeni"] = obsazeni
    konfigurace["povolene_sluzby"] = povolene
    konfigurace["jen_pracovni_dny"] = pracovni

    pocet_procesu = konfigurace.get("pocet_procesu", 2)

    if type(pocet_procesu) is not int or pocet_procesu < 1:
        raise ValueError("Pocet procesu musi byt kladne cele cislo.")

    konfigurace["pocet_procesu"] = pocet_procesu

    rezim = konfigurace.get("rezim", "vse")

    if rezim not in ("vse", "limit", "timeout"):
        raise ValueError("Rezim musi byt vse, limit nebo timeout.")

    limit = konfigurace.get("limit_reseni", 1)

    if type(limit) is not int or limit < 1:
        raise ValueError("Limit reseni musi byt kladne cele cislo.")

    timeout = konfigurace.get("timeout_s", 10)

    if type(timeout) is not int or timeout < 1:
        raise ValueError("Timeout musi byt kladny cely pocet sekund.")

    konfigurace["rezim"] = rezim
    konfigurace["limit_reseni"] = limit
    konfigurace["timeout_s"] = timeout

    return konfigurace