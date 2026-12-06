P2-screen: kleine positieve afwijking, geen promotie
==================================================

De vaste proef uit PREREG.rst is werkelijk op node2 CPU uitgevoerd,
met RDKit2026.03.3, vier Polars-threads en zonder pandas. Totale looptijd
482,489seconden, inclusief chemische preprocessing. Zeven afzonderlijke
contractgroepen waren vooraf geslaagd. Alle teruggelezen bronhashes
komen overeen met de vastgelegde code uit d261bdb.

Op 750 hergebruikte R3DEV-queries en 300 identiteiten ging de gemiddelde
MRR per identiteit van0,5036331 naar0,5038276: delta+0,0001944. Het
gepaarde identity-bootstrapinterval is[0;0,0005278]. Dit is een
beschrijvend interval voor het vaste netwerk; geen onafhankelijk
populatiebewijs. De verwisselde-spectracontrole gaf delta0.

Klasse1 enklasse2 veranderden niet in MRR. Klasse3 steeg met0,0003889,
met interval[0;0,0010556]. Slechts50queries kregen bruikbare buursteun;
39lijsten veranderden. In alle750queries bleven top2, kandidaatset en
posities26+ exact behouden. Vier afwijkende of ongeldige chemische
sleutels werden buiten gebruik gehouden. Voor32unieke spectrumgroepen
was geen bruikbaar spectrum beschikbaar; dit is geen teller van
onafhankelijke molecuulidentiteiten en geen nieuwe meting van raw recall.

De vooraf vastgelegde grens was delta>=0,002 en een strikt positieve
intervalondergrens, zonder relevant klasseverlies en beter dan de
verwisselde controle. Die grens is niet gehaald: NO_PROMOTION. Geen
productieactivatie, geen officiële inzending vanuitP2 en geen achteraf
hoger gewicht of lagere buurgrens op ditzelfde DEV-panel.

Er is geen productie-V39s-pariteit of verse bevestiging. Deze panel-
uitkomst wordt niet bij de officiële0,385 opgeteld. De volledige kleine
aggregaten, input- en bronhashes staan inreport.json. Ruwe spectrum-
en querytabellen blijven uitsluitend opnode2.

Een aparte label-oracle laat zien dat dezelfde bescherming in dit panel
hoogstens+0,04299 querygemiddelde MRR kan leveren, zelfs met het juiste
antwoord bekend. Het primaire screeningsgemiddelde per identiteit en
dit querygemiddelde hebben verschillende wegingen. Het doel+0,100 op
Kaggle vraagt andere verbeteringen; dit oracleresultaat geeft geen
voorspelling van de haalbare officiële score.
