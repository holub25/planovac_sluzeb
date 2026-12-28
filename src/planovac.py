from pathlib import Path

from konfigurace import nacti_konfiguraci
from paralelni import RizeniVypoctu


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

    rizeni = RizeniVypoctu(konfigurace)

    print("Prikazy: start, stav, pauza, pokracuj, restart, konec")

    try:
        while True:
            prikaz = input("\nPrikaz: ").strip().lower()

            if prikaz == "start":
                if rizeni.executor is not None:
                    print("Vypocet uz byl spusten. Pouzij restart.")
                else:
                    rizeni.spust()

            elif prikaz == "stav":
                rizeni.vypis_stav()

            elif prikaz == "pauza":
                rizeni.pozastav()
                print("Pozadavek na pozastaveni odeslan.")

            elif prikaz == "pokracuj":
                rizeni.pokracuj()
                print("Pokracovani povoleno.")

            elif prikaz == "restart":
                rizeni.zastav()
                rizeni.spust()

            elif prikaz == "konec":
                break

            else:
                print("Neznamy prikaz.")
                print("Pouzij: start, stav, pauza, pokracuj, restart, konec")

    except (KeyboardInterrupt, EOFError):
        print("\nUkoncuji aplikaci.")

    finally:
        rizeni.zavri()


if __name__ == "__main__":
    main()