import csv
import json
from pathlib import Path


def nacti_rozpis(slozka, cislo):
    for cesta in sorted(slozka.glob("uloha_*.jsonl")):
        with cesta.open(encoding="utf-8") as soubor:
            for radek in soubor:
                if not radek.strip():
                    continue

                zaznam = json.loads(radek)

                if zaznam["cislo"] == cislo:
                    return zaznam["rozpis"]

    raise ValueError(f"Rozpis cislo {cislo} nebyl nalezen.")


def vytvor_export(slozka, cislo):
    slozka = Path(slozka)
    rozpis = nacti_rozpis(slozka, cislo)

    with (slozka / "konfigurace.json").open(
        encoding="utf-8"
    ) as soubor:
        konfigurace = json.load(soubor)

    cesta_rozpisu = slozka / f"rozpis_{cislo:06d}.csv"
    cesta_vytizeni = slozka / f"vytizeni_{cislo:06d}.csv"

    vytizeni = {
        lekar: {"denni": 0, "nocni": 0}
        for lekar in konfigurace["lekari"]
    }

    with cesta_rozpisu.open(
        "w", encoding="utf-8-sig", newline=""
    ) as soubor:
        zapisovac = csv.writer(soubor, delimiter=";")
        zapisovac.writerow(["datum", "sluzba", "lekar"])

        for index, skupina in enumerate(rozpis):
            den = konfigurace["dny"][index // 2]
            typ = "nocni" if index % 2 == 1 else "denni"

            for lekar in skupina:
                zapisovac.writerow([den, typ, lekar])
                vytizeni[lekar][typ] += 1

    with cesta_vytizeni.open(
        "w", encoding="utf-8-sig", newline=""
    ) as soubor:
        zapisovac = csv.writer(soubor, delimiter=";")
        zapisovac.writerow([
            "lekar", "denni", "nocni", "celkem", "hodiny"
        ])

        for lekar, pocty in vytizeni.items():
            celkem = pocty["denni"] + pocty["nocni"]

            zapisovac.writerow([
                lekar,
                pocty["denni"],
                pocty["nocni"],
                celkem,
                celkem * 12,
            ])

    return cesta_rozpisu, cesta_vytizeni