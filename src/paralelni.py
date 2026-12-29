import os
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from hledani import najdi_rozpisy
from pravidla import pozadovany_pocet
from zaznamy import vytvor_logger, zavri_logger
from vystup import vytvor_export
from pravidla import ohodnot_rozpis, nedostatek_personalu

class UkonceniHledani(Exception):
    pass


def priprav_ulohy(konfigurace):
    if nedostatek_personalu(konfigurace) is not None:
        return []

    prvni_den = konfigurace["dny"][0]
    pocet = pozadovany_pocet(prvni_den, "denni", konfigurace)

    pocet_uloh = max(
        0, len(konfigurace["lekari"]) - pocet + 1
    )

    return list(range(pocet_uloh))


def spocitej_vetev(
    konfigurace, prvni_lekar, cislo, beh, konec,
    stavy, limity, zamek, slozka_vysledku
):
    pocet = 0
    uzly = 0
    priklad = None
    cislo_prikladu = None
    nejlepsi = None
    zaznam = None
    posledni_hlaseni = time.monotonic()
    pid = os.getpid()

    if konfigurace["rezim"] == "timeout":
        with zamek:
            if limity["termin"] is None:
                limity["termin"] = (
                    time.monotonic() + konfigurace["timeout_s"]
                )

    termin = limity["termin"]

    if termin is not None:
        print(
            f"Proces {pid} zahajen, "
            f"do limitu zbyva {termin - time.monotonic():.2f} s",
            flush=True,
        )

    def hlas_stav(stav):
        stavy[cislo] = {
            "pid": pid,
            "stav": stav,
            "pocet": pocet,
            "uzly": uzly,
        }
        if zaznam is not None:
            zaznam.info(
                "Stav=%s, rozpisy=%s, navstivene_uzly=%s",
                stav, pocet, uzly,
            )

    def over_ukonceni():
        if konec.is_set():
            raise UkonceniHledani()

        termin = limity["termin"]

        if termin is not None and time.monotonic() >= termin:
            with zamek:
                if not konec.is_set():
                    limity["duvod"] = "Vyprsel casovy limit."
                    konec.set()

            raise UkonceniHledani()

    def kontrola(novy_uzel=True):
        nonlocal uzly, posledni_hlaseni

        over_ukonceni()

        if not beh.is_set():
            hlas_stav("pozastaveno")

            while not beh.wait(timeout=0.1):
                over_ukonceni()

            over_ukonceni()
            hlas_stav("pracuje")

        if novy_uzel:
            uzly += 1
        ted = time.monotonic()

        if ted - posledni_hlaseni >= 0.5:
            hlas_stav("pracuje")
            posledni_hlaseni = ted

    hlas_stav("pracuje")
    cesta = Path(slozka_vysledku) / f"uloha_{cislo + 1:04d}.jsonl"
    soubor = None

    try:
        cesta_logu = (
                Path(slozka_vysledku) / f"uloha_{cislo + 1:04d}.log"
        )
        zaznam = vytvor_logger(cesta_logu)
        zaznam.info(
            "Zahajeni ulohy, prvni lekar skupiny=%s",
            konfigurace["lekari"][prvni_lekar],
        )
        hlas_stav("pracuje")

        soubor = cesta.open("x", encoding="utf-8")
        for rozpis in najdi_rozpisy(
                konfigurace,
                kontrola=kontrola,
                prvni_lekar=prvni_lekar,
        ):
            over_ukonceni()
            skore = ohodnot_rozpis(rozpis, konfigurace)

            with zamek:
                if konec.is_set():
                    raise UkonceniHledani()

                termin = limity["termin"]

                if termin is not None and time.monotonic() >= termin:
                    limity["duvod"] = "Vyprsel casovy limit."
                    konec.set()
                    raise UkonceniHledani()

                zaznam_rozpisu = {
                    "cislo": limity["nalezeno"] + 1,
                    "rozpis": rozpis,
                    "skore": skore,
                }

                soubor.write(
                    json.dumps(zaznam_rozpisu, ensure_ascii=False) + "\n"
                )
                soubor.flush()

                limity["nalezeno"] += 1
                pocet += 1

                if priklad is None:
                    priklad = rozpis
                    cislo_prikladu = zaznam_rozpisu["cislo"]

                if nejlepsi is None or skore > nejlepsi["skore"]:
                    nejlepsi = zaznam_rozpisu

                if konfigurace["rezim"] == "limit":
                    if limity["nalezeno"] >= konfigurace["limit_reseni"]:
                        limity["duvod"] = "Dosazen limit poctu reseni."
                        konec.set()

    except UkonceniHledani:
        hlas_stav("zastaveno")
        if zaznam is not None:
            zaznam.info(
                "Duvod zastaveni: %s",
                limity["duvod"] or "Pozadavek na ukonceni.",
            )
    except Exception:
        hlas_stav("chyba")
        if zaznam is not None:
            zaznam.exception("Chyba pri zpracovani ulohy.")

        with zamek:
            if not konec.is_set():
                limity["duvod"] = "Chyba vypocetniho pracovnika."
                konec.set()

        raise
    else:
        hlas_stav("dokonceno")
    finally:
        if soubor is not None:
            soubor.close()

        if zaznam is not None:
            zavri_logger(zaznam)

    return {
        "pid": pid,
        "prvni_lekar": konfigurace["lekari"][prvni_lekar],
        "pocet": pocet,
        "priklad": priklad,
        "cislo_prikladu": cislo_prikladu,
        "nejlepsi": nejlepsi,
    }


class RizeniVypoctu:

    def __init__(self, konfigurace, slozka_vystupu=None):
        self.konfigurace = konfigurace

        self.slozka_vystupu = (
            Path(slozka_vystupu)
            if slozka_vystupu is not None
            else Path(__file__).resolve().parent.parent / "vystupy"
        )

        self.kontext = get_context("spawn")
        self.spravce = self.kontext.Manager()

        try:
            self.beh = self.spravce.Event()
            self.konec = self.spravce.Event()
            self.stavy = self.spravce.dict()
            self.limity = self.spravce.dict()
            self.zamek = self.spravce.Lock()
        except Exception:
            self.spravce.shutdown()
            raise

        self.executor = None
        self.vysledky = []
        self.zaznam = None
        self.slozka_vysledku = None
        self.bez_uloh = False

    def spust(self):
        if self.executor is not None:
            raise ValueError("Vypocet uz byl spusten. Pouzij restart.")

        try:
            self._spust()
        except Exception:
            if self.zaznam is not None:
                self.zaznam.exception("Spusteni vypoctu selhalo.")

            self.zastav()
            self.vysledky = []
            self.stavy.clear()
            self.slozka_vysledku = None
            self.bez_uloh = False
            raise

    def _spust(self):

        if self.zaznam is not None:
            zavri_logger(self.zaznam)
            self.zaznam = None

        print(f"Rezim hledani: {self.konfigurace['rezim']}")

        ulohy = priprav_ulohy(self.konfigurace)
        self.beh.set()
        self.konec.clear()
        self.stavy.clear()
        self.vysledky = []
        self.slozka_vysledku = None
        self.bez_uloh = False
        self.limity.clear()
        self.limity.update({
            "nalezeno": 0,
            "termin": None,
            "duvod": "",
        })

        nazev_behu = (
            datetime.now().strftime("%Y%m%d_%H%M%S")
            + "_"
            + uuid4().hex[:8]
        )

        slozka = self.slozka_vystupu / nazev_behu
        slozka.mkdir(parents=True, exist_ok=False)
        self.slozka_vysledku = slozka

        self.zaznam = vytvor_logger(slozka / "aplikace.log")
        self.zaznam.info(
            "Priprava behu: rezim=%s, procesy=%s, ulohy=%s",
            self.konfigurace["rezim"],
            self.konfigurace["pocet_procesu"],
            len(ulohy),
        )

        with (slozka / "konfigurace.json").open(
            "w", encoding="utf-8"
        ) as soubor:
            json.dump(
                self.konfigurace,
                soubor,
                ensure_ascii=False,
                indent=2,
            )

        print(f"Vysledky tohoto behu: {slozka}")

        if not ulohy:
            self.bez_uloh = True

            duvod = (
                nedostatek_personalu(self.konfigurace)
                or "Prvni sluzbu nelze obsadit"
            )

            self.zaznam.info(
                "Bez reseni: %s. Pocet rozpisu: 0.", duvod
            )
            print(f"Bez reseni: {duvod}. Pocet rozpisu: 0.")
            return

        pocet = min(self.konfigurace["pocet_procesu"], len(ulohy))

        self.executor = ProcessPoolExecutor(
            max_workers=pocet,
            mp_context=self.kontext,
        )

        for cislo, prvni_lekar in enumerate(ulohy):
            self.stavy[cislo] = {
                "pid": None,
                "stav": "ceka",
                "pocet": 0,
                "uzly": 0,
            }

            vysledek = self.executor.submit(
                spocitej_vetev,
                self.konfigurace,
                prvni_lekar,
                cislo,
                self.beh,
                self.konec,
                self.stavy,
                self.limity,
                self.zamek,
                str(slozka),
            )
            self.vysledky.append(vysledek)

        print(f"Spusteno: {pocet} procesu, {len(ulohy)} uloh.")
        self.zaznam.info("Vsechny ulohy predany pracovnim procesum.")

    def pozastav(self):
        self.beh.clear()

        if self.zaznam is not None:
            self.zaznam.info("Uzivatel pozadal o pozastaveni.")

    def pokracuj(self):
        self.beh.set()

        if self.zaznam is not None:
            self.zaznam.info("Uzivatel povolil pokracovani.")

    def vypis_stav(self):
        if not self.vysledky:
            if self.bez_uloh:
                print("Prohledany vsechny moznosti. Pocet rozpisu: 0")
            else:
                print("Neni spusten zadny vypocet.")

            return

        for cislo, stav in sorted(dict(self.stavy).items()):
            print(
                f"Uloha {cislo + 1}, proces {stav['pid']}: "
                f"{stav['stav']}, "
                f"rozpisy {stav['pocet']}, "
                f"navstivene uzly {stav['uzly']}"
            )

        print(f"Celkem prijato rozpisu: {self.limity['nalezeno']}")

        duvod = self.limity["duvod"]

        if duvod:
            print(f"Duvod zastaveni: {duvod}")

        if all(vysledek.done() for vysledek in self.vysledky):
            try:
                vysledky = [
                    vysledek.result() for vysledek in self.vysledky
                ]
            except Exception as chyba:
                print(f"Vypocet selhal: {chyba}")
                return

            celkem = sum(vysledek["pocet"] for vysledek in vysledky)

            if self.limity["duvod"]:
                print(f"Hledani zastaveno. Pocet rozpisu: {celkem}")
            else:
                print(
                    f"Prohledany vsechny moznosti. Pocet rozpisu: {celkem}"
                )

    def vrat_priklady(self):
        priklady = []

        for vysledek in self.vysledky:
            if not vysledek.done() or vysledek.cancelled():
                continue

            data = vysledek.result()

            if data["priklad"] is not None:
                priklady.append({
                    "cislo": data["cislo_prikladu"],
                    "rozpis": data["priklad"],
                })

        return priklady

    def nastav_konfiguraci(self, nova_konfigurace):
        if self.zaznam is not None:
            self.zaznam.info("Prechod na nove overene nastaveni.")

        self.zastav()

        self.konfigurace = nova_konfigurace
        self.vysledky = []
        self.stavy.clear()
        self.slozka_vysledku = None
        self.bez_uloh = False
        self.limity.clear()
        self.limity.update({
            "nalezeno": 0,
            "termin": None,
            "duvod": "",
        })

        self.konec.clear()
        self.beh.set()

    def vrat_nejlepsi(self):
        if self.bez_uloh:
            return None

        if not self.vysledky:
            raise ValueError("Nejdrive spust vypocet.")

        if not all(vysledek.done() for vysledek in self.vysledky):
            raise ValueError("Nejlepsi rozpis zobraz po dokonceni vypoctu.")

        nejlepsi = None

        for vysledek in self.vysledky:
            kandidat = vysledek.result()["nejlepsi"]

            if kandidat is None:
                continue

            if nejlepsi is None:
                nejlepsi = kandidat
            elif (kandidat["skore"], -kandidat["cislo"]) > (
                nejlepsi["skore"], -nejlepsi["cislo"]
            ):
                nejlepsi = kandidat

        return nejlepsi

    def exportuj(self, cislo):
        if type(cislo) is not int or cislo < 1:
            raise ValueError("Cislo rozpisu musi byt kladne cele cislo.")

        if self.bez_uloh:
            raise ValueError("Nebyl nalezen zadny rozpis k exportu.")

        if self.slozka_vysledku is None or not self.vysledky:
            raise ValueError("Nejdrive spust vypocet.")

        if not all(vysledek.done() for vysledek in self.vysledky):
            raise ValueError("Export je dostupny po dokonceni vypoctu.")

        for vysledek in self.vysledky:
            vysledek.result()

        cesty = vytvor_export(self.slozka_vysledku, cislo)

        if self.zaznam is not None:
            self.zaznam.info("Exportovan rozpis cislo %s.", cislo)

        return cesty

    def zastav(self):
        if self.zaznam is not None:
            self.zaznam.info("Pozadavek na ukonceni a uklid vypoctu.")

        self.konec.set()
        self.beh.set()

        try:
            if self.executor is not None:
                self.executor.shutdown(wait=True, cancel_futures=True)
                self.executor = None
        finally:
            if self.zaznam is not None:
                self.zaznam.info(
                    "Uklid dokoncen, prijato rozpisu: %s",
                    self.limity.get("nalezeno", 0),
                )
                zavri_logger(self.zaznam)
                self.zaznam = None

    def zavri(self):
        try:
            self.zastav()
        finally:
            self.spravce.shutdown()