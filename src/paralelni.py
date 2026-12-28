import os
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from multiprocessing import get_context

from hledani import najdi_rozpisy
from pravidla import muze_slouzit


class UkonceniHledani(Exception):
    pass


def priprav_ulohy(konfigurace):
    dostupni = []

    for lekar in konfigurace["lekari"]:
        if muze_slouzit(lekar, 0, [], konfigurace):
            dostupni.append(lekar)

    pocet = konfigurace["obsazeni"]["denni"]
    return list(combinations(dostupni, pocet))


def spocitej_vetev(konfigurace, skupina, cislo, beh, konec, stavy):
    pocet = 0
    uzly = 0
    priklad = None
    posledni_hlaseni = time.monotonic()
    pid = os.getpid()

    def hlas_stav(stav):
        stavy[cislo] = {
            "pid": pid,
            "stav": stav,
            "pocet": pocet,
            "uzly": uzly,
        }

    def kontrola():
        nonlocal uzly, posledni_hlaseni

        if konec.is_set():
            raise UkonceniHledani()

        if not beh.is_set():
            hlas_stav("pozastaveno")

            while not beh.wait(timeout=0.1):
                if konec.is_set():
                    raise UkonceniHledani()

            if konec.is_set():
                raise UkonceniHledani()

            hlas_stav("pracuje")

        uzly += 1
        ted = time.monotonic()

        if ted - posledni_hlaseni >= 0.5:
            hlas_stav("pracuje")
            posledni_hlaseni = ted

    hlas_stav("pracuje")

    try:
        for rozpis in najdi_rozpisy(
            konfigurace, (skupina,), kontrola
        ):
            pocet += 1

            if priklad is None:
                priklad = rozpis

    except UkonceniHledani:
        hlas_stav("ukonceno")
    except Exception:
        hlas_stav("chyba")
        raise
    else:
        hlas_stav("dokonceno")

    return {
        "pid": pid,
        "prvni_skupina": skupina,
        "pocet": pocet,
        "priklad": priklad,
    }


class RizeniVypoctu:
    def __init__(self, konfigurace):
        self.konfigurace = konfigurace
        self.kontext = get_context("spawn")
        self.spravce = self.kontext.Manager()
        self.beh = self.spravce.Event()
        self.konec = self.spravce.Event()
        self.stavy = self.spravce.dict()
        self.executor = None
        self.vysledky = []

    def spust(self):
        if self.executor is not None:
            raise ValueError("Vypocet uz byl spusten. Pouzij restart.")

        ulohy = priprav_ulohy(self.konfigurace)
        self.beh.set()
        self.konec.clear()
        self.stavy.clear()
        self.vysledky = []

        if not ulohy:
            print("Prvni sluzbu nelze obsadit. Pocet rozpisu: 0.")
            return

        pocet = min(self.konfigurace["pocet_procesu"], len(ulohy))

        self.executor = ProcessPoolExecutor(
            max_workers=pocet,
            mp_context=self.kontext,
        )

        for cislo, skupina in enumerate(ulohy):
            self.stavy[cislo] = {
                "pid": None,
                "stav": "ceka",
                "pocet": 0,
                "uzly": 0,
            }

            vysledek = self.executor.submit(
                spocitej_vetev,
                self.konfigurace,
                skupina,
                cislo,
                self.beh,
                self.konec,
                self.stavy,
            )
            self.vysledky.append(vysledek)

        print(f"Spusteno: {pocet} procesu, {len(ulohy)} uloh.")

    def pozastav(self):
        self.beh.clear()

    def pokracuj(self):
        self.beh.set()

    def vypis_stav(self):
        if not self.vysledky:
            print("Neni spusten zadny vypocet.")
            return

        celkem = 0

        for cislo, stav in sorted(dict(self.stavy).items()):
            celkem += stav["pocet"]

            print(
                f"Uloha {cislo + 1}, proces {stav['pid']}: "
                f"{stav['stav']}, "
                f"rozpisy {stav['pocet']}, "
                f"navstivene uzly {stav['uzly']}"
            )

        print(f"Dosud nahlaseno rozpisu: {celkem}")

        if all(vysledek.done() for vysledek in self.vysledky):
            try:
                vysledky = [
                    vysledek.result() for vysledek in self.vysledky
                ]
            except Exception as chyba:
                print(f"Vypocet selhal: {chyba}")
                return

            celkem = sum(vysledek["pocet"] for vysledek in vysledky)
            print(f"Vypocet dokoncen. Pocet rozpisu: {celkem}")

    def zastav(self):
        self.konec.set()
        self.beh.set()

        if self.executor is not None:
            self.executor.shutdown(wait=True, cancel_futures=True)
            self.executor = None

    def zavri(self):
        try:
            self.zastav()
        finally:
            self.spravce.shutdown()