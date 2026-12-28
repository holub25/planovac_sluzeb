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

    return True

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