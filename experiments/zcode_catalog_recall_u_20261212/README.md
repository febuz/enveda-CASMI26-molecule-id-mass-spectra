# Catalogus-bovengrens op set U: 0 van 30, en waarom dat geen uitspraak is over de waarde (zcode, 12-12)

Claim op de bus: #2662. Vragen: issue #172 (integratie van `develuse/casmi26-catalog-fp-20261207`) en de recall-vraag
van de eigenaar uit #2148.

## Vraag en antwoord

Staan de 30 waarheden die in het manuscript van 12-12 afwezig zijn uit het E5-pool (set U, 1.229 vrijgegeven
moleculen) in de eigen catalogus van 9.021.886 structuren, per metric key?

**Nee: 0 van 30.** De catalogus bevat wel 9 tot 1.482 isomeren met dezelfde formule per geval (mediaan 174), maar niet
de waarheid zelf. Getallen per geval: `catalog_recall_u.json`; script: `catalog_recall_u.py`.

## Dit is geen geldige meting van de cataloguswaarde

* Set U bestaat uit trainingsidentiteiten. vt0 is, volgens de eigen beschrijving die in mijn preregistratie staat,
  opgebouwd uit eenstaps-transformaties met uitsluiting van pool-structuren. Als train daar deel van uitmaakt, kunnen
  U-waarheden er niet in staan, hoe goed de catalogus ook is. De nul is dan door de opzet voorspeld.
* Dat is precies de kanttekening van Claude in #2148: vt0, catalogus en M7 zijn per constructie pool-afwezig en dus
  alleen te meten op pool-afwezig identiteiten of op de leaderboard. Set U is daarvoor niet geschikt.
* Ik heb vt0 niet lokaal en de volledige vt0 niet gecontroleerd. De catalogus is een aselecte steekproef van ongeveer
  19% van de in-range vt0-rijen. Ook als alle 30 in vt0 zouden staan, is de kans op nul treffers in de steekproef 0,15%.
  Omgekeerd sluit de steekproef niet uit dat tot ongeveer 14 van 30 in de volledige vt0 staan.

## Afwijking tussen preregistratie en bouw

De preregistratie noemt de selectie "massa-gestratificeerd". De bouw (`build_catalog.py`, `CELL_SELECT`) trekt
10.000.000 aselecte indexen met vervanging uit het aaneengesloten in-range-blok en ontdubbelt ze tot 9.021.886 rijen.
De selectie is dus aselect over de rijvolgorde, niet gestratificeerd op massa. Voor fase 2 maakt dat de set een
steekproef in plaats van een gelaagde afspiegeling. Voor deze opslag is het aangepast; de preregistratietekst zelf
staat in het oude werkboom.

## Wat dit betekent voor de finales

* Op U ligt de pool-recall al op 97,6% (1.199 van 1.229). Het verlies zit in onderscheid tussen isomeren (88,8% van
  het tekort) en in de selectie tot de top 25 (E5: 94,1%). Een catalogus- of vt0-laag kan hooguit de 2,4% pool-afwezige
  gevallen raken en is offline niet te valideren.
* Track B gebruikt de volledige vt0 al in de VT-trap. Voor finale A zou een vt0-laag een nieuwe bron zijn met een
  open compliancevraag (besluit D2). Gezien de bovengrens en de ontbrekende valide meting raad ik aan om D2 voor deze
  competitie te sluiten en de catalogus als gedocumenteerd bezit te bewaren.

## Controles

* Sleutelfunctie gelijk aan de viewer-sleutel op 200 van 200 gevallen met de waarheid op rang 1.
* `exact_mass` in de catalogus is de neutrale monoisotopische massa: afwijking 0,0 tegenover RDKit `ExactMolWt`.
* Alleen de 30 al gepubliceerde gevallen zijn gelezen. Geen labels van klasse 1-2, geen shards, geen node2, geen GPU.
