import json
from pathlib import Path
from itertools import product

def najdi_rozpisy(lekari, dny):
    rozpisy = []

    for obsazeni in product(lekari, repeat=len(dny) * 2):
        platny = True

        for index in range(len(dny)):
            denni = obsazeni[index * 2]
            nocni = obsazeni[index * 2 + 1]

            if denni == nocni:
                platny = False
                break

        if platny:
            rozpisy.append(obsazeni)

    return rozpisy


def main():
    slozka_projektu = Path(__file__).resolve().parent.parent
    cesta = slozka_projektu / "config" / "nemocnice.json"

    with cesta.open(encoding="utf-8") as soubor:
        konfigurace = json.load(soubor)

    lekari = konfigurace["lekari"]
    dny = konfigurace["dny"]

    rozpisy = najdi_rozpisy(lekari, dny)

    print(f"Pocet nalezenych rozpisu: {len(rozpisy)}")

    for cislo, rozpis in enumerate(rozpisy, start=1):
        print(f"\nRozpis {cislo}:")

        for index, den in enumerate(dny):
            denni = rozpis[index * 2]
            nocni = rozpis[index * 2 + 1]
            print(f"{den}: denni {denni}, nocni {nocni}")


if __name__ == "__main__":
    main()