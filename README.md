# Plánovač služeb lékařů

Školní projekt pro plánování denních a nočních služeb v malé nemocnici. Jedna služba trvá 12 hodin. Pravidla jsou modelová podle zadání, nikoliv podle skutečných pracovněprávních předpisů.

| Údaj | Hodnota |
|---|---|
| Autor | Jiří Holub |
| Škola | SPŠE Ječná |
| Kontaktní e-mail | holub4@spsejecna.cz |
| Datum dokumentace | 29. 12. 2026 |
| Verze | 1.0 |
| Repozitář | https://github.com/holub25/planovac_sluzeb |

## Spuštění

Požadavky: Python 3.12 a oprávnění zapisovat do složky projektu. Používaná verze při vývoji je Python 3.12.3. Projekt používá pouze standardní knihovnu; není potřeba instalovat balíčky, databázi ani externí služby.

Z hlavní složky projektu spusťte v PowerShellu:

```powershell
py src/planovac.py
```

Aplikace funguje bez otevřeného IDE. Po spuštění načte konfiguraci, ale hledání zahájí až na příkaz uživatele.

## Požadavky a funkce

Aplikace umožňuje nastavit lékaře, plánované období, obsazení služeb, dostupnost, kvalifikace a vztahy mezi lékaři. Podporuje limity počtu služeb, odpočinek po noční a omezení služeb za sebou.

Hledání probíhá ve více samostatných procesech. Uživatel může sledovat stav, výpočet pozastavit, obnovit, restartovat nebo načíst nové zadání.

Všechny přijaté rozpisy se ukládají do souborů. Výsledky lze zobrazovat a exportovat do CSV. Funkcí navíc je přehled vytížení lékařů a hodnocení nezávazných preferencí.

## Ovládání

| Příkaz | Význam |
|---|---|
| `start` | Zahájí hledání podle načteného nastavení. |
| `stav` | Zobrazí stav úloh, PID pracovníků a počty výsledků a uzlů. |
| `vysledky` | Zobrazí jednu ukázku z každé dokončené úlohy, která našla řešení. |
| `nejlepsi` | Po dokončení úloh zobrazí rozpis s nejvyšším skóre preferencí. |
| `export` | Zeptá se na číslo rozpisu a vytvoří rozpis a vytížení v CSV. |
| `pauza` | Požádá pracovníky o pozastavení. |
| `pokracuj` | Obnoví pozastavené hledání. |
| `restart` | Ukončí současný běh a začne znovu se stejným nastavením. |
| `nacist` | Ověří upravený JSON a při úspěchu připraví nové nastavení. |
| `pomoc` | Vypíše příkazy. |
| `konec` | Ukončí pracovníky, zavře soubory a ukončí aplikaci. |

Po změně souboru konfigurace ho uložte a zadejte `nacist`, potom `start`. Chybná nová konfigurace zachová dosavadní nastavení a výpočet. `restart` soubor znovu nenačítá.

Po změně Python kódu je nutné aplikaci znovu spustit. Prázdný vstup se ignoruje, neznámý příkaz zobrazí nápovědu. Ctrl+C a konec vstupu rovněž vyvolají úklid.

## Konfigurace

Vstupem je `config/nemocnice.json` v UTF-8. Používejte platný JSON s dvojitými uvozovkami, bez komentářů a přebytečných čárek.

Povinné jsou pouze `lekari`, `datum_od` a `pocet_dnu`. Minimální příklad:

```json
{
  "lekari": ["Adam", "Barbora"],
  "datum_od": "2027-01-04",
  "pocet_dnu": 2
}
```

| Položka | Význam a povolené hodnoty | Výchozí hodnota |
|---|---|---|
| `lekari` | Neprázdný seznam jedinečných neprázdných jmen. | Povinné |
| `datum_od` | První datum ve formátu RRRR-MM-DD. | Povinné |
| `pocet_dnu` | Celé číslo 1–366. | Povinné |
| `obsazeni` | Objekt s kladnými celými počty `denni` a `nocni`. | Obě 1 |
| `obsazeni_vikend` | Stejné nastavení pro sobotu a neděli. | Jako `obsazeni` |
| `zmeny_obsazeni` | Seznam výjimek s `od`, `do`, `denni`, `nocni`. | `[]` |
| `nedostupnost` | Objekt jméno → seznam zakázaných dat. | `{}` |
| `povolene_sluzby` | Objekt jméno → neprázdný seznam `denni`/`nocni`. | Neuvedení smějí oba typy |
| `povolene_sluzby_v_obdobi` | Seznam pravidel s `lekar`, `od`, `do`, `sluzby`. | `[]` |
| `jen_pracovni_dny` | Seznam lékařů, kteří nesmějí o víkendu. | `[]` |
| `odpocinek_po_nocni` | `true` zakazuje denní následující den po noční. | `false` |
| `kvalifikace` | Objekt jméno → seznam názvů kvalifikací. | `{}` |
| `pozadovane_kvalifikace` | Objekt `denni`/`nocni` → seznam požadovaných kvalifikací. | Prázdné seznamy |
| `doprovod` | Objekt jméno → neprázdný seznam možných kolegů. | `{}` |
| `neslucitelni` | Seznam zakázaných dvojic lékařů. | `[]` |
| `omezeni_dvojic` | Seznam pravidel s `lekari`, `povolene_dny` a volitelně `od`, `do`. | `[]` |
| `limity_sluzeb` | Seznam pravidel s `lekar`, `od`, `do`, `min`, `max` a volitelně `typ`. | `[]` |
| `max_dnu_po_sobe` | Objekt jméno → kladné maximum pracovních dnů za sebou. | `{}` |
| `max_nocnich_po_sobe` | Objekt jméno → kladné maximum nočních v sousedních dnech. | `{}` |
| `preference` | Objekt jméno → upřednostněná `denni` nebo `nocni`. | `{}` |
| `pocet_procesu` | Celé číslo 1–61. Skutečný počet nepřekročí počet úloh. | 2 |
| `rezim` | `vse`, `limit` nebo `timeout`. | `vse` |
| `limit_reseni` | Kladný celý počet výsledků pro režim `limit`. | 1 |
| `timeout_s` | Kladný celý počet sekund pro režim `timeout`. | 10 |

Program seznam `dny` odvozuje ze začátku a délky období. Neznámé hlavní položky odmítá, aby překlep nezpůsobil ignorování pravidla. Jména a názvy kvalifikací se porovnávají přesně.

### Význam pravidel

- Každý lékař smí mít maximálně jednu službu denně.
- Intervaly zahrnují obě krajní data a musí ležet v plánovaném období.
- Výjimka obsazení má přednost před víkendovým i základním nastavením. Výjimky se nesmějí překrývat.
- Dostupnost v období nahrazuje základní povolené typy daného lékaře. Prázdné `sluzby` znamenají dovolenou. Ostatní omezení zůstávají platná. Intervaly stejného lékaře se nesmějí překrývat.
- Každou požadovanou kvalifikaci musí mít alespoň jeden člen skupiny. Jeden lékař může splnit více kvalifikací.
- `doprovod` vyžaduje alespoň jednoho uvedeného kolegu na stejné službě.
- U podmíněných dvojic je pondělí 0 a neděle 6. Prázdné `povolene_dny` společnou službu zakazují. Bez `od` a `do` platí pravidlo pro celé období. Neruší úplný zákaz v `neslucitelni`.
- Typ limitu je `vse`, `denni` nebo `nocni`; při neuvedení se použije `vse`. Minimum může být 0, maximum musí být alespoň minimum. Více limitů platí současně.

Příklad alespoň jedné denní služby Hany v konkrétním týdnu:

```json
{
  "lekar": "Hana",
  "od": "2027-01-04",
  "do": "2027-01-10",
  "typ": "denni",
  "min": 1,
  "max": 7
}
```

Toto pravidlo patří do seznamu `limity_sluzeb`. Pro další týdny se přidají další intervaly.

Preference přidává jeden bod za každou službu odpovídající přání lékaře. Jiný typ přidává nula bodů, ale rozpis nevyřazuje. Při shodě skóre se vybere nižší číslo výsledku.

## Režimy hledání

- `vse`: prohledání všech možností.
- `limit`: nejvýše N různých rozpisů celkem přes všechny pracovníky. Pokud existuje méně řešení, hledání skončí jejich vyčerpáním.
- `timeout`: zastavení po zadaném čase.

Čas se měří od zahájení práce prvního pracovníka, včetně pauz. Příprava procesů se nezapočítává. Pauza a ukončení nastávají v kontrolních bodech.

Při limitu nebo timeoutu znamená „nejlepší“ pouze nejlepší uložený rozpis, nikoliv prokázané optimum neprohledané části.

## Architektura a průběh

| Soubor | Odpovědnost |
|---|---|
| `src/planovac.py` | Konzole, slovník příkazů a zobrazení. |
| `src/konfigurace.py` | Načtení, kontrola a výchozí hodnoty konfigurace. |
| `src/pravidla.py` | Omezení jednotlivců a skupin, počítání a hodnocení. |
| `src/hledani.py` | Sestavování rozpisů backtrackingem. |
| `src/paralelni.py` | Řízení procesů, sdílený stav a přijetí výsledků. |
| `src/vystup.py` | Čtení výsledků a export CSV. |
| `src/zaznamy.py` | Souborové logování. |

```mermaid
flowchart TD
    O["planovac.py"] --> K["konfigurace.py"]
    O --> R["paralelni.py"]
    R --> P["Pracovní procesy"]
    P --> H["hledani.py"]
    H --> A["pravidla.py"]
    P --> D["JSONL výsledky"]
    R --> V["vystup.py"]
    D --> V
    R --> L["zaznamy.py"]
    P --> L
```

Příkazy se směrují pomocí slovníku funkcí a metod. Jde o jednoduché směrování příkazů, nikoliv plnou objektovou implementaci vzoru Command.

Backtracking přidá skupinu, ověří omezení, prozkoumá pokračování a skupinu odebere. `combinations` nerozlišuje pořadí lékařů uvnitř skupiny. `yield` předává výsledky postupně bez seznamu všech řešení v paměti.

Úlohy se dělí podle prvního člena první skupiny v pořadí konfigurace. Další členové se vybírají jen z pozdějších jmen, takže každý rozpis patří právě do jedné úlohy. Skupiny vznikají až v pracovních procesech.

Používáme `ProcessPoolExecutor` se způsobem spuštění `spawn`. Manager poskytuje sdílené události, zámek a slovníky. Události řídí pauzu a konec. Zámek chrání číslo výsledku, zápis, čítač a dosažení společného limitu.

Před hledáním se kontroluje zjevný nedostatek dostupných lékařů. Během hledání se odmítají i větve, ve kterých už nezbývá dost dnů pro splnění minim.

```mermaid
stateDiagram-v2
    [*] --> Pripraveno: platná konfigurace
    Pripraveno --> Hleda: start
    Pripraveno --> Hotovo: předkontrola zjistí nulu řešení
    Hleda --> Pauza: pauza
    Pauza --> Hleda: pokracuj
    Hleda --> Hotovo: dokončení, limit nebo chyba
    Pauza --> Hotovo: timeout
    Hotovo --> Hleda: restart
    Hleda --> Hleda: restart s úklidem
    Pauza --> Hleda: restart s úklidem
    Hleda --> Pripraveno: nacist platné nastavení
    Pauza --> Pripraveno: nacist platné nastavení
    Hotovo --> Pripraveno: nacist platné nastavení
    Pripraveno --> [*]: konec
    Hleda --> [*]: konec s úklidem
    Pauza --> [*]: konec s úklidem
    Hotovo --> [*]: konec s úklidem
```

## Výstupy a logování

Každý běh vytvoří vlastní složku `vystupy/čas_náhodnáčást/`. Obsahuje kopii konfigurace, hlavní log a soubory jednotlivých úloh. Složky běhů se nepřepisují ani neodesílají do Gitu.

| Soubor | Obsah |
|---|---|
| `konfigurace.json` | Načtené nastavení včetně doplněných hodnot a dnů. |
| `aplikace.log` | Příprava, ovládání, chyby a úklid hlavního procesu. |
| `uloha_XXXX.log` | Čas, PID, vlákno, stav, čítače a výjimky úlohy. |
| `uloha_XXXX.jsonl` | Všechny přijaté rozpisy úlohy, jeden JSON na řádek. |
| `rozpis_XXXXXX.csv` | `datum;sluzba;lekar` |
| `vytizeni_XXXXXX.csv` | `lekar;denni;nocni;celkem;hodiny` |

Příklad JSONL:

```json
{"cislo":1,"rozpis":[["Adam"],["Barbora"]],"skore":2}
```

Skupiny jsou v pořadí denní, noční pro každý den. Čísla jsou jedinečná v rámci běhu a mohou být mezi soubory promíchaná. Ukázky zobrazují skutečná čísla pro export. Prázdný soubor úlohy je přípustný.

JSON a JSONL používají UTF-8. CSV má záhlaví, středník a UTF-8 s BOM pro Excel. Každé přiřazení lékaře ke službě má vlastní řádek. Vytížení zahrnuje i lékaře bez služby a hodiny počítá jako počet služeb × 12. Opakovaný export stejného čísla přepíše jeho CSV, nikoliv JSONL.

Výsledky se průběžně zapisují a flushují. To nezaručuje zachování posledního zápisu při výpadku napájení. Po pádu lze analyzovat logy a úplné JSONL řádky, ale hledání se automaticky neobnoví.

## Chyby a omezení

| Situace | Reakce |
|---|---|
| Neplatný JSON, datum, typ nebo neznámý lékař | Chyba konfigurace. |
| Chybné nové nastavení při `nacist` | Původní běh zůstane zachovaný. |
| Nedostatek personálu nebo neslučitelná pravidla | Nula řešení. |
| Neexistující export nebo export před dokončením | Chybová zpráva, konzole pokračuje. |
| Chyba zápisu nebo pracovníka | Zpráva, dostupný log chyby a požadavek na zastavení pracovníků. |
| Selhání přípravy procesů | Chybová zpráva a úklid vytvořených prostředků. |

Historie služeb před začátkem období není známá. Svátky ani skutečné zákonné přestávky se automaticky nezohledňují.

Hledání může mít exponenciální rozsah. Zápis pod společným zámkem a komunikace procesů omezují zrychlení. U malých vstupů může jeden proces stihnout více úloh; více procesů nemusí znamenat rychlejší běh.

Stav úloh se hlásí přibližně po půl sekundě, proto se může lišit od okamžitého čítače. Kooperativní ukončení není pevnou časovou zárukou při zablokovaném systémovém I/O. Velké výstupy mohou zaplnit disk, proto jsou dostupné limity. Export prochází uložené soubory postupně.

Dvě instance mají oddělené výstupní složky. Sdílenou konfiguraci je vhodné upravovat jen jedním editorem. Aplikace nepoužívá databázi, síťové API ani externí služby; procesy komunikují místním IPC standardní knihovny.

## Ověření a testování

Testování probíhalo postupně v konzoli a kontrolou uložených souborů.

| Scénář | Očekáváno | Pozorováno |
|---|---:|---:|
| Cyril pouze noční, dva dny, odpočinek po noční; 1 i 2 procesy | 12 | 12 |
| Stejný scénář s limitem 5 / 20 | 5 / 12 | 5 / 12 |
| Tři lékaři, dva dny bez omezení | 36 | 36 |
| Adam nejvýše jednou / přesně dvakrát; oba s Barborou přesně dvakrát | 20 / 16 / 4 | 20 / 16 / 4 |
| Kvalifikace, přidaný doprovod a zákaz dvojice | 12 / 6 / 4 | 12 / 6 / 4 |
| Proměnlivé obsazení v pátek a sobotu | 72 / 48 / 0 | 72 / 48 / 0 |
| Omezení pracovních dnů a nočních za sebou | 216 / 152 / 176 / 136 | Shodné |
| Změny dostupnosti Cyrila v období | 16 / 24 / 12 | Shodné |
| Podmíněné dvojice podle dne a období | 36 / 24 / 16 / 24 | Shodné |
| Dva lékaři, limit denních služeb Adama | 3 / 1 / 1 | Shodné |
| Čtyři lékaři, jeden den, obsazení 2+2; dva nedostupní / všichni dostupní | 0 / 6 | 0 / 6 |

Dále bylo ověřeno:

- Dva různé pracovní procesy se pozastavily; čítače stály a po pokračování rostly.
- Timeout zastavil rozběhnuté hledání.
- Restart začal znovu bez přičítání starých výsledků.
- Ukládání bez limitu zachovalo 36 výsledků; s limitem přesně 5.
- Číslo zobrazené ukázky odpovídalo stejnému exportovanému rozpisu.
- Prohození preferencí změnilo nejlepší rozpis, nikoliv počet řešení.
- Chybná nová konfigurace zachovala předchozí stav.
- Překročení kalendáře, nepovolený rozsah a neznámý hlavní klíč vyvolaly chybu.
- Program byl spuštěn v samostatném PowerShellu bez IDE.

Krátký automatický test kontrolních bodů se spouští:

```powershell
py test/test_reakce.py
```

Ověřuje reakci na zastavení i během zamítání neplatných skupin. Výsledek při provedené kontrole: 1 test, OK. Výše uvedené ruční kontroly nejsou vydávány za výsledky další automatické sady.

Automaticke testy zakladnich pravidel:

    py test/test_pravidla.py

Kontroluji uplnost maleho prikladu, odpocinek po nocni,
nedostatek lekaru, limit dennich sluzeb a duplicitni jmena.
Vysledek provedene kontroly: 5 testu, OK.

## Autorství, závislosti a historie

Kód a dokumentace vznikaly postupně s pomocí asistenta ChatGPT. Za převzatou podobu, ověření a schopnost vysvětlit kód odpovídá autor.

Projekt používá standardní knihovnu Pythonu 3.12.3, zejména `json`, `pathlib`, `datetime`, `itertools`, `multiprocessing`, `concurrent.futures`, `logging`, `csv`, `uuid` a `unittest`. Moduly nemají samostatné verze; podmínky Pythonu a standardní knihovny jsou součástí jeho instalace. Nejsou přibalené externí knihovny ani kód stažený z cizích repozitářů. Samostatnou licenci vlastního projektu zatím autor neurčil.

| Etapa | Obsah |
|---|---|
| Základ | Konfigurace, validace a backtracking. |
| Rozšíření | Paralelní procesy, ovládání, limity, pravidla a výstupy. |
| Verze 1.0 | Preference, změny nastavení za běhu, předkontroly a dokončovací opravy. |

Podrobná historie změn je v Git repozitáři. Známými omezeními zůstávají neznámá historie před obdobím, neobnovování výpočtu po pádu a nároky velkých výpočtů na čas a disk.