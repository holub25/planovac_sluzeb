import json
import sys
import tempfile
import unittest
from pathlib import Path

slozka_projektu = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(slozka_projektu / "src"))

from konfigurace import nacti_konfiguraci
from hledani import najdi_rozpisy


def priprav_konfiguraci(zmeny=None):
    vstup = {
        "lekari": ["Adam", "Barbora"],
        "datum_od": "2027-01-04",
        "pocet_dnu": 2,
    }

    if zmeny is not None:
        vstup.update(zmeny)

    with tempfile.TemporaryDirectory() as slozka:
        cesta = Path(slozka) / "konfigurace.json"

        cesta.write_text(
            json.dumps(vstup),
            encoding="utf-8",
        )

        return nacti_konfiguraci(cesta)


class TestPravidel(unittest.TestCase):
    def test_vsechny_ctyri_rozpisy(self):
        konfigurace = priprav_konfiguraci()
        rozpisy = list(najdi_rozpisy(konfigurace))

        ocekavane = {
            (
                ("Adam",), ("Barbora",),
                ("Adam",), ("Barbora",),
            ),
            (
                ("Adam",), ("Barbora",),
                ("Barbora",), ("Adam",),
            ),
            (
                ("Barbora",), ("Adam",),
                ("Adam",), ("Barbora",),
            ),
            (
                ("Barbora",), ("Adam",),
                ("Barbora",), ("Adam",),
            ),
        }

        self.assertEqual(len(rozpisy), 4)
        self.assertEqual(set(rozpisy), ocekavane)

    def test_odpocinek_po_nocni(self):
        konfigurace = priprav_konfiguraci({
            "odpocinek_po_nocni": True,
        })

        rozpisy = list(najdi_rozpisy(konfigurace))

        ocekavane = {
            (
                ("Adam",), ("Barbora",),
                ("Adam",), ("Barbora",),
            ),
            (
                ("Barbora",), ("Adam",),
                ("Barbora",), ("Adam",),
            ),
        }

        self.assertEqual(len(rozpisy), 2)
        self.assertEqual(set(rozpisy), ocekavane)

    def test_nedostatek_lekaru(self):
        konfigurace = priprav_konfiguraci({
            "nedostupnost": {
                "Adam": ["2027-01-04"],
            },
        })

        rozpisy = list(najdi_rozpisy(konfigurace))

        self.assertEqual(rozpisy, [])

    def test_zakaz_dennich_sluzeb_adama(self):
        konfigurace = priprav_konfiguraci({
            "limity_sluzeb": [{
                "lekar": "Adam",
                "od": "2027-01-04",
                "do": "2027-01-05",
                "typ": "denni",
                "min": 0,
                "max": 0,
            }],
        })

        rozpisy = list(najdi_rozpisy(konfigurace))

        ocekavany = (
            ("Barbora",), ("Adam",),
            ("Barbora",), ("Adam",),
        )

        self.assertEqual(rozpisy, [ocekavany])

    def test_duplicitni_jmena_jsou_chyba(self):
        with self.assertRaises(ValueError):
            priprav_konfiguraci({
                "lekari": ["Adam", "Adam"],
            })


if __name__ == "__main__":
    unittest.main()