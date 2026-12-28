import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from itertools import combinations
from multiprocessing import get_context

from hledani import najdi_rozpisy
from pravidla import muze_slouzit


def priprav_ulohy(konfigurace):
    dostupni = []

    for lekar in konfigurace["lekari"]:
        if muze_slouzit(lekar, 0, [], konfigurace):
            dostupni.append(lekar)

    pocet = konfigurace["obsazeni"]["denni"]
    return list(combinations(dostupni, pocet))


def spocitej_vetev(konfigurace, prvni_skupina):
    pocet = 0
    priklad = None

    for rozpis in najdi_rozpisy(konfigurace, (prvni_skupina,)):
        pocet += 1

        if priklad is None:
            priklad = rozpis

    return {
        "pid": os.getpid(),
        "prvni_skupina": prvni_skupina,
        "pocet": pocet,
        "priklad": priklad,
    }


def hledej_paralelne(konfigurace):
    ulohy = priprav_ulohy(konfigurace)

    if not ulohy:
        return

    pocet_procesu = min(konfigurace["pocet_procesu"], len(ulohy))

    with ProcessPoolExecutor(
        max_workers=pocet_procesu,
        mp_context=get_context("spawn"),
    ) as executor:
        budouci_vysledky = []

        for skupina in ulohy:
            vysledek = executor.submit(
                spocitej_vetev, konfigurace, skupina
            )
            budouci_vysledky.append(vysledek)

        for vysledek in as_completed(budouci_vysledky):
            yield vysledek.result()