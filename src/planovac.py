import json
from pathlib import Path
from datetime import date, timedelta

def nacti_konfiguraci(cesta):
    with cesta.open(encoding="utf-8") as soubor:
        konfigurace = json.load(soubor)

    if not isinstance(konfigurace, dict):
        raise ValueError("Konfigurace musi byt JSON objekt.")

    datum_od = konfigurace.get("datum_od")

    if not isinstance(datum_od, str):
        raise ValueError("Datum od musi byt text ve formatu RRRR-MM-DD.")

    try:
        zacatek = date.fromisoformat(datum_od)
    except ValueError:
        raise ValueError("Neplatne datum od. Pouzij format RRRR-MM-DD.")

    if zacatek.isoformat() != datum_od:
        raise ValueError("Datum od musi mit format RRRR-MM-DD.")

    pocet_dnu = konfigurace.get("pocet_dnu")

    if type(pocet_dnu) is not int or pocet_dnu < 1:
        raise ValueError("Pocet dnu musi byt kladne cele cislo.")

    dny = []

    for posun in range(pocet_dnu):
        den = zacatek + timedelta(days=posun)
        dny.append(den.isoformat())

    konfigurace["dny"] = dny

    for polozka in ("lekari", "dny"):
        hodnoty = konfigurace.get(polozka)

        if not isinstance(hodnoty, list) or not hodnoty:
            raise ValueError(
                f"Polozka '{polozka}' musi byt neprazdny seznam."
            )

        for hodnota in hodnoty:
            if not isinstance(hodnota, str) or not hodnota.strip():
                raise ValueError(
                    f"Polozka '{polozka}' musi obsahovat neprazdne texty."
                )

        if len(hodnoty) != len(set(hodnoty)):
            raise ValueError(
                f"Polozka '{polozka}' obsahuje duplicitni hodnoty."
            )

    nedostupnost = konfigurace.get("nedostupnost", {})

    if not isinstance(nedostupnost, dict):
        raise ValueError("Nedostupnost musi byt JSON objekt.")

    for lekar, zakazane_dny in nedostupnost.items():
        if lekar not in konfigurace["lekari"]:
            raise ValueError(f"Neznamy lekar v nedostupnosti: {lekar}")

        if not isinstance(zakazane_dny, list):
            raise ValueError(
                f"Nedostupnost lekare {lekar} musi byt seznam."
            )

        for den in zakazane_dny:
            if den not in konfigurace["dny"]:
                raise ValueError(f"Neznamy den v nedostupnosti: {den}")

    konfigurace["nedostupnost"] = nedostupnost

    odpocinek = konfigurace.get("odpocinek_po_nocni", False)

    if not isinstance(odpocinek, bool):
        raise ValueError("Odpocinek po nocni musi byt true nebo false.")

    konfigurace["odpocinek_po_nocni"] = odpocinek

    return konfigurace

def najdi_rozpisy(lekari, dny, nedostupnost, odpocinek_po_nocni):
    rozpisy = []
    rozpracovany = []

    def dopln_sluzbu():
        if len(rozpracovany) == len(dny) * 2:
            rozpisy.append(tuple(rozpracovany))
            return

        index_dne = len(rozpracovany) // 2
        den = dny[index_dne]
        je_nocni = len(rozpracovany) % 2 == 1

        for lekar in lekari:
            if den in nedostupnost.get(lekar, []):
                continue

            if je_nocni and rozpracovany[-1] == lekar:
                continue

            if odpocinek_po_nocni and not je_nocni and index_dne > 0:
                if rozpracovany[-1] == lekar:
                    continue

            rozpracovany.append(lekar)
            dopln_sluzbu()
            rozpracovany.pop()

    dopln_sluzbu()
    return rozpisy


def main():
    slozka_projektu = Path(__file__).resolve().parent.parent
    cesta = slozka_projektu / "config" / "nemocnice.json"

    try:
        konfigurace = nacti_konfiguraci(cesta)
    except OSError as chyba:
        print(f"Soubor konfigurace nelze precist: {chyba}")
        return
    except UnicodeError:
        print("Konfigurace musi byt ulozena v kodovani UTF-8.")
        return
    except ValueError as chyba:
        print(f"Chyba konfigurace: {chyba}")
        return

    lekari = konfigurace["lekari"]
    dny = konfigurace["dny"]

    rozpisy = najdi_rozpisy(lekari, dny, konfigurace["nedostupnost"],konfigurace["odpocinek_po_nocni"])

    print(f"Pocet nalezenych rozpisu: {len(rozpisy)}")

    for cislo, rozpis in enumerate(rozpisy, start=1):
        print(f"\nRozpis {cislo}:")

        for index, den in enumerate(dny):
            denni = rozpis[index * 2]
            nocni = rozpis[index * 2 + 1]
            print(f"{den}: denni {denni}, nocni {nocni}")


if __name__ == "__main__":
    main()