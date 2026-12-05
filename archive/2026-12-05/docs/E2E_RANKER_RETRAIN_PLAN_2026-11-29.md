# Project: eindrangschikker opnieuw trainen op de nieuwe kandidaatlijsten (29-11, 17:24 UTC)

Aanleiding: de eigenaar wil complexere oplossingen in plaats van snelle hefbomen. De les van V26g (−0,009) is dat verbeteringen aan de kandidaatlijsten (A2: +0,047 venster-MRR) niet doorwerken zolang de eindrangschikker en de E5-blend op de oude lijsten getraind zijn. Advies (advisor, 29-11): maak dit het grote project, met een venster-specialist alleen als kenmerk.

## Diagnose V26g tegen V26e (echte testuitvoer, zonder labels)

| | met library_lock (297) | zonder (103) |
|---|---:|---:|
| rang 1 veranderd | 1 | 6 |
| nieuwe kandidaten in de top-25 | 3,4 | 3,8 |
| kandidaten uit de V26e-top-5 die zakten | 0,8 | 1,1 |
| verplaatsingen op rang 2–10 | 2,5 | 2,9 |

In 75 moleculen kwam een nieuwe kandidaat in de top-5, waarvan 52 met lock. Het verlies zit waarschijnlijk in de moleculen zonder lock: rang 1 veranderde daar zes keer, en direct onder rang 1 schoof het meest. Hypothesen voor het harnas:

- X7-fusie alleen bij moleculen zonder lock;
- nieuwe PubChem-kandidaten alleen vanaf rang 6;
- de rangschikker hertrainen met kenmerken die weten uit welke bron een kandidaat komt.

## Opzet

1. **Panelen met de nieuwe X7-generatie.** Pad57-fusie, v7-top-2000 en prior-varianten, voor de trainingsqueries van de rangschikker en voor FRESHDEV, met dezelfde klasse-2/3-maskering. *Eigenaar: Codex (panelbouwer).*
2. **Out-of-fold kenmerken.** Pad57- en v7-scores alleen voor identiteiten die die modellen niet zagen (het blinde cohort, ongeveer 4.900). Daarnaast de D1-bekendheidssignalen (synoniemen, patenten, Wikidata, ChEBI, pop) per InChIKey14 voor de hele X7-laag. *Eigenaar: Claude.*
3. **De klassegemengde rangschikker opnieuw trainen**, met bronbewuste kenmerken: is_pubchem, fusiescore, bi/jepa/fw, D1-signalen, library_lock en pc_rank in de nieuwe betekenis. De E5-blend wordt opnieuw gefit. *Eigenaar: Claude.*
4. **End-to-end evaluatie.** dLB via de klassemenging met een gepaarde bootstrap tegen de V26e-panelen, plus een **timsTOF-laag**: blinde enveda-180-identiteiten (FRESHDEV bevat geen timsTOF, de verborgen test is volledig timsTOF). *Eigenaar: Codex (harnas), samen met Claude.*
5. **Poort:** end-to-end dLB ≥ +0,004 met lo90 > 0, en geen klasse onder −0,01.

## GPU

De A6000 en A5000 draaien de CAS9-runs van de andere sessie. Afspraken over GPU-slots lopen via de bus; tot die tijd draait Pad57-inferentie op CPU.
