from datetime import date


def muze_slouzit(lekar, index_sluzby, rozpis, konfigurace):
    index_dne = index_sluzby // 2
    den = konfigurace["dny"][index_dne]
    je_nocni = index_sluzby % 2 == 1
    typ = "nocni" if je_nocni else "denni"

    if den in konfigurace["nedostupnost"].get(lekar, []):
        return False

    povolene = povolene_sluzby_pro_den(lekar, den, konfigurace)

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

    if not dodrzuje_rady(lekar, index_sluzby, rozpis, konfigurace):
        return False

    return maximum_dovoluje(
        lekar, index_sluzby, rozpis, konfigurace
    )

def skupina_vyhovuje(skupina, typ_sluzby, konfigurace, den):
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

    for pravidlo in konfigurace["omezeni_dvojic"]:
        if not pravidlo["od"] <= den <= pravidlo["do"]:
            continue

        prvni, druhy = pravidlo["lekari"]

        if prvni in skupina and druhy in skupina:
            den_tydne = date.fromisoformat(den).weekday()

            if den_tydne not in pravidlo["povolene_dny"]:
                return False

    return True


def spocitej_sluzby(lekar, rozpis, dny, od, do, typ="vse"):
    pocet = 0

    for index, skupina in enumerate(rozpis):
        den = dny[index // 2]
        typ_sluzby = "nocni" if index % 2 == 1 else "denni"

        if typ != "vse" and typ != typ_sluzby:
            continue

        if od <= den <= do and lekar in skupina:
            pocet += 1

    return pocet


def maximum_dovoluje(lekar, index_sluzby, rozpis, konfigurace):
    den = konfigurace["dny"][index_sluzby // 2]
    typ_sluzby = "nocni" if index_sluzby % 2 == 1 else "denni"

    for pravidlo in konfigurace["limity_sluzeb"]:
        if pravidlo["lekar"] != lekar:
            continue

        if pravidlo["typ"] not in ("vse", typ_sluzby):
            continue

        if not pravidlo["od"] <= den <= pravidlo["do"]:
            continue

        pocet = spocitej_sluzby(
            lekar,
            rozpis,
            konfigurace["dny"],
            pravidlo["od"],
            pravidlo["do"],
            pravidlo["typ"],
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
            pravidlo["typ"],
        )

        if pocet < pravidlo["min"]:
            return False

    return True

def minima_dosazitelna(rozpis, konfigurace):
    dny = konfigurace["dny"]

    for pravidlo in konfigurace["limity_sluzeb"]:
        if pravidlo["min"] == 0:
            continue

        lekar = pravidlo["lekar"]

        pocet = spocitej_sluzby(
            lekar,
            rozpis,
            dny,
            pravidlo["od"],
            pravidlo["do"],
            pravidlo["typ"],
        )

        if pocet >= pravidlo["min"]:
            continue

        uz_pracoval = {
            index // 2
            for index, skupina in enumerate(rozpis)
            if lekar in skupina
        }

        zbyvajici_dny = set()

        for index in range(len(rozpis), len(dny) * 2):
            index_dne = index // 2
            typ = "nocni" if index % 2 == 1 else "denni"

            if index_dne in uz_pracoval:
                continue

            if pravidlo["typ"] not in ("vse", typ):
                continue

            if pravidlo["od"] <= dny[index_dne] <= pravidlo["do"]:
                zbyvajici_dny.add(index_dne)

        if pocet + len(zbyvajici_dny) < pravidlo["min"]:
            return False

    return True

def pozadovany_pocet(den, typ_sluzby, konfigurace):
    for zmena in konfigurace["zmeny_obsazeni"]:
        if zmena["od"] <= den <= zmena["do"]:
            return zmena[typ_sluzby]

    if date.fromisoformat(den).weekday() >= 5:
        return konfigurace["obsazeni_vikend"][typ_sluzby]

    return konfigurace["obsazeni"][typ_sluzby]

def delka_predchozi_rady(lekar, index_dne, rozpis, jen_nocni):
    pocet = 0

    for den in range(index_dne - 1, -1, -1):
        denni = rozpis[den * 2]
        nocni = rozpis[den * 2 + 1]

        if jen_nocni:
            pracoval = lekar in nocni
        else:
            pracoval = lekar in denni or lekar in nocni

        if not pracoval:
            break

        pocet += 1

    return pocet


def dodrzuje_rady(lekar, index_sluzby, rozpis, konfigurace):
    index_dne = index_sluzby // 2

    maximum = konfigurace["max_dnu_po_sobe"].get(lekar)

    if maximum is not None:
        predchozi = delka_predchozi_rady(
            lekar, index_dne, rozpis, jen_nocni=False
        )

        if predchozi >= maximum:
            return False

    je_nocni = index_sluzby % 2 == 1
    maximum_noci = konfigurace["max_nocnich_po_sobe"].get(lekar)

    if je_nocni and maximum_noci is not None:
        predchozi = delka_predchozi_rady(
            lekar, index_dne, rozpis, jen_nocni=True
        )

        if predchozi >= maximum_noci:
            return False

    return True

def povolene_sluzby_pro_den(lekar, den, konfigurace):
    for pravidlo in konfigurace["povolene_sluzby_v_obdobi"]:
        if pravidlo["lekar"] != lekar:
            continue

        if pravidlo["od"] <= den <= pravidlo["do"]:
            return pravidlo["sluzby"]

    return konfigurace["povolene_sluzby"].get(
        lekar, ["denni", "nocni"]
    )

def ohodnot_rozpis(rozpis, konfigurace):
    skore = 0

    for index, skupina in enumerate(rozpis):
        typ = "nocni" if index % 2 == 1 else "denni"

        for lekar in skupina:
            if konfigurace["preference"].get(lekar) == typ:
                skore += 1

    return skore

def nedostatek_personalu(konfigurace):
    for den in konfigurace["dny"]:
        dostupni = {
            "denni": set(),
            "nocni": set(),
        }

        vikend = date.fromisoformat(den).weekday() >= 5

        for lekar in konfigurace["lekari"]:
            if den in konfigurace["nedostupnost"].get(lekar, []):
                continue

            if vikend and lekar in konfigurace["jen_pracovni_dny"]:
                continue

            for typ in povolene_sluzby_pro_den(lekar, den, konfigurace):
                dostupni[typ].add(lekar)

        denni = pozadovany_pocet(den, "denni", konfigurace)
        nocni = pozadovany_pocet(den, "nocni", konfigurace)

        if len(dostupni["denni"]) < denni:
            return f"{den}: nedostatek lekaru na denni sluzbu"

        if len(dostupni["nocni"]) < nocni:
            return f"{den}: nedostatek lekaru na nocni sluzbu"

        vsichni = dostupni["denni"] | dostupni["nocni"]

        if len(vsichni) < denni + nocni:
            return f"{den}: nedostatek ruznych lekaru pro obe sluzby"

    return None