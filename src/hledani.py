from itertools import combinations

from pravidla import muze_slouzit, skupina_vyhovuje, minima_splnena, pozadovany_pocet


def najdi_rozpisy(konfigurace, zacatek=(), kontrola=None):
    rozpis = list(zacatek)
    pocet_sluzeb = len(konfigurace["dny"]) * 2

    def dopln_sluzbu():
        if kontrola is not None:
            kontrola()

        index_sluzby = len(rozpis)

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

        for skupina in combinations(dostupni, pocet):
            if kontrola is not None:
                kontrola(False)

            if not skupina_vyhovuje(skupina, typ, konfigurace):
                continue

            rozpis.append(skupina)
            yield from dopln_sluzbu()
            rozpis.pop()

    yield from dopln_sluzbu()