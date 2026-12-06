# Doel 0,485 binnen 48 uur — issue 78

Opdracht eigenaar 06-12: dagelijkse inzending eerst; officiële MRR@25 van 0,385 naar 0,485 binnen twee dagen. Richtpunt 08-12 00:01 UTC. Dit is een doel en geen bewezen of gegarandeerde uitkomst. Basisscore via Kaggle opnieuw gecontroleerd. V39t receipt59412908 is van05-12 UTC en nog PENDING; V39y wordt door zcode gebouwd/ingediend na onafhankelijke exacte review. Geen identieke V39v opnieuw indienen.

## Volgorde

1. V39y bron/uitvoerreview en bestaand buildertraject faciliteren; claim, exacte versie, uitgevoerde bron, bronpolicy, 400x25, geen degradatie, canonical guard, onafhankelijke GO en actuele quota. Geen submit of guard-overname.
2. Foutenbudget nu meten, zonder nieuwe gewichten te kiezen: kandidaatdekking, rangverlies, valse sterke bibliotheekwinnaars en de theoretische grens bij behoud van die winnaar.
3. Bestaande nieuwe CAS9100M DDP draait op beide node2-GPUs; eerste trainingsrun geen duplicaat. FraGNNet blijft CPU-prep conform dagplan. #56 FPNet single/merged op Kaggle is een ander model; best steps en train/dev-gap eerst meten.
4. Op productiegetrouwe querypools leren en controleren; geen onvoorwaardelijke RRF of herhaling van popw0. Behoud querycontext, vaste identity/aliasfolds en aparte bevestiging. Doelwinst moet worden gemeten, niet samengesteld uit losse proxywinsten.

## Vooraf vastgelegde foutenbudgetdiagnose

Bron: bestaande C1 gereconstrueerde E5-panelen, uitsluitend R3DEV, vaste kandidaatpool. R3TRAIN wordt niet gebruikt voor deze analyse en R3HOLD blijft gesloten. Dit is reused DEV en niet productie-V39s-pariteit. Geen fitting/tuning en geen selectie van hyperparameters. Oude panel/upstream exposurebeperkingen blijven zichtbaar.

Bereken per query: eerste waarheidrank, MRR@25, geselecteerde-poolrecall, top60/top25, juiste top1, dmax van de werkelijke baselinewinnaar, aantal en score van sterkste decoy. Directe lockdrempel is vooraf0,70. Bij volledig behoud van de top1 is de oracle RR:1 voor een al correcte winnaar,0,5 voor een aanwezige waarheid daaronder,0 bij ontbrekende waarheid. Bij uitsluitend behoud van sterke librarywinnaars geldt0,5 alleen wanneer de onjuiste winnaar locked is; anders maximaal1. Deze oraclewaarden gebruiken labels uitsluitend om de theoretische foutgrens te meten, nooit als modelinvoer of beleid.

Rapporteer klassen1/2/3 apart en de totale noemer, inclusief oorspronkelijke lege/missende groepen via de universebestanden. Missing-label queries blijven0. Raw generator-union recall is niet gemeten en blijft null. Scheid retrieval-loss(1-recall) en ranking-loss(recall-MRR); dat is beschrijvend, niet causaal. Geen extrapolatie van deze panelwaarden naar de officiële0,385 of0,485.

Uitvoering: begrensde remote CPU-analyse op node2, maximaal4Polars-threads; geen GPU of kopie van ruwe data naar de laptop. Alleen kleine aggregaten en bronhashes worden gepubliceerd. Analyse verandert geen kandidaten, modellen of officiële inzendingsnotebooks.
