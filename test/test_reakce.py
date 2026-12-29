import json
import sys
import tempfile
import unittest
from pathlib import Path

slozka_projektu = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(slozka_projektu / "src"))

from konfigurace import nacti_konfiguraci
from hledani import najdi_rozpisy


class TestovaciZastaveni(Exception):
    pass


class TestReakceHledani(unittest.TestCase):
    def test_zastaveni_pri_zamitani_skupin(self):
        vstup = {
            "lekari": ["Chirurg"] + [
                f"Lekar_{cislo}" for cislo in range(14)
            ],
            "datum_od": "2027-01-04",
            "pocet_dnu": 1,
            "obsazeni": {
                "denni": 1,
                "nocni": 7,
            },
            "kvalifikace": {
                "Chirurg": ["chirurgie"],
            },
            "pozadovane_kvalifikace": {
                "denni": ["chirurgie"],
                "nocni": ["chirurgie"],
            },
        }

        with tempfile.TemporaryDirectory() as slozka:
            cesta = Path(slozka) / "konfigurace.json"
            cesta.write_text(json.dumps(vstup), encoding="utf-8")
            konfigurace = nacti_konfiguraci(cesta)

        pocet_kontrol = 0

        def kontrola(novy_uzel=True):
            nonlocal pocet_kontrol
            pocet_kontrol += 1

            if pocet_kontrol >= 50:
                raise TestovaciZastaveni()

        with self.assertRaises(TestovaciZastaveni):
            list(najdi_rozpisy(
                konfigurace,
                zacatek=(("Chirurg",),),
                kontrola=kontrola,
            ))


if __name__ == "__main__":
    unittest.main()