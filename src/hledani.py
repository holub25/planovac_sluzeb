from itertools import combinations

from pravidla import muze_slouzit


def najdi_rozpisy(konfigurace, zacatek=(), kontrola=None):
    rozpis = list(zacatek)
    pocet_sluzeb = len(konfigurace["dny"]) * 2

    def dopln_sluzbu():
        if kontrola is not None:
            kontrola()

        index_sluzby = len(rozpis)

        if index_sluzby == pocet_sluzeb:
            yield tuple(rozpis)
            return

        typ = "nocni" if index_sluzby % 2 == 1 else "denni"
        pocet = konfigurace["obsazeni"][typ]

        dostupni = []

        for lekar in konfigurace["lekari"]:
            if muze_slouzit(lekar, index_sluzby, rozpis, konfigurace):
                dostupni.append(lekar)

        for skupina in combinations(dostupni, pocet):
            rozpis.append(skupina)
            yield from dopln_sluzbu()
            rozpis.pop()

    yield from dopln_sluzbu()