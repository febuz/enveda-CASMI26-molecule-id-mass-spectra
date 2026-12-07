Echte UltraMS/ICEBERG/GLACIER-paarproef, 6 december 2026
======================================================

Besluit: NO_PROMOTION voor deze vooraf vastgelegde configuratie. Het
UltraMS-kanaal als onderzoekslijn blijft open. Geen post-hoc gewichtsgrid
of stratumselectie op deze zestien identiteiten.

De audit vond twintig raw-MSG-uitgesloten FRESHDEV-identiteiten met beide
voorspellingsbronnen. Vier hadden verschillende meetrijen/adduct/instrument
in de twee caches en werden expliciet uitgesloten vóór enige score. De
resterende zestien vormen het gehele kwaliteitspanel. Eén heeft geen
bruikbaar spectrum: die blijft in de noemer en behoudt de basisranking.
Acht metric-dubbele kandidaataliases zijn uit de oorspronkelijke 640 regels
verwijderd: alle armen gebruiken dezelfde 632 kandidaten. Eén oud is_truth-
label week af van de officiële stereovrije/tautomer-canonicalisatie en is
voor alle armen identiek gecorrigeerd. RDKit 2026.03.3.

De echte gemeten en gecachte CE20/35-pieken leverden 2493 unieke spectra.
Het echte bevroren officiële checkpoint is uitsluitend op node2 CPU gebruikt:
228.883 seconden encoding, geen GPU en geen training. De encoder ontvangt
geen labels of scores. Bron- en inputhashes zijn gecontroleerd tegen de
uitgevoerde scripts. De cache ondersteunt hervatting zonder hercodering.

MRR@25, alle zestien identiteiten:

* RAW: 0.140000.
* RAW plus de vaste ICE/GL-cosines: 0.1498969780.
* Primair met de vooraf vaste 0.25 UltraMS-toevoeging: 0.1476562500.
* Gepaard verschil: -0.0022407280; bootstrap95 [-0.0099330357, 0.0037688874].
* Verwisselde querycontrole: delta -0.0013354701, met dezelfde dekking.
* Alleen UltraMS, basisfallback bij onvolledige dekking: 0.0807506665.

De kandidaatpool bevat zes van zestien juiste structuren (recall0.375).
Top25-hit is 5/16 en top1 is 2/16 voor basis en primair; één top1 komt uit de
lege query die ongewijzigd blijft. Conditionele primaire MRR is 0.39375
op de zes aanwezige structuren, geen vervanging van de volledige noemer.
Vijftien rankings veranderen; de eerste twee basisposities en de pool zijn
behouden. Voor officiële klassen1/2/3 ontbreken onafhankelijke labels:
metingen blijven null. Raw-generatorrecall is niet beschikbaar.

Beperkingen: klein hergebruikt positief pilotpanel, geen V39s-productiepariteit,
geen verse bevestiging, CE20/35 niet identiek aan meetenergie, onbekende
UltraMS-pretrainingblootstelling en uitsluitend raw-key MSG-filter. De
voorspellingscache bevat elders contextbotsingen: die zijn geweigerd. Geen
NP-DEV- of BLIND-evaluatie, geen claim op officiële CASMI-scorewinst. De
ongunstige configuratie bewijst niet dat alle mogelijke UltraMS-heads of
projecties onbruikbaar zijn; die vergen een nieuwe vooraf vastgelegde proef.
