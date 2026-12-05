# Isomeerdiagnose en onderzoeksbesluit


## Onderzoeksvervolg 2 december: structuurrangschikking binnen een formule

De geauthenticeerde Kaggle-uitlezing van 2 december geeft als beste afgeronde
inzending V33a, ref 59219019: **0,385**. V28b met CAS9 eindigt op **0,378**,
V35a op **0,381**, V36e op **0,384**, V39a op **0,380** en V39b op **0,377**.
V39c, ref 59269170, staat bij deze uitlezing nog op PENDING. Dit zijn verschillen
tussen volledige inzendingen; zij isoleren geen afzonderlijke modulebijdrage.
Het afzonderlijke dagelijkse doel van relatief twee procent is nu **0,3927**;
voor 0,400 ontbreekt **0,015**. Hoofdversies volgen de scoregrenzen uit het
besluit van 2 december; deze diagnose krijgt geen nieuw modelhoofdnummer.

De bevroren V26e-uitvoeringscontrole C1-G0 slaagt op twaalf vaste voorbeeldqueries:
alle gerangschikte identiteiten en SMILES zijn gelijk, nul degradatie, 731,7 seconden.
Deze proef berekent geen kwaliteitsscore. De aparte exacte-ep8 CAS9-pariteitsproef
op 39 informatieve queries heeft mediaan Spearman 0,999968709 en maximum absolute
afwijking 0,001763821. Dit bewijst de geregistreerde numerieke pariteitsgate,
geen winst. De historische afwijkende R3-kenmerkcontrole wordt daardoor niet
achteraf exact verklaard. De lange CAS9-job is niet meer actief: de log eindigt
bij epoch60; de beste opgeslagen selectie is epoch57 met 0,7236195516. Er is
hier geen bewijs dat alle 80 epochs zijn voltooid.

Een nieuwe Kaggle-CPU-diagnose, `casmi26-isomer-loss-audit-20261202/1`, verdeelt
het MRR-verlies van de bestaande V26e-top60-cache. Alle 600 groepen en 300
identiteiten blijven behouden. De diagnose gebruikt geen voorbeeldtest, traint
geen model en opent geen nieuw bevestigingscohort. De referentie is deze cache,
niet de volledige V33a-productie of de verborgen competitiepopulatie.

| Stratum | n | MRR@25 | Winst van oracle binnen formuleposities | Resterend rangverlies | Waarheid afwezig |
|---|---:|---:|---:|---:|---:|
| class2/all | 300 | 0.615038 | 0.264129 | 0.010833 | 0.110000 |
| class3/all | 300 | 0.368197 | 0.387012 | 0.008125 | 0.236667 |
| class2/non_msg | 108 | 0.503516 | 0.320558 | 0.009259 | 0.166667 |
| class3/non_msg | 108 | 0.231510 | 0.412008 | 0.004630 | 0.351852 |

De rij telt op tot één. Eerst mag een oracle de juiste structuur naar de eerste
bestaande positie van haar formule verplaatsen, met behoud van alle formuleposities.
Daarna mag een tweede oracle vrij herordenen; tenslotte wordt ontbrekende waarheid
als verlies geteld. Dit is een geordende counterfactual, geen unieke causale
attributie. De eerste verplaatsing kan ook kandidaten met een andere formule
passeren. Bij ontbrekende waarheid is een formulefout niet afzonderlijk herkenbaar.

In klasse3/non-MSG zijn 38 waarheden afwezig, 14 correct op rang1 en 56 aanwezig
maar niet op rang1. Bij **55 van die 56** heeft de bovenste verkeerde structuur
dezelfde formule als de waarheid. De eerste oracle brengt MRR van **0,231510**
naar **0,643519**. Deze ruimte is geen haalbare modelscore. Non-MSG betekent
bovendien niet bewezen cataloguszwart. De descriptieve 90%-intervallen gebruiken
10.000 identiteitsbootstrapdraws; dezelfde identiteit en beide klassen blijven
samen. Alle zes strata reproduceren de eerdere F0-puntwaarden binnen 1e-12.

De concrete vervolghypothese is daarom een spectrale correctie die isomeren
onderscheidt. Vergelijk op één nieuwe productiegetrouwe, identiteitsgescheiden
referentie: basis, alleen binnenformule-correctie, alleen extra kandidaten en
beide. Gebruik eerst één bestaande forwardscore met vooraf bevroren gewicht;
leer daarna een residuele paarsgewijze rangschikker uitsluitend op trainings-OOF.
Geen ware formule, doelidentiteit of nieuwheidsklasse als input. Meet ook verlies
op eerder correcte queries, kandidaatrecall en runtime. Nieuwe bevestigings-
identiteiten blijven nodig; het hergebruikte DEV-resultaat rechtvaardigt geen
release of extra competitie-inzending.

Bronnen: `reports/isomer_loss_audit_20261202/{official_snapshot.json,validation.json}`,
`result/isomer_loss_audit.json`, het bevroren script en `PROTOCOL.md` in
`experiments/isomer_loss_audit_20261202`. Dit is een aanvulling op de paperbron;
de reeds uitgegeven PDF v72 is hiermee niet opnieuw gerenderd.
