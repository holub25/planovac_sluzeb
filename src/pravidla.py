from datetime import date


def muze_slouzit(lekar, index_sluzby, rozpis, konfigurace):
    index_dne = index_sluzby // 2
    den = konfigurace["dny"][index_dne]
    je_nocni = index_sluzby % 2 == 1
    typ = "nocni" if je_nocni else "denni"

    if den in konfigurace["nedostupnost"].get(lekar, []):
        return False

    povolene = konfigurace["povolene_sluzby"].get(
        lekar, ["denni", "nocni"]
    )

    if typ not in povolene:
        return False

    je_vikend = date.fromisoformat(den).weekday() >= 5

    if je_vikend and lekar in konfigurace["jen_pracovni_dny"]:
        return False

    if je_nocni and lekar in rozpis[-1]:
        return False

    if konfigurace["odpocinek_po_nocni"]:
        if not je_nocni and index_dne > 0 and lekar in rozpis[-1]:
            return False

    return maximum_dovoluje(
        lekar, index_sluzby, rozpis, konfigurace
    )

def skupina_vyhovuje(skupina, typ_sluzby, konfigurace):
    kvalifikace = konfigurace["kvalifikace"]
    pozadovane = konfigurace["pozadovane_kvalifikace"][typ_sluzby]

    for kvalifikace_sluzby in pozadovane:
        ma_kvalifikaci = any(
            kvalifikace_sluzby in kvalifikace.get(lekar, [])
            for lekar in skupina
        )

        if not ma_kvalifikaci:
            return False

    for lekar, doprovod in konfigurace["doprovod"].items():
        if lekar in skupina:
            if not any(kolega in skupina for kolega in doprovod):
                return False

    for prvni, druhy in konfigurace["neslucitelni"]:
        if prvni in skupina and druhy in skupina:
            return False

    return True


def spocitej_sluzby(lekar, rozpis, dny, od, do):
    pocet = 0

    for index, skupina in enumerate(rozpis):
        den = dny[index // 2]

        if od <= den <= do and lekar in skupina:
            pocet += 1

    return pocet


def maximum_dovoluje(lekar, index_sluzby, rozpis, konfigurace):
    den = konfigurace["dny"][index_sluzby // 2]

    for pravidlo in konfigurace["limity_sluzeb"]:
        if pravidlo["lekar"] != lekar:
            continue

        if not pravidlo["od"] <= den <= pravidlo["do"]:
            continue

        pocet = spocitej_sluzby(
            lekar,
            rozpis,
            konfigurace["dny"],
            pravidlo["od"],
            pravidlo["do"],
        )

        if pocet >= pravidlo["max"]:
            return False

    return True


def minima_splnena(rozpis, konfigurace):
    for pravidlo in konfigurace["limity_sluzeb"]:
        pocet = spocitej_sluzby(
            pravidlo["lekar"],
            rozpis,
            konfigurace["dny"],
            pravidlo["od"],
            pravidlo["do"],
        )

        if pocet < pravidlo["min"]:
            return False

    return True

def pozadovany_pocet(den, typ_sluzby, konfigurace):
    for zmena in konfigurace["zmeny_obsazeni"]:
        if zmena["od"] <= den <= zmena["do"]:
            return zmena[typ_sluzby]

    if date.fromisoformat(den).weekday() >= 5:
        return konfigurace["obsazeni_vikend"][typ_sluzby]

    return konfigurace["obsazeni"][typ_sluzby]