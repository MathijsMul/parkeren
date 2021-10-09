# Parkeerapp

Registreer automatisch een parkeeractie via Parkmobile en ververs minstens één keer in de drie uur. 

## Vereisten

* Parkmobile account met geregistreerd kenteken;
* Python 3.7 of hoger;
* Virtual environment met alle dependencies in requirements.txt geïnstalleerd;
* .env file met accountgegevens.

## Gebruik

```bash
python park.py [-h] [-always-on] [-no-random-sleep]
```

Optionele argumenten:

  * `-h, --help` Toon uitleg.
  * `-always-on` Laat app altijd draaien. Standaardwaarde False, in welk geval de app alleen parkeeracties start tijdens betaald parkeren (i.e. doordeweeks).
  * `-no-random-sleep` Laat app niet een willekeurige tijdsduur wachten na elke iteratie. Standaardwaarde False om een natuurlijk effect te bereiken.