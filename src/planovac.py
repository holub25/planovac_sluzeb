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
    except (OSError, UnicodeError, ValueError) as chyba:
        print(f"Konfiguraci nelze nacist: {chyba}")
        return

    try:
        rizeni = RizeniVypoctu(konfigurace)
    except (OSError, RuntimeError) as chyba:
        print(f"Nelze pripravit vypocetni procesy: {chyba}")
        return
    bezi = True

    def zobraz_vysledky():
        priklady = rizeni.vrat_priklady()

        if not priklady:
            print("Z dokoncenych uloh zatim nejsou dostupne ukazky.")
            return

        print("Ukazky: jeden rozpis z kazde neprazdne dokoncene vetve.")

        for ukazka in priklady:
            vypis_rozpis(
                ukazka["cislo"],
                ukazka["rozpis"],
                konfigurace["dny"],
            )

    def zobraz_nejlepsi():
        nejlepsi = rizeni.vrat_nejlepsi()

        if nejlepsi is None:
            print("Nebyl nalezen zadny platny rozpis.")
            return

        print(
            "Nejvyssi skore mezi ulozenymi rozpisy: "
            f"{nejlepsi['skore']}"
        )
        vypis_rozpis(
            nejlepsi["cislo"],
            nejlepsi["rozpis"],
            konfigurace["dny"],
        )

    def exportuj():
        cislo = int(input("Cislo rozpisu: "))

        for cesta_exportu in rizeni.exportuj(cislo):
            print(f"Vytvoreno: {cesta_exportu}")

    def pozastav():
        rizeni.pozastav()
        print("Pozadavek na pozastaveni odeslan.")

    def pokracuj():
        rizeni.pokracuj()
        print("Pokracovani povoleno.")

    def restartuj():
        rizeni.zastav()
        rizeni.spust()

    def nacti_nastaveni():
        nonlocal konfigurace

        nova_konfigurace = nacti_konfiguraci(cesta)
        rizeni.nastav_konfiguraci(nova_konfigurace)
        konfigurace = nova_konfigurace

        print("Nova konfigurace byla nactena.")
        print("Pro zahajeni noveho vypoctu zadej start.")

    def ukonci():
        nonlocal bezi
        bezi = False

    def napoveda():
        print("Prikazy: " + ", ".join(prikazy))

    def neznamy_prikaz():
        print("Neznamy prikaz.")
        napoveda()

    prikazy = {
        "start": rizeni.spust,
        "stav": rizeni.vypis_stav,
        "vysledky": zobraz_vysledky,
        "nejlepsi": zobraz_nejlepsi,
        "export": exportuj,
        "pauza": pozastav,
        "pokracuj": pokracuj,
        "restart": restartuj,
        "nacist": nacti_nastaveni,
        "pomoc": napoveda,
        "konec": ukonci,
    }

    try:
        napoveda()

        while bezi:
            prikaz = input("\nPrikaz: ").strip().lower()

            if not prikaz:
                continue

            akce = prikazy.get(prikaz, neznamy_prikaz)

            try:
                akce()
            except Exception as chyba:
                print(f"Prikaz se nezdaril: {chyba}")

                if rizeni.zaznam is not None:
                    rizeni.zaznam.exception(
                        "Chyba prikazu %s.", prikaz
                    )

    except (KeyboardInterrupt, EOFError):
        print("\nUkoncuji aplikaci.")
    finally:
        rizeni.zavri()


if __name__ == "__main__":
    main()