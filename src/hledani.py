from itertools import combinations

from pravidla import (
    muze_slouzit,
    skupina_vyhovuje,
    minima_splnena,
    pozadovany_pocet,
    minima_dosazitelna,
)


def najdi_rozpisy(
    konfigurace, zacatek=(), kontrola=None, prvni_lekar=None
):
    rozpis = list(zacatek)
    pocet_sluzeb = len(konfigurace["dny"]) * 2

    def dopln_sluzbu():
        if kontrola is not None:
            kontrola()

        index_sluzby = len(rozpis)

        if not minima_dosazitelna(rozpis, konfigurace):
            return

        if index_sluzby == pocet_sluzeb:
            if minima_splnena(rozpis, konfigurace):
                yield tuple(rozpis)

            return

        typ = "nocni" if index_sluzby % 2 == 1 else "denni"
        den = konfigurace["dny"][index_sluzby // 2]
        pocet = pozadovany_pocet(den, typ, konfigurace)

        dostupni = []

        for lekar in konfigurace["lekari"]:
            if kontrola is not None:
                kontrola(False)

            if muze_slouzit(lekar, index_sluzby, rozpis, konfigurace):
                dostupni.append(lekar)

        if index_sluzby == 0 and prvni_lekar is not None:
            prvni = konfigurace["lekari"][prvni_lekar]

            if prvni not in dostupni:
                return

            dostupni_set = set(dostupni)

            zbyvajici = [
                lekar
                for lekar in konfigurace["lekari"][prvni_lekar + 1:]
                if lekar in dostupni_set
            ]

            skupiny = (
                (prvni,) + zbytek
                for zbytek in combinations(zbyvajici, pocet - 1)
            )
        else:
            skupiny = combinations(dostupni, pocet)

        for skupina in skupiny:
            if kontrola is not None:
                kontrola(False)

            if not skupina_vyhovuje(skupina, typ, konfigurace, den):
                continue

            rozpis.append(skupina)
            yield from dopln_sluzbu()
            rozpis.pop()

    yield from dopln_sluzbu()