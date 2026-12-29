import json
from datetime import date, timedelta

def over_skupinova_pravidla(konfigurace):
    lekari = konfigurace["lekari"]
    kvalifikace = konfigurace.get("kvalifikace", {})

    if not isinstance(kvalifikace, dict):
        raise ValueError("Kvalifikace musi byt JSON objekt.")

    for lekar, seznam in kvalifikace.items():
        if lekar not in lekari:
            raise ValueError(f"Neznamy lekar v kvalifikacich: {lekar}")

        if not isinstance(seznam, list):
            raise ValueError(f"Kvalifikace lekare {lekar} musi byt seznam.")

        for nazev in seznam:
            if not isinstance(nazev, str) or not nazev.strip():
                raise ValueError("Nazev kvalifikace musi byt neprazdny text.")

    pozadovane = konfigurace.get("pozadovane_kvalifikace", {})

    if not isinstance(pozadovane, dict):
        raise ValueError("Pozadovane kvalifikace musi byt JSON objekt.")

    for typ, seznam in pozadovane.items():
        if typ not in ("denni", "nocni"):
            raise ValueError(f"Neznamy typ sluzby: {typ}")

        if not isinstance(seznam, list):
            raise ValueError("Pozadovane kvalifikace musi byt seznam.")

        for nazev in seznam:
            if not isinstance(nazev, str) or not nazev.strip():
                raise ValueError("Pozadovana kvalifikace musi byt text.")

    doprovod = konfigurace.get("doprovod", {})

    if not isinstance(doprovod, dict):
        raise ValueError("Doprovod musi byt JSON objekt.")

    for lekar, kolegove in doprovod.items():
        if lekar not in lekari:
            raise ValueError(f"Neznamy lekar v doprovodu: {lekar}")

        if not isinstance(kolegove, list) or not kolegove:
            raise ValueError("Doprovod musi byt neprazdny seznam lekaru.")

        for kolega in kolegove:
            if kolega not in lekari or kolega == lekar:
                raise ValueError(f"Neplatny doprovod lekare {lekar}: {kolega}")

    neslucitelni = konfigurace.get("neslucitelni", [])

    if not isinstance(neslucitelni, list):
        raise ValueError("Neslucitelni musi byt seznam dvojic.")

    for dvojice in neslucitelni:
        if not isinstance(dvojice, list) or len(dvojice) != 2:
            raise ValueError("Zakazana dvojice musi obsahovat dva lekare.")

        prvni, druhy = dvojice

        if prvni not in lekari or druhy not in lekari:
            raise ValueError("Zakazana dvojice obsahuje neznameho lekare.")

        if prvni == druhy:
            raise ValueError("Zakazana dvojice musi obsahovat ruzne lekare.")

    konfigurace["kvalifikace"] = kvalifikace
    konfigurace["pozadovane_kvalifikace"] = {
        "denni": pozadovane.get("denni", []),
        "nocni": pozadovane.get("nocni", []),
    }
    konfigurace["doprovod"] = doprovod
    konfigurace["neslucitelni"] = neslucitelni

def nacti_konfiguraci(cesta):
    with cesta.open(encoding="utf-8") as soubor:
        konfigurace = json.load(soubor)

    if not isinstance(konfigurace, dict):
        raise ValueError("Konfigurace musi byt JSON objekt.")

    povolene_polozky = {
        "lekari", "datum_od", "pocet_dnu", "dny",
        "obsazeni", "obsazeni_vikend", "zmeny_obsazeni",
        "nedostupnost", "odpocinek_po_nocni",
        "povolene_sluzby", "povolene_sluzby_v_obdobi",
        "jen_pracovni_dny", "pocet_procesu",
        "rezim", "limit_reseni", "timeout_s",
        "kvalifikace", "pozadovane_kvalifikace",
        "doprovod", "neslucitelni", "omezeni_dvojic",
        "limity_sluzeb", "max_dnu_po_sobe",
        "max_nocnich_po_sobe", "preference",
    }

    nezname = set(konfigurace) - povolene_polozky

    if nezname:
        raise ValueError(
            "Nezname polozky konfigurace: "
            + ", ".join(sorted(nezname))
        )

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

    if pocet_dnu > 366:
        raise ValueError("Najednou lze planovat nejvyse 366 dni.")

    try:
        zacatek + timedelta(days=pocet_dnu - 1)
    except OverflowError:
        raise ValueError(
            "Planovane obdobi presahuje rozsah kalendare."
        ) from None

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

    if type(pocet_procesu) is not int or not 1 <= pocet_procesu <= 61:
        raise ValueError("Pocet procesu musi byt cele cislo od 1 do 61.")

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

    over_skupinova_pravidla(konfigurace)
    over_limity_sluzeb(konfigurace)
    over_promenne_obsazeni(konfigurace)
    over_pravidla_rad(konfigurace)
    over_sluzby_v_obdobi(konfigurace)
    over_omezeni_dvojic(konfigurace)
    over_preference(konfigurace)

    return konfigurace

def over_limity_sluzeb(konfigurace):
    limity = konfigurace.get("limity_sluzeb", [])

    if not isinstance(limity, list):
        raise ValueError("Limity sluzeb musi byt seznam.")

    for pravidlo in limity:
        if not isinstance(pravidlo, dict):
            raise ValueError("Limit sluzeb musi byt JSON objekt.")

        lekar = pravidlo.get("lekar")

        if lekar not in konfigurace["lekari"]:
            raise ValueError(f"Neznamy lekar v limitu sluzeb: {lekar}")

        od = pravidlo.get("od")
        do = pravidlo.get("do")

        if od not in konfigurace["dny"] or do not in konfigurace["dny"]:
            raise ValueError("Obdobi limitu musi lezet v planovanem obdobi.")

        if od > do:
            raise ValueError("Zacatek limitu nesmi byt po jeho konci.")

        minimum = pravidlo.get("min")
        maximum = pravidlo.get("max")

        if type(minimum) is not int or minimum < 0:
            raise ValueError("Minimum sluzeb musi byt nezaporne cele cislo.")

        if type(maximum) is not int or maximum < minimum:
            raise ValueError("Maximum musi byt cele cislo alespon rovne minimu.")

        typ = pravidlo.get("typ", "vse")

        if typ not in ("vse", "denni", "nocni"):
            raise ValueError(
                "Typ limitu sluzeb musi byt vse, denni nebo nocni."
            )

        pravidlo["typ"] = typ

    konfigurace["limity_sluzeb"] = limity



def over_promenne_obsazeni(konfigurace):
    vikend = konfigurace.get(
        "obsazeni_vikend", konfigurace["obsazeni"].copy()
    )

    if not isinstance(vikend, dict):
        raise ValueError("Obsazeni vikendu musi byt JSON objekt.")

    for typ in ("denni", "nocni"):
        pocet = vikend.get(typ)

        if type(pocet) is not int or pocet < 1:
            raise ValueError(
                f"Vikendove obsazeni '{typ}' musi byt kladne cele cislo."
            )

    zmeny = konfigurace.get("zmeny_obsazeni", [])

    if not isinstance(zmeny, list):
        raise ValueError("Zmeny obsazeni musi byt seznam.")

    overene = []

    for zmena in zmeny:
        if not isinstance(zmena, dict):
            raise ValueError("Zmena obsazeni musi byt JSON objekt.")

        od = zmena.get("od")
        do = zmena.get("do")

        if od not in konfigurace["dny"] or do not in konfigurace["dny"]:
            raise ValueError(
                "Zmena obsazeni musi lezet v planovanem obdobi."
            )

        if od > do:
            raise ValueError("Zacatek zmeny nesmi byt po jejim konci.")

        for typ in ("denni", "nocni"):
            pocet = zmena.get(typ)

            if type(pocet) is not int or pocet < 1:
                raise ValueError(
                    f"Obsazeni '{typ}' musi byt kladne cele cislo."
                )

        for predchozi in overene:
            if od <= predchozi["do"] and do >= predchozi["od"]:
                raise ValueError(
                    "Obdobi zmen obsazeni se nesmeji prekryvat."
                )

        overene.append(zmena)

    konfigurace["obsazeni_vikend"] = vikend
    konfigurace["zmeny_obsazeni"] = zmeny

def over_pravidla_rad(konfigurace):
    for polozka in ("max_dnu_po_sobe", "max_nocnich_po_sobe"):
        pravidla = konfigurace.get(polozka, {})

        if not isinstance(pravidla, dict):
            raise ValueError(f"Polozka '{polozka}' musi byt JSON objekt.")

        for lekar, maximum in pravidla.items():
            if lekar not in konfigurace["lekari"]:
                raise ValueError(f"Neznamy lekar v '{polozka}': {lekar}")

            if type(maximum) is not int or maximum < 1:
                raise ValueError(
                    f"Maximum v '{polozka}' musi byt kladne cele cislo."
                )

        konfigurace[polozka] = pravidla

def over_sluzby_v_obdobi(konfigurace):
    pravidla = konfigurace.get("povolene_sluzby_v_obdobi", [])

    if not isinstance(pravidla, list):
        raise ValueError("Povolene sluzby v obdobi musi byt seznam.")

    overene = []

    for pravidlo in pravidla:
        if not isinstance(pravidlo, dict):
            raise ValueError("Pravidlo dostupnosti musi byt JSON objekt.")

        lekar = pravidlo.get("lekar")

        if lekar not in konfigurace["lekari"]:
            raise ValueError(f"Neznamy lekar v dostupnosti: {lekar}")

        od = pravidlo.get("od")
        do = pravidlo.get("do")

        if od not in konfigurace["dny"] or do not in konfigurace["dny"]:
            raise ValueError(
                "Obdobi dostupnosti musi lezet v planovanem obdobi."
            )

        if od > do:
            raise ValueError("Zacatek dostupnosti nesmi byt po jejim konci.")

        sluzby = pravidlo.get("sluzby")

        if not isinstance(sluzby, list):
            raise ValueError("Sluzby v obdobi musi byt seznam.")

        for typ in sluzby:
            if typ not in ("denni", "nocni"):
                raise ValueError(f"Neznamy typ sluzby: {typ}")

        for predchozi in overene:
            if predchozi["lekar"] != lekar:
                continue

            if od <= predchozi["do"] and do >= predchozi["od"]:
                raise ValueError(
                    f"Obdobi dostupnosti lekare {lekar} se prekryvaji."
                )

        overene.append(pravidlo)

    konfigurace["povolene_sluzby_v_obdobi"] = pravidla

def over_omezeni_dvojic(konfigurace):
    pravidla = konfigurace.get("omezeni_dvojic", [])

    if not isinstance(pravidla, list):
        raise ValueError("Omezeni dvojic musi byt seznam.")

    overene = []

    for pravidlo in pravidla:
        if not isinstance(pravidlo, dict):
            raise ValueError("Omezeni dvojice musi byt JSON objekt.")

        dvojice = pravidlo.get("lekari")

        if not isinstance(dvojice, list) or len(dvojice) != 2:
            raise ValueError("Dvojice musi obsahovat dva lekare.")

        prvni, druhy = dvojice

        if (
            prvni not in konfigurace["lekari"]
            or druhy not in konfigurace["lekari"]
        ):
            raise ValueError("Omezeni dvojice obsahuje neznameho lekare.")

        if prvni == druhy:
            raise ValueError("Dvojice musi obsahovat ruzne lekare.")

        dny = pravidlo.get("povolene_dny")

        if not isinstance(dny, list):
            raise ValueError("Povolene dny dvojice musi byt seznam.")

        for den in dny:
            if type(den) is not int or not 0 <= den <= 6:
                raise ValueError("Den tydne musi byt cele cislo od 0 do 6.")

        od = pravidlo.get("od", konfigurace["dny"][0])
        do = pravidlo.get("do", konfigurace["dny"][-1])

        if od not in konfigurace["dny"] or do not in konfigurace["dny"]:
            raise ValueError("Obdobi dvojice musi lezet v planovanem obdobi.")

        if od > do:
            raise ValueError("Zacatek obdobi dvojice nesmi byt po konci.")

        overene.append({
            "lekari": dvojice,
            "povolene_dny": dny,
            "od": od,
            "do": do,
        })

    konfigurace["omezeni_dvojic"] = overene

def over_preference(konfigurace):
    preference = konfigurace.get("preference", {})

    if not isinstance(preference, dict):
        raise ValueError("Preference musi byt JSON objekt.")

    for lekar, typ in preference.items():
        if lekar not in konfigurace["lekari"]:
            raise ValueError(f"Neznamy lekar v preferencich: {lekar}")

        if typ not in ("denni", "nocni"):
            raise ValueError("Preference musi byt denni nebo nocni.")

    konfigurace["preference"] = preference