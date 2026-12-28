from pathlib import Path

from konfigurace import nacti_konfiguraci
from paralelni import hledej_paralelne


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

    celkem = 0
    cislo_prikladu = 0

    print("Zahajuji paralelni hledani.")

    for vysledek in hledej_paralelne(konfigurace):
        celkem += vysledek["pocet"]
        skupina = ", ".join(vysledek["prvni_skupina"])

        print(
            f"Proces {vysledek['pid']}: "
            f"prvni denni [{skupina}], "
            f"nalezeno {vysledek['pocet']} rozpisu."
        )

        if vysledek["priklad"] is not None:
            cislo_prikladu += 1
            vypis_rozpis(
                cislo_prikladu,
                vysledek["priklad"],
                konfigurace["dny"],
            )

    print(f"\nCelkovy pocet rozpisu: {celkem}")
    print("Zobrazen je jeden priklad z kazde neprazdne vetve.")


if __name__ == "__main__":
    main()