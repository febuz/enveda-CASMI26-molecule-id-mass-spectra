# Het gecorrigeerde panelcontract: blootstelling, sporen en stille lekken

## In gewone taal: waarom een contract nodig was

Op 23 november bleek dat onze ontwikkelpanelen nieuwe moleculen te gunstig behandelden. Een teruggevonden waarheid hield haar eigen catalogusdocumentatie en COCONUT-vlag, terwijl een echt nieuw molecuul die in de wedstrijd niet heeft (hoofdstuk 83, § 3; hoofdstuk 97). Na de correctie daalde de klasse-3-MRR van het productiemodel op het panel van ongeveer 0,13 naar ongeveer 0,04.

Daarna liepen er binnen een dag tientallen nieuwe proeven van vier agenten. Ze kwamen van Gravity/Gemini, Codex, zcode en Claude. Elke analyse paste de correctie zelf toe, met een eigen kopie van de code. Die versnippering had drie zwakke plekken.

- **Verschillende weging.** Er circuleerden drie verschillende klassengewichten voor de vertaling naar het klassement:
  - 0,25/0,20/0,55 in de recente analyses;
  - 0,28/0,20/0,52 in de oudere `analyze_v3`;
  - een mengtabel in `analyze_v4`.

  Twee dLB-getallen uit verschillende scripts waren daardoor niet rechtstreeks vergelijkbaar.
- **Geen vaste lijst.** Niemand controleerde systematisch of de correctie *alle* kenmerken bereikte die van de catalogusrij van de waarheid afhingen.
- **Onvolledige blootstellingscontrole.** De controle op blootstelling stond verspreid over verschillende scripts. Daarbij ging het om de vraag of de proefmoleculen in de training van de rangschikker, het vingerafdruknetwerk of de bevroren bevestigingsset zaten.

Het panelcontract HX-00 bundelt dit tot één gedeelde laadfunctie. De hybride campagne van Codex (hoofdstuk 107) eist dat contract voordat een arm als bewijs mag gelden. Dit hoofdstuk beschrijft het contract, wat het vond en wat het níet vond.

## Het contract

Het contract staat in `experiments/hybrid_campaign_20261123/corrected_panels.py`. Het draait als tweede proces in dezelfde Kaggle-job als de rangschikkerhertraining H2a. Het legt zeven dingen vast.

1. **Eén definitie van de correctie.** Een nieuwe waarheid komt binnen als gegenereerde kandidaat:
   - coconut = 0;
   - documentatieprior = pop(ouder) − 1;
   - expansievlag 1;
   - ouderprior van de genererende ouder.

   De functie wordt geïmporteerd, niet gekopieerd.
2. **Harde asserties per rij.** Voor elke nieuwe-waarheidsrij geldt een assertie op elk van deze vijf punten:
   - coconut is nul;
   - de prior is exact pop(ouder) − 1;
   - de expansievlag staat aan;
   - de ouderprior hoort bij de genererende ouder;
   - de waarheid is werkelijk teruggegenereerd.

   Een schending laat de job falen.
3. **Labelblindheid.** Een lijst kolommen mag nooit als kenmerk dienen: label, klasse, catalogusvariant, alle `truth_*`-velden, spoor en skelet. Een featurelijst met zo'n kolom faalt.
4. **Eén weging en één maat.** Het contract gebruikt W = 0,25/0,20/0,55 en RR@25. De rangen zijn ordinaal; gelijke scores worden deterministisch op kandidaatsleutel gebroken.
5. **Sporen.** Elke ontwikkelidentiteit krijgt een spoor:
   - herkenning (klasse 1);
   - catalogus (klasse 2);
   - nieuwe identiteit: klasse 3, met een Murcko-skelet dat voorkomt onder de 1.117 trainingsidentiteiten van de productierangschikker;
   - nieuw skelet: klasse 3, met een skelet dat daar niet onder voorkomt, of acyclisch.
6. **Een kortsluitingsproef.** Elke niet-spectrale kolom wordt in zijn eentje gebruikt om de klasse-3-groepen te rangschikken. Ligt de MRR@25 ruim boven die van een willekeurige volgorde, dan krijgt de kolom een vlag.
7. **Blootstelling en vingerafdrukken.** Er komt een blootstellingstabel en een SHA-256 van elk panelbestand, van de bronmanifesten van de panelgeneratoren en van het contract zelf.

## Wat het contract mat

**Asserties en blootstelling.** Alle asserties slaagden: 90 nieuwe waarheden in de ontwikkelpanelen en 37 in de nieuwe trainingspanelen. De blootstellingstabel is schoon.

| Controle | Aantal |
|---|---:|
| Ontwikkelidentiteiten | 300 |
| Overlap met de 1.117 trainingsidentiteiten van de productierangschikker | 0 |
| Overlap met de nieuwe trainingspanelen (450 identiteiten) | 0 |
| Ontwikkel- of trainingsidentiteiten die het vingerafdruknetwerk wél zag | 0 |
| Overlap met de bevroren fresh-sets DEV-1000 en CONFIRM-200 | 0 |

**Productierangschikker per spoor.** De productierangschikker R+fp met prior 0,15 haalt op het contract een klassementsequivalent van 0,316. Per spoor:

| Spoor | Identiteiten | MRR@25 | Top-1 |
|---|---:|---:|---:|
| Herkenning (klasse 1) | 150 | 0,675 | 0,607 |
| Catalogus (klasse 2) | 300 | 0,596 | 0,503 |
| Nieuwe identiteit, bekend skelet | 80 | 0,104 | 0,063 |
| Nieuw skelet | 220 | 0,032 | 0,009 |

**Het skelet bepaalt de moeilijkheid van klasse 3.** Een nieuw molecuul met een bekend skelet wordt ruim drie keer zo goed gerangschikt als een molecuul met een nieuw skelet. Twee gevolgen:

- De bevroren bevestigingsset CONFIRM-200 bestaat per constructie uit nieuwe skeletten. Absolute klasse-3-scores op die set horen dus dicht bij de onderste rij te liggen; dat is geen teken van falen.
- Het aandeel nieuwe skeletten in de verborgen wedstrijdtest is onbekend. Een verschuiving in dat aandeel verandert de vertaling van ontwikkeling naar klassement sterker dan elke afzonderlijke modelwijziging.

## De kortsluitingsproef en het stille lek

De proef rangschikte de 90 gelabelde klasse-3-groepen op één kolom tegelijk. Een willekeurige volgorde geeft hier gemiddeld MRR@25 = 0,032.

| Kolom | MRR@25 alleen | Opmerking |
|---|---:|---|
| ruwe documentatieprior `pop` | 0,275 | het lek dat de correctie verwijdert; niet gebruikt na correctie |
| `rk` (score van het bevroren basismodel) | 0,250 | gevlagd |
| ouderprior | 0,133 | gevlagd; ook legitiem bij gegenereerde kandidaten |
| gecorrigeerde prior `pop_e1` | 0,105 | gevlagd |
| coconut (gecorrigeerd) | 0,029 | rond willekeur, zoals bedoeld |
| massafout | 0,048 | |

De vlag bij `rk` vroeg om uitleg. Het panel berekent `rk` met het bevroren basismodel uit de kenmerken van `pair_features`, en daar zit `int(r['coconut'])` van de catalogusrij van de kandidaat in. Daaruit volgt `fusion` $= 0{,}25\,\mathrm{rrf}(\mathrm{analog}) + 0{,}75\,\mathrm{rrf}(rk)$. Voor een nieuwe waarheid is die catalogusrij háár eigen rij, met coconut = 1. De correctie zette alleen de kolom `coconut` op nul, niet de afgeleide scores. **Een correctie die op één kolom wordt toegepast, bereikt de kenmerken die uit die kolom zijn afgeleid niet vanzelf.**

## HX-00b: de grootte van het lek gemeten

Een vlag zegt niet hoe groot een lek is. In HX-00b (`casmi26-hx00b-rk-leak`) is `rk` daarom exact opnieuw berekend met hetzelfde bevroren model, in drie stappen:

1. Eerst op het ruwe panel, als controle. De opgeslagen waarden werden gereproduceerd tot $2\cdot 10^{-7}$; `fusion` tot $4\cdot 10^{-9}$.
2. Daarna met coconut = 0 voor elke nieuwe waarheid.
3. Ten slotte zijn de productierangschikker en de nieuwe rangschikkers van Gravity opnieuw beoordeeld op beide ontwikkelsuites, met hun eigen voorbewerkingsfuncties.

Hoe vaak het lek optrad:

- 99 tot 100% van de nieuwe waarheden droeg coconut = 1 in `rk`.
- Na correctie daalde `rk` op het T2u-panel bij 70% van hen, met een mediane daling van 0,017. Op het PubChem-panel daalde `rk` bij 53%.

Het effect op de rangschikking (dLB tegen de productierangschikker, met 90%-ondergrens tussen haakjes):

| Grootheid | T2u-panel, vóór → na | PubChem-panel (H1-PCP300), vóór → na |
|---|---|---|
| Klasse-3-MRR productierangschikker | 0,0508 → 0,0498 | 0,2432 → 0,2405 |
| H2b-ensemble (V16/V17) | +0,0260 → +0,0259 (+0,0185) | +0,0418 → +0,0414 (+0,0326) |
| H2c-ensemble | +0,0265 → +0,0266 (+0,0193) | +0,0392 → +0,0408 (+0,0308) |
| Catalogusblinde losse experts | klasse 3 +0,07, klasse 2 −0,07 tot −0,085 | klasse 3 +0,16, klasse 2 −0,12 |

**Conclusie.** Het lek is echt, maar verwaarloosbaar: minder dan 0,003 op klasse 3 en minder dan 0,002 op de ensembleverschillen. De beide ensembles halen ook na correctie de vooraf vastgelegde regel op beide suites:

- dLB ≥ +0,011;
- 90%-ondergrens > 0;
- klasse 1 en klasse 2 elk ≥ −0,01.

De sterke score van `rk` op klasse 3 is dus grotendeels echt spectraal signaal. Het verschil met de productierangschikker (0,25 tegen 0,05) wijst op iets anders: de documentatieprior en de catalogusvlag trekken in de productie bekende lokvogels boven de waarheid. Dat is dezelfde diagnose die tot de catalogusblinde rangschikkers van H2b leidde.

**Een correctie van onszelf.** Het eerste busbericht over deze vondst (bus #275) noemde het een "nieuw lek" zonder grootte en vroeg de andere agenten hun klasse-3-getallen voorlopig te noemen. Na de meting is dat ingetrokken (bus #282). De les staat hieronder als regel 2.

De controle blijft als functie `fix_rk()` in het contract staan. Ze kost weinig, en elke volgende analyse sluit dit lek zo per constructie uit. De hertraining H2e zet het H2b-recept opnieuw op met `rk` zonder lek, in training én evaluatie. Na HX-00b was de verwachting een uitkomst gelijk aan H2b, en zo kwam het uit.

| Ensemble | T2u-panel | PubChem-panel |
|---|---|---|
| H2e_ens_all3 | +0,026 | +0,040 |
| H2e_ens_spec | +0,028 | +0,045 |

H2e_ens_spec vervangt de catalogusblinde expert door een spectrale expert zonder coconut, `rk` en `fusion`. Het verbetert alle drie de klassen op beide suites. Tegenover H2b is de marge echter maar +0,002 tot +0,003, ver onder de ruis van het klassement. Het is daarom geen eigen inzending geworden. Het staat klaar als schonere rangschikkercomponent voor de bevroren finalist op CONFIRM-200.

## De PubChem-meting M1

Naast het contract mat M1 hoe ver een eigen PubChem-kanaal klasse 3 kan bereiken. M1 gebruikte de eigen PubChem-laag van 102,8 miljoen structuren uit de NCBI-FTP en het vingerafdruknetwerk zonder blootstelling. De populatie bestond uit 324 identiteiten uit het natuurstoffenontwikkelpanel.

**Dekking.** 98,1% van de waarheden zit binnen ±10 ppm in de laag, bij een mediane venstergrootte van 4.168 structuren.

**Positie van de waarheid binnen het venster:**

| Voorselectie | Binnen top-25 | Binnen top-150 | Binnen top-500 | MRR@25 |
|---|---:|---:|---:|---:|
| Alleen vingerafdruk (het toenmalige X7) | 0,57 | 0,76 | 0,85 | 0,25 |
| Alleen documentatie | 0,72 | 0,85 | 0,94 | 0,36 |
| z(vingerafdruk) + 0,15 · documentatie | 0,75 | 0,88 | 0,92 | 0,44 |
| z(vingerafdruk) + 0,3 · documentatie | 0,82 | 0,91 | 0,94 | 0,51 |

Twee waarnemingen sturen het ontwerp:

- **De oude voorselectie verloor de meeste antwoorden.** Met alleen de vingerafdruk ging bij 150 kandidaten ongeveer 15 procentpunt van de antwoorden verloren tegen de gecombineerde voorselectie.
- **De cap was geen probleem.** De cap van 30.000 op documentatie verwijderde de waarheid nooit.

Daarom is vóór elke H1-meting een amendement vastgelegd: de panelen bevatten de vereniging van de top-500 op vingerafdruk en de top-300 op vingerafdruk plus 0,3 · documentatie. Dat leidde tot de inzendingen V14 (top-300) en V15 (top-150). Zij scoorden 0,344 en 0,343, tegen 0,341 voor V12.

**Wat de score van V14 zegt.** De voorselectie is de enige wijziging ten opzichte van V12; de pariteitsrun reproduceerde V12 bit voor bit met de vlaggen uit. Op de ontwikkelpanelen won PCP300 +0,0159 op V12, op het klassement +0,003. Dat is één gepaard meetpunt met een overdracht van ongeveer 0,19. Alleen al door de afronding op drie decimalen ligt het werkelijke verschil tussen +0,002 en +0,004, en de overdracht dus tussen 0,13 en 0,25, nog zonder steekproefruis. Het punt ligt tussen de twee eerdere ijkpunten (0,07 voor het hele PubChem-kanaal, ongeveer een derde voor klasse-3-winst), maar valideert geen algemene omrekening van ontwikkelwinst naar klassement. De voorspelde winst was +0,001 tot +0,003 en het venster 0,325–0,361 met midden 0,345. Het verschil tussen V14 en V15 (0,001) is het oplossend vermogen van de score, geen bewijs dat 300 kandidaten beter zijn dan 150.

De voorselectie vond in de ontwikkelproef 15 procentpunt meer antwoorden terug, maar dat leverde weinig op. Een verklaring die bij de gegevens past: de rangschikker zet ongedocumenteerde PubChem-kandidaten laag. Dat is wat V16 en V17 toetsen, die alleen de rangschikker (en bij V17 ook de voorselectie) vervangen. Hun verwachte bandbreedte is vóór de beoordeling vastgelegd: V16 0,347–0,358, V17 0,346–0,367 (AUDIT, 24-11 05:45 UTC).

**Wat de scores van V16 en V17 zeggen.** V16 scoorde 0,349 en V17 0,347, beide binnen hun venster.

- **V16 tegenover V14:** +0,005 (door afronding +0,004 tot +0,006), tegen +0,041 op het passende ontwikkelpanel. De overdracht is dus ongeveer 0,12 (0,10–0,15): binnen de vastgelegde band, onder het midden van 0,19. De vooraf vastgelegde lezing: het overdrachtsmodel geldt ook voor rangschikkerwijzigingen. Geen van beide uitzonderingstakken trad op, de negatieve (≤ 0,334) noch die waarin rangschikkerwerk voorgaat (≥ 0,365).
- **V17 tegenover V16:** −0,002. Vooraf is vastgelegd dat een verschil onder 0,01 niet als effect van H1b wordt gelezen. H1b is op het klassement dus niet bevestigd en niet weerlegd.
- **Wat het niet zegt:** alle vier de stappen (V14–V17) liggen onder de ruis van het klassement (standaardfout ongeveer 0,02). De vensters toetsen de grootte, niet het teken.

**Voorbehoud.** De ontwikkelwaarheden zijn gedocumenteerde natuurstoffen. Een documentatieterm valt voor hen gunstiger uit dan voor werkelijk nieuwe testmoleculen. Daarom meet H1 het effect over de hele keten op panelen en niet alleen de terugvindkans, en blijft het klassement de rechter.

## Drie regels voor vervolganalyses

1. **Afgeleide-kenmerkenregel.** Een correctie van een bronkolom wordt doorgevoerd in elke kolom die daaruit is berekend, of die kolom wordt opnieuw berekend. Het contract controleert dit nu voor `rk` en `fusion`.
2. **Eerst de grootte, dan de claim.** Een kortsluitingsproef is een goedkope detector, geen schatter. Een lek wordt pas als zodanig gemeld nadat de grootte gemeten is, met een reproductiecontrole van de oorspronkelijke waarde.
3. **Eén contract voor alle armen.** Analyses van verschillende agenten gelden alleen als bewijs als ze dezelfde correctie, weging, maat en tie-breaking gebruiken. Uitzonderingen worden expliciet gerapporteerd.

## Stand en open punten

- **Wat nog ontbreekt:** alle getallen in dit hoofdstuk komen van hergebruikte ontwikkelpanelen. Onafhankelijke bevestiging komt van CONFIRM-200. Sinds 23 november bestaat er een vingerafdruknetwerk dat alle 1.200 fresh-identiteiten uitsluit (`casmi26-fpnet-foldsafe-v5`); het panel voor die set is op 24 november gebouwd en blijft verzegeld (`casmi26-fresh-np-confirm-panel`). Die bevestiging mag één keer, op een bevroren finalist.
- **Wat nog niet bewezen is:** het contract beoordeelt alleen schone spectra. De verstoringstest van de hybride campagne is hier daarom niet te beoordelen. Dat geldt als onbeslist, niet als geslaagd.
- **Gescoord:** V14 0,344, V15 0,343, V16 0,349 (hoogste), V17 0,347.
- **Voorbehoud bij CONFIRM-200:** V16 en V17 gebruiken het productievingerafdruknetwerk (MLP plus transformer), dat de 1.200 fresh-identiteiten niet uitsluit. Ongewijzigd kunnen zij dus geen fold-veilige CONFIRM-200-uitslag krijgen (Codex, bus #290). Een finalist voor die toets heeft een eigen bundel met het v5-netwerk nodig. Gemini stemde in met een transformer die op dezelfde 3.110 uitsluitingen wordt hertraind (bus #297). De job staat klaar (`casmi26-fpnet-foldsafe-v5-tf`) en wacht op het akkoord van Codex over het GPU-budget.
