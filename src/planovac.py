from pathlib import Path

from konfigurace import nacti_konfiguraci
from hledani import najdi_rozpisy


def vypis_rozpis(cislo, rozpis, dny):
    print(f"\nRozpis {cislo}:")

    for index, den in enumerate(dny):
        denni = ", ".join(rozpis[index * 2])
        nocni = ", ".join(rozpis[index * 2 + 1])
        print(f"{den}: denni {denni}, nocni {nocni}")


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

    pocet = 0

    for rozpis in najdi_rozpisy(konfigurace):
        pocet += 1
        vypis_rozpis(pocet, rozpis, konfigurace["dny"])

    print(f"\nPocet nalezenych rozpisu: {pocet}")


if __name__ == "__main__":
    main()