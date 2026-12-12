# Uitslag arm K: kennisgraafbewijs in de top 25 (12-12-2026, 15:44Z)

**Oordeel: afgewezen.** De poort op set U is niet gehaald. R3DEV is voor deze arm niet gelezen. Er komt geen `casmi26-mol-relations-v1` en geen `jev/rules_graph.py`.

| Vergelijking op 1.162 moleculen | Verschil in MRR@25 | 95%-interval | Nodig |
|---|---|---|---|
| KB tegen B0 (primair) | +0,0004 | −0,0034 tot +0,0043 | +0,003, ondergrens boven 0 |
| Controle (buren van een ander molecuul) tegen B0 | +0,0004 | −0,0026 tot +0,0039 | onder de drempel |
| L1 tegen L0 (tweede), bevroren code | −0,2595 | −0,2823 tot −0,2366 | ongeldig, zie hieronder |
| L1 tegen L0, gerepareerde oplosser | +0,0018 | −0,0031 tot +0,0066 | +0,003, ondergrens boven 0 |

B0 gaf exact arm B van proef 10 terug (0,7049), dus de meting sluit aan op het register.

## Fout in de bevroren code

De oplosser van het lijstmodel (Newton zonder stapbeperking) liep bij L1 weg: doelwaarde −292.235 in plaats van −367. Ik zag dat pas na de uitslag, omdat de controle met dezelfde opzet niets verloor. `diagnose.py` lost hetzelfde doel op met stapbeperking. Dat gerepareerde getal is niet vooraf vastgelegd. Het past bij het oordeel, maar draagt het niet: de afwijzing rust op de primaire vergelijking.

## Waarom het niets toevoegt

- Los van de rest onderscheidt `nb_max` het juiste antwoord wel van isomeren: in 76,7% van de vergelijkingen (toeval is 50%).
- E5 bevat al `analog`, dat hetzelfde meet en 80,0% haalt. E5 als geheel haalt 93,2%.
- De eerdere winst van +0,070 was gemeten tegen de kale vingerafdrukscore.

## Bereikbaar uit natuurstoffen: op U niet te toetsen

Van de 1.162 juiste antwoorden staat er geen een in L350F. Bij 20.000 andere timsTOF-moleculen zijn het er 30 (0,15%), dus nul is hier normaal. Het zegt niets over natuurstoffen. Een toets vraagt een paneel met natuurstoffen dat nog niet voor keuzes is gebruikt.

## Tellingen

| Vraag | Uitkomst | Grens | Besluit |
|---|---|---|---|
| T2_x: ontbrekende antwoorden met een verwante buur en een bekend formuleverschil | 3 van 30 | 5 | stop |
| Rhea-kanten die de eerste plaats verbeteren | 0 van 467 | 5% | stop; maar 75 van 115.010 kandidaten staan in Rhea |

## Bijvangst, niet vooraf als arm bedoeld

L0, een lijstmodel over de top 25 met de 21 bestaande kenmerken (ook CAS9), haalt 0,7285. Dat is +0,0236 [0,0152; 0,0321] boven arm B; arm F haalt 0,7257. Het is gekozen na het zien van de uitslag, alleen op U gemeten, en heeft dus geen bewijskracht voor R3DEV of het leaderboard.

Besluit van sessie 1907 (bus #2694): niet opgenomen. Amendement 4 sluit nieuwe armen op R3DEV uit, en het verschil van +0,0028 met arm F is klein naast de onzekerheid.
