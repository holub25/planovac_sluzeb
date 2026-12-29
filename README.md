## Spusteni

Pozadavky: Python 3.12. Projekt zatim pouziva pouze standardni knihovnu.

Z hlavni slozky projektu:

    py src/planovac.py

Konfigurace se nacita ze souboru config/nemocnice.json.

Po uprave a ulozeni souboru zadej v aplikaci prikaz nacist.
Program nejdrive novou konfiguraci overi.

Pokud je chybna, dosavadni nastaveni a vypocet zustanou
zachovane. Pokud je platna, program ukonci stary vypocet
a pripravi nove nastaveni.

Nove hledani se spousti prikazem start.
Predchozi vystupni soubory zustavaji zachovane.

Prikaz restart opakuje hledani s aktualne nactenym
nastavenim. Soubor konfigurace znovu nenacita.

## Ovladani

- pomoc: zobrazi seznam dostupnych prikazu.
- start: zahaji hledani.
- stav: vypise stav uloh a pocty nalezenych rozpisu.
- vysledky: zobrazi jeden ukazkovy rozpis z kazde dokoncene
  vetve, ktera nasla reseni.
- pauza: pozada pracovniky o pozastaveni.
- nejlepsi: zobrazi ulozeny rozpis s nejvyssim skore preferenci.
- pokracuj: obnovi pozastavenou praci.
- nacist: overi a nacte zmenenou konfiguraci.
- restart: ukonci aktualni hledani a spusti nove od zacatku.
- konec: ukonci vypocet a aplikaci.

Po spusteni aplikace se hledani automaticky nezahajuje.

## Rezimy hledani

- vse: prohleda vsechny moznosti.
- limit: prijme nejvyse limit_reseni rozpisu celkem
  pres vsechny pracovni procesy.
- timeout: hleda po dobu timeout_s sekund.

Casovy limit zacina pri zahajeni prace prvniho pracovnika.
Zahrnuje pripadne pauzy. Priprava procesu se nezapocitava.
Ukonceni i pauza se provadeji v kontrolnich bodech hledani.

## Struktura programu

- src/planovac.py: prikazove ovladani a zobrazeni rozpisu.
- src/konfigurace.py: nacteni a kontrola konfigurace.
- src/pravidla.py: kontrola prirazeni lekare ke sluzbe.
- src/hledani.py: postupne sestavovani rozpisu backtrackingem.
- src/paralelni.py: rozdeleni uloh a rizeni pracovnich procesu.

Prace se deli podle prvniho clena skupiny na prvni denni
sluzbe, podle poradi lekaru v konfiguraci.

Skupiny se vytvareji postupne v pracovnich procesech.
Kazda skupina patri prave do jedne ulohy.

Kazdy rozpis patri prave do jedne takove vetve.
Skupiny lekaru se vytvareji bez rozlisovani poradi.

Sdileny zamek chrani prijeti vysledku a zvyseni globalniho
pocitadla, aby procesy neprekrocily spolecny limit.
Sdilene udalosti slouzi k pozastaveni a ukonceni prace.

Prikazy uzivatele se smeruji pomoci slovniku, ktery
propojuje nazvy prikazu s funkcemi nebo metodami.

Hlavni smycka nacte prikaz, vybere odpovidajici funkci
a zavola ji. Slozitejsi prikazy maji samostatne funkce.
Neznamy prikaz zobrazi napovedu, prazdny vstup se ignoruje.

## Dosavadni rucni overeni

Zakladni scenar: Adam, Barbora a Cyril, dva vsedni dny,
jeden lekar na kazde sluzbe. Cyril muze pouze na nocni,
po nocni je zakazana denni sluzba nasledujiciho dne.

| Kontrola | Ocekavany vysledek | Pozorovany vysledek |
|---|---|---|
| Jeden proces, uplne hledani | 12 rozpisu | 12 rozpisu |
| Dva procesy, uplne hledani | 12 rozpisu | 12 rozpisu |
| Limit 5 | Presne 5 rozpisu | 5 rozpisu |
| Limit 20 | Vycerpani moznosti, 12 rozpisu | 12 rozpisu |
| Restart | Nove pocitani od nuly | Overeno |
| Zobrazeni ukazek | Dve platne ukazky | Overeno |

Na delsim obdobi bylo overeno:
- Pozastaveni dvou pracovnich procesu: pocitadla zustala stejna.
- Pokracovani: pocitadla obou procesu znovu rostla.
- Timeout 15 sekund: zastavil rozbehnute hledani.
- Spolecny termin se pocita od zahajeni prace prvniho pracovnika.

### Kvalifikace a vztahy

Scenar: sest lekaru, jeden den, tri lekari na kazde sluzbe.
Adam a Barbora maji chirurgii, ktera je povinna na obou sluzbach.

| Nastaveni | Ocekavano | Pozorovano |
|---|---:|---:|
| Pouze kvalifikace | 12 | 12 |
| Navic Cyril vyzaduje Adama | 6 | 6 |
| Navic Cyril nesmi slouzit s Danou | 4 | 4 |

### Limity poctu sluzeb

Tri lekari, dva dny, jeden lekar na kazde sluzbe.
Odpocinek po nocni je pro tento test vypnuty.

| Pravidla | Ocekavano | Pozorovano |
|---|---:|---:|
| Bez limitu | 36 | 36 |
| Adam nejvyse jednou | 20 | 20 |
| Adam presne dvakrat | 16 | 16 |
| Adam i Barbora presne dvakrat | 4 | 4 |

### Promenlive obsazeni

Ctyri lekari, patek a sobota, odpocinek po nocni vypnuty.

| Nastaveni | Ocekavano | Pozorovano |
|---|---:|---:|
| Patek 1+1, sobota 2+2 | 72 | 72 |
| Vyjimka: sobota 3+1 | 48 | 48 |
| Vyjimka: sobota 3+2 | 0 | 0 |

Konkretni zmena obsazeni ma prednost pred vikendovym
i beznym nastavenim. Obdobi zmen se nesmeji prekryvat.

### Sluzby za sebou

Nastaveni max_dnu_po_sobe omezuje pocet pracovnich dnu
za sebou pro jednotlive lekare.

Nastaveni max_nocnich_po_sobe omezuje pocet nocnich sluzeb
v sousednich dnech.

Pravidla zohlednuji pouze planovane obdobi.
Sluzby pred jeho zacatkem aplikace nezna.

Test: tri lekari, tri dny, obsazeni 1+1,
odpocinek po nocni vypnuty.

| Pravidla pro Adama | Ocekavano | Pozorovano |
|---|---:|---:|
| Bez omezeni rad | 216 | 216 |
| Nejvyse dva pracovni dny za sebou | 152 | 152 |
| Nejvyse jedna nocni za sebou | 176 | 176 |
| Obe omezeni soucasne | 136 | 136 |

### Dostupnost podle obdobi

Povolene_sluzby_v_obdobi nastavuje lekare, datum od,
datum do a seznam povolenych sluzeb.

V danem obdobi nahrazuje bezne povolene_sluzby.
Prazdny seznam znamena zakaz vsech sluzeb.
Ostatni omezeni zustavaji platna.
Obdobi stejneho lekare se nesmeji prekryvat.

Test: tri lekari, dva dny, obsazeni 1+1,
odpocinek po nocni vypnuty.

| Cyrilova dostupnost | Ocekavano | Pozorovano |
|---|---:|---:|
| Oba dny pouze denni | 16 | 16 |
| Druhy den denni i nocni | 24 | 24 |
| Prvni den nedostupny, druhy den oba typy | 12 | 12 |

### Automaticky test reakce hledani

Spusteni z hlavni slozky projektu:

    py test/test_reakce.py

Test overuje, ze hledani vola kontrolni funkci i pri
prochazeni neplatnych skupin a predava pozadavek na zastaveni.
Vysledek: 1 test, OK.

Byla take rucne overena shoda cisla zobrazene ukazky
s cislem pouzitym pri exportu.

### Podminene vztahy lekaru

Omezeni_dvojic urcuje dvojici lekaru a povolene dny
jejich spolecne sluzby: pondeli 0 az nedele 6.

Volitelne od a do omezuji platnost pravidla na obdobi.
Bez nich pravidlo plati pro cele planovane obdobi.
Prazdne povolene_dny zakazuji spolecnou sluzbu v danem obdobi.

Pravidlo spolecnou sluzbu nevyzaduje.
Nerusi ostatni omezeni ani uplny zakaz v neslucitelni.

Test: ctyri lekari, patek a sobota, obsazeni 2+2.

| Omezeni Adama a Barbory | Ocekavano | Pozorovano |
|---|---:|---:|
| Bez omezeni | 36 | 36 |
| Spolecne pouze o vikendu | 24 | 24 |
| Spolecne ani jeden den | 16 | 16 |
| Zakaz pouze v sobotu | 24 | 24 |

### Nezavazne preference

Preference prirazuji lekarum uprednostnovany typ sluzby:
denni nebo nocni.

Kazde prirazeni odpovidajici preferenci prida rozpisu
jeden bod. Ostatni prirazeni maji nula bodu.
Preference nevyrazuji jinak platne rozpisy.

Prikaz nejlepsi po dokonceni vypoctu zobrazi rozpis
s nejvyssim skore mezi ulozenymi vysledky.
Pri shode vybere rozpis s nizsim cislem.

Pri limitu poctu vysledku nebo casovem limitu nemusi jit
o nejlepsi existujici rozpis, protoze hledani nebylo uplne.

Overeni: dva lekari, jeden den, dva platne rozpisy.
Pri preferenci Adam denni a Barbora nocni byl vybran
odpovidajici rozpis se skore 2. Po prohozeni preferenci
byl vybran opacny rozpis, opet se skore 2.

### Limity podle typu sluzby

Pravidlo v limity_sluzeb muze obsahovat typ:
vse, denni nebo nocni. Pokud typ chybi, pocitaji se vsechny sluzby.

Overeno pro dva lekare a dva dny:
- Adam alespon jednu denni, nejvyse dve: 3 rozpisy.
- Adam zadnou denni: 1 rozpis.
- Adam presne dve denni: 1 rozpis.

Pri prekroceni rozsahu kalendare se zobrazi chyba konfigurace
misto neosetreneho padu aplikace.

## Export rozpisu a prehled vytizeni

Po dokonceni hledani lze prikazem export vybrat cislo
ulozeneho rozpisu. Export je dostupny take po zastaveni
na limitu poctu vysledku nebo casovem limitu.

Vzniknou dva soubory v aktualni slozce behu:

- rozpis_XXXXXX.csv: datum, sluzba, lekar.
  Kazdy radek predstavuje jednoho lekare na jedne sluzbe.
- vytizeni_XXXXXX.csv: lekar, denni, nocni, celkem, hodiny.
  Obsahuje i lekare s nulovym poctem sluzeb.

CSV pouziva oddelovac strednik, zahlavi a kodovani UTF-8
s BOM pro snazsi otevreni v Excelu.

Hodiny se pocitaji jako pocet sluzeb krat 12.
Prehled vytizeni pouze vyhodnocuje vybrany rozpis;
sam o sobe nezajistuje rovnomerne rozdeleni sluzeb.

Opakovany export stejneho rozpisu prepise jeho CSV soubory.
Zdrojove vysledky JSONL zustavaji zachovane.
Neexistujici cislo rozpisu je oznameno chybovou zpravou.

## Aktualni omezeni a rozpracovane casti

- Uchovava se pouze jeden priklad z kazde vetve.
  Vsechny nalezene rozpisy se zatim neukladaji.
- Pocet lekaru na denni a nocni sluzbe je zatim stejny
  po cele planovane obdobi.
- Chybi kvalifikace, vztahy mezi lekari a limity poctu sluzeb.
- Chybi trvale logovani, export a dokonceni dokumentace.
- Pri testovani byla pozorovana dlouha priprava procesu.
  Pricina zatim nebyla zjistena.
- Funkcnost na skolnim PC zatim nebyla overena.