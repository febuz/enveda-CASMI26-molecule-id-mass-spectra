# Stereo-invariantie van de metrieksleutel op de 15k cases

**Vraag.** Verandert de MRR@25 als we stereo-varianten van kandidaten toelaten, zolang de metrieksleutel (InChIKey14) gelijk blijft?

**Methode** (`inv15k.py`, sha256 `0f74e1ec8cde06e401d6dced6aabbba11a93cd0003f3d78658e36cad37663128`).
- Cases: 14.164 spectra van 4.852 moleculen (`uit/r4/cases.parquet`). Kandidaten: de top-25 uit `dom3/top.parquet`, 121.030 rijen, 111.283 unieke SMILES.
- Voor elke unieke SMILES: alle stereo-isomeren enumereren (max. 32, alleen ongespecificeerde centra). Dat gaf 210.716 varianten.
- Per variant de InChIKey14 berekenen en vergelijken met de sleutel van de legacy-SMILES.
- MRR@25 berekend met (a) de legacy-sleutel, (b) een kandidaat telt als match als één van zijn varianten de waarheid-sleutel heeft.
- Negatieve controle: MRR@25 met de volledige InChIKey (incl. stereo).

**Resultaat** (`invariantie15k_20261213.json`).

| Meting | Waarde |
|---|---|
| SMILES waarvan alle varianten dezelfde InChIKey14 hebben | 111.283 van 111.283 |
| SMILES met een variant met andere sleutel | 0 |
| MRR@25, legacy-sleutel | 0,37742 |
| MRR@25, alle varianten | 0,37742 |
| Verschil | 0,0 |

**Wat dit aantoont.** Onder de InChIKey14-metriek heeft stereo geen invloed op de MRR@25 van deze lijsten. Stereo-restauratie uit #139 kan daarom de score niet veranderen. Dat verklaart de uitkomst, het is geen bijvangst van een afstemming.

**Wat dit niet aantoont.** De negatieve controle is niet bruikbaar. Met de volledige InChIKey krijgen we dezelfde 0,37742. De waarheden in deze data zijn stereo-vrij, dus de volledige sleutel onderscheidt niets. Die controle zegt daardoor niets over de gevoeligheid van de test. Een echte controle vereist waarheden met gespecificeerde stereo, bijvoorbeeld uit de productie-CID-records.

**Beperkingen.**
- De metriek is hier de InChIKey14. De officiële metrieksleutel kan daarnaast tautomeren normaliseren. Dat is hier niet getest.
- Enumeratie is gelimiteerd op 32 isomeren per SMILES.
- De kandidatenlijsten zijn van de dom3-run en niet van een notebook-inzending.

**Uitlegbaarheid.** Het script is deterministisch en leest alleen lokale tabellen. Een herhaling op dezelfde invoer moet exact dezelfde getallen geven.
