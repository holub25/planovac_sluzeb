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

    print("Prikazy: start, stav, vysledky, nejlepsi, export, pauza, pokracuj, nacist, restart, konec")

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

            elif prikaz == "vysledky":
                try:
                    priklady = rizeni.vrat_priklady()
                except Exception as chyba:
                    print(f"Vysledky nelze nacist: {chyba}")
                    continue

                if not priklady:
                    print("Z dokoncenych uloh zatim nejsou dostupne ukazky.")
                else:
                    print(
                        "Ukazky: jeden rozpis z kazde "
                        "dokoncene vetve, ktera nasla reseni."
                    )

                    for ukazka in priklady:
                        vypis_rozpis(
                            ukazka["cislo"],
                            ukazka["rozpis"],
                            konfigurace["dny"],
                        )

            elif prikaz == "pauza":
                rizeni.pozastav()
                print("Pozadavek na pozastaveni odeslan.")

            elif prikaz == "pokracuj":
                rizeni.pokracuj()
                print("Pokracovani povoleno.")

            elif prikaz == "restart":
                rizeni.zastav()
                rizeni.spust()

            elif prikaz == "nacist":
                try:
                    nova_konfigurace = nacti_konfiguraci(cesta)
                except (OSError, UnicodeError, ValueError) as chyba:
                    print(f"Konfigurace nebyla nactena: {chyba}")
                    print("Dosavadni nastaveni a vypocet zustavaji zachovane.")
                    continue

                rizeni.nastav_konfiguraci(nova_konfigurace)
                konfigurace = nova_konfigurace

                print("Nova konfigurace byla nactena.")
                print("Pro zahajeni noveho vypoctu zadej start.")

            elif prikaz == "nejlepsi":
                try:
                    nejlepsi = rizeni.vrat_nejlepsi()
                except Exception as chyba:
                    print(f"Nejlepsi rozpis nelze zobrazit: {chyba}")
                    continue

                if nejlepsi is None:
                    print("Nebyl nalezen zadny platny rozpis.")
                else:
                    print(
                        "Nejvyssi skore mezi ulozenymi rozpisy: "
                        f"{nejlepsi['skore']}"
                    )
                    vypis_rozpis(
                        nejlepsi["cislo"],
                        nejlepsi["rozpis"],
                        konfigurace["dny"],
                    )

            elif prikaz == "export":
                try:
                    cislo = int(input("Cislo rozpisu: "))
                    cesty = rizeni.exportuj(cislo)

                    for cesta in cesty:
                        print(f"Vytvoreno: {cesta}")

                except (ValueError, OSError, RuntimeError) as chyba:
                    print(f"Export se nezdaril: {chyba}")

            elif prikaz == "konec":
                break

            else:
                print("Neznamy prikaz.")
                print("Pouzij: start, stav, vysledky, nejlepsi, export, pauza, pokracuj, nacist, restart, konec")

    except (KeyboardInterrupt, EOFError):
        print("\nUkoncuji aplikaci.")

    finally:
        rizeni.zavri()


if __name__ == "__main__":
    main()