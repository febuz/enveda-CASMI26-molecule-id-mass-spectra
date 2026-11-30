# De geleerde rangschikker: kenmerken, training en werking

## Waarom dit onderdeel een eigen hoofdstuk krijgt

Op het natuurproductprotocol werd één onderdeel de winnaar: de klassengemengde rangschikker met de kenmerken van het vingerafdruknetwerk, kortweg R+fp. Op de eenmalig geopende holdout verbetert hij klasse 2 met 0,154 en klasse 3 met 0,146 ten opzichte van V4, zonder klasse 1 te schaden. Met de documentatieprior erbij is hij de kern van de lijsten die het eigen systeem aan de fusie levert.

Dit hoofdstuk beschrijft het onderdeel zo, dat een lezer het kan narekenen:

- welke 42 getallen de rangschikker per kandidaat ziet;
- hoe hij is getraind;
- waarom het mengen van klassen het verschil maakt;
- hoe zijn uitvoer tot de eindvolgorde wordt gecombineerd.

De code staat in `experiments/audit_20261119/query_features.py`, voor de kenmerken, en in `analyze_v3.py` en `analyze_v4.py`, voor de training. De toepassing in het notebook staat in `experiments/final_notebook/casmi_final.py`, blok 9 en 10.

## De taak: rangschikken binnen één lijst

Voor elk testmolecuul levert de kandidatengenerator een lijst structuren met de juiste neutrale massa binnen een smal venster. Gemiddeld zijn dat enkele honderden kandidaten. De rangschikker hoeft niets te classificeren of te voorspellen buiten die lijst. Hij geeft elke kandidaat een score, en alleen de volgorde van de scores telt. De wedstrijdmaat beloont die volgorde: de reciproque rang van de juiste structuur binnen de bovenste 25.

Dit type probleem heet *learning to rank*. Het verschilt op twee punten van gewone classificatie. Ten eerste vergelijkt de verliesfunctie kandidaten binnen dezelfde lijst. Een kandidaat die absoluut een hoge score krijgt, maar lager staat dan een betere kandidaat in dezelfde lijst, levert geen winst op. Ten tweede telt een fout bovenaan zwaarder dan een fout onderaan, omdat de reciproque rang snel afneemt: van 1 naar 0,5 naar 0,33.

## De 42 kenmerken

Elk kenmerk is een getal per kandidaat, berekend uit de spectra van het molecuul, de structuur van de kandidaat en de referentiebibliotheek. De kenmerken vallen in zes groepen.

### Groep 1: identiteit en catalogus (15 kenmerken)

| Kenmerk | Betekenis |
|---|---|
| `analog` | Gewogen structuurgelijkenis van de kandidaat met de acht beste bibliotheekburen van de query. Elke buur weegt met zijn spectrale overeenkomst tot de derde macht. Een kandidaat die lijkt op de stoffen met het meest gelijkende spectrum, scoort hoog. |
| `library` | De gemiddelde directe spectrale overeenkomst van de kandidaat zelf met de query, over alle spectra van het molecuul. Nul als de kandidaat geen referentiespectrum heeft. |
| `coconut` | Of de kandidaat uit de COCONUT-catalogus van natuurproducten komt. |
| `mass_error_ppm` | Het verschil tussen de massa van de kandidaat en de neutrale massa van de query, in delen per miljoen. |
| `log_candidate_count` | De logaritme van de lengte van de kandidatenlijst. Een lange lijst betekent meer isomeren en dus een moeilijker probleem. |
| `mass`, `logp`, `tpsa`, `hbd`, `hba`, `rings`, `rotatable`, `sp3`, `heavy`, `fp_density` | Eenvoudige descriptoren van de kandidaatstructuur: massa, vetoplosbaarheid, polair oppervlak, waterstofbrugdonoren en -acceptoren, ringen, draaibare bindingen, aandeel sp³-koolstof, zware atomen en de dichtheid van de vingerafdruk. |

De descriptoren zeggen niets over het spectrum. Ze geven de rangschikker de mogelijkheid te leren welke soorten stoffen in deze data vaak de juiste blijken. Daarmee werken ze als een zachte prior.

### Groep 2: fragmentverklaring, eerste versie (8 kenmerken)

Voor elke kandidaat worden de fragmenten berekend die ontstaan door één acyclische binding te breken. Per spectrum wordt nagegaan hoeveel van de gemeten pieken daarmee te verklaren zijn. De kenmerken zijn:

- het aandeel verklaarde intensiteit (`cut_intensity_coverage`);
- het aandeel verklaarde pieken (`cut_peak_coverage`);
- de dekking van de tien sterkste pieken (`cut_top10_coverage`);
- het aantal fragmenthypothesen (`cut_log_hypotheses`);
- de precisie van de matches (`cut_match_precision`);
- de dekking via neutrale verliezen (`loss_intensity_coverage`);
- twee administratieve kenmerken: `cut_applicable` en `cut_spectrum_count`.

### Groep 3: fragmentverklaring, tweede versie (8 kenmerken)

De tweede versie volgt een forumrecept. Zij breekt één of twee bindingen, ook in ringen. Een fragment uit twee breuken weegt 0,6 keer dat uit één breuk. Zij staat waterstofverschuivingen van −2 tot +3 toe en matcht op 0,005 dalton.

Naast dekkingsmaten bevat deze groep twee ongebruikelijke kenmerken. `v2_loghyp` telt het aantal hypothesen. Een kandidaat met veel mogelijke fragmenten verklaart pieken makkelijker door toeval, en dit kenmerk laat de rangschikker daarvoor corrigeren. `v2_parsimony` meet het gemiddelde minimale aantal breuken per verklaarde piek: hoe eenvoudiger de verklaring, hoe beter.

### Groep 4: bibliotheekbewijs (8 kenmerken)

Deze groep vat samen wat de referentiebibliotheek van 1,02 miljoen spectra over de kandidaat zegt.

| Kenmerk | Betekenis |
|---|---|
| `dmax` | De hoogste directe overeenkomst van een referentiespectrum van deze kandidaat met een van de queryspectra. Dit is het getal waarop de vaste regel van V4 drempelt bij 0,7. |
| `dmargin` | Het verschil tussen `dmax` van deze kandidaat en de hoogste `dmax` van alle andere kandidaten in de lijst. Positief alleen voor de beste kandidaat. |
| `n_hit05`, `n_hit07` | Het aantal queryspectra waarin de kandidaat een directe overeenkomst van minstens 0,5 of 0,7 heeft. |
| `top1cnt` | Het aantal queryspectra waarin de kandidaat de eerste bibliotheekidentiteit is. |
| `emax`, `emargin`, `n_ehit05` | Dezelfde drie maten op basis van de entropie-overeenkomst. Die wordt herberekend voor de 32 beste treffers per spectrum. |

Juist de marges en tellingen geven de rangschikker wat de vaste regel mist. Een treffer met een overeenkomst van 0,72 die ver boven de tweede kandidaat uitsteekt en in drie van de drie spectra terugkomt, is iets anders dan een treffer van 0,72 die nauwelijks beter is dan een isomeer en maar in één spectrum verschijnt.

### Groep 5: de bevroren productierangschikker (1 kenmerk)

`rk` is de score van de rangschikker die in de productieversie zat. Die is op 156 identiteiten getraind, met de kenmerken van groep 1 en 2. De nieuwe rangschikker hoeft daardoor niet opnieuw te leren wat de oude al kon, en kan zich richten op de correcties.

### Groep 6: het vingerafdruknetwerk (2 kenmerken)

`fp_mlp` is de overeenkomst tussen de voorspelde vingerafdruk van het molecuul en de werkelijke vingerafdruk van de kandidaat. Het netwerk uit hoofdstuk 43 voorspelt per bit een kans, en de overeenkomst is een Tanimoto-maat op kansen:

```python
inter = C @ p                                   # C: kandidaat-bits (0/1), p: voorspelde bitkansen
fp_mlp = inter / (p.sum() + C.sum(1) - inter + 1e-6)
fp_mlp_gap = fp_mlp - fp_mlp.max()              # afstand tot de beste kandidaat in dezelfde lijst
```

Het tweede kenmerk, de afstand tot de beste kandidaat, maakt het getal vergelijkbaar tussen lijsten. Een overeenkomst van 0,4 is veel in een lijst waar de rest onder 0,2 blijft, en weinig in een lijst vol nauwe isomeren.

Voor de kenmerken op de toetspanelen is de foldveilige versie van het netwerk gebruikt. Die heeft geen van de 1.910 protocolidentiteiten gezien. In de inzending gebruikt het notebook de productieversie, die op meer data is getraind. Op de eigen validatie scoren beide perceptrons nagenoeg gelijk, 0,530 en 0,520 isomeer-MRR, zodat de verdeling van het kenmerk in training en inzending vergelijkbaar is.

## De training

De rangschikker is een ensemble van drie gradient-boosted beslisbomen met de LambdaRank-doelfunctie, getraind met LightGBM. LambdaRank optimaliseert direct een rangmaat, hier NDCG. Die maat beloont, net als de wedstrijdmaat, vooral de juiste kandidaat bovenaan.

| Instelling | Waarde |
|---|---|
| Doelfunctie en maat | `lambdarank`, NDCG bij 1, 5 en 25, afkapping op 25 |
| Leersnelheid, rondes | 0,05; 400 |
| Bladeren per boom, minimum per blad | 31; 50 |
| Kenmerk- en rijsteekproef | 0,8 en 0,8 per ronde |
| Zaden | 17, 41 en 83; de drie voorspellingen worden gemiddeld |

De instellingen zijn vooraf vastgezet en niet op de toetsdata afgestemd.

Een trainingsgroep is één combinatie van molecuul, conditie (schoon of verstoord) en klasse. Elke trainingsidentiteit verschijnt dus tot zes keer: in drie gesimuleerde klassen, elk schoon en verstoord. De klassen verschillen alleen in wat de bibliotheek mag tonen:

- **klasse 1:** de referentiespectra van de juiste stof uit andere bibliotheken blijven zichtbaar;
- **klasse 2:** alle spectra van de juiste stof zijn verborgen;
- **klasse 3:** daarnaast zijn ook de spectra verborgen van elke stof die structureel op de juiste lijkt, met een Tanimoto-overeenkomst van minstens 0,7.

Groepen zonder juiste kandidaat in de lijst zijn uit de training verwijderd. Daar valt niets te leren. Op het natuurproductprotocol trainde de rangschikker op 1.117 identiteiten met 444.507 kandidaatrijen.

## Waarom het mengen van klassen het verschil maakt

De vaste regel van V4 zegt: een directe overeenkomst van 0,7 of hoger gaat naar plaats 1. Die regel is goed in klasse 1 en slecht in klasse 2 en 3. Daar is een hoge overeenkomst vaak die van een isomeer met een gelijkend spectrum.

De rangschikker ziet in zijn training dezelfde hoge overeenkomst in alle drie de situaties, met het juiste antwoord erbij. Hij kan dus leren onder welke omstandigheden zo'n treffer betrouwbaar is. Volgens de kenmerkbelangen gebruikt hij daarvoor vooral de marge tot de tweede kandidaat, de entropiemarge, het aantal spectra met een treffer en de massafout.

Een rangschikker die alleen op klasse 2 en 3 was getraind, zou leren dat bibliotheektreffers misleiden. Precies dat was het gebrek van de productieversie, zoals hoofdstuk 44 beschrijft. Een rangschikker die alleen op klasse 1 was getraind, zou alle treffers vertrouwen. Het mengen is wat de afweging mogelijk maakt.

## Waar de rangschikker op leunt

De verdeling van de winst over de kenmerken, gemiddeld over de drie zaden, voor de rangschikker R zonder vingerafdruk op het natuurproductprotocol:

| Kenmerk | Aandeel | Groep |
|---|---:|---|
| `rk`, de bevroren productierangschikker | 30,0% | 5 |
| `analog` | 10,3% | 1 |
| `mass_error_ppm` | 5,2% | 1 |
| `emargin` | 4,5% | 4 |
| `coconut` | 4,0% | 1 |
| `fp_density` | 3,3% | 1 |
| `v2_loghyp` | 3,2% | 3 |
| `logp` | 3,0% | 1 |
| `cut_log_hypotheses` | 2,7% | 2 |
| `v2_precision` | 2,6% | 3 |
| `dmargin` | 2,6% | 4 |
| `v2_int12w` | 2,5% | 3 |
| `emax` | 2,2% | 4 |
| `cut_intensity_coverage` | 2,1% | 2 |
| `sp3` | 2,0% | 1 |

![Figuur 10. Kenmerkbelang van de klassengemengde rangschikker zonder vingerafdruk, op het natuurproductprotocol, gekleurd per kenmerkgroep.](figuren/fig10_kenmerkbelang.png)

Drie dingen vallen op.

- **De productierangschikker blijft het fundament, maar weegt minder zwaar.** Op de domeinvreemde panelen van versie 3 droeg hij 60 procent bij. Op natuurproducten nemen de analoge score, de massafout en de bibliotheekmarges een groter deel over.
- **De twee kenmerken die het aantal fragmenthypothesen tellen,** `v2_loghyp` en `cut_log_hypotheses`, staan samen op bijna 6 procent. De rangschikker heeft geleerd dat een kandidaat met veel mogelijke fragmenten zijn verklaarde pieken minder verdient. Dat is een correctie voor meervoudig toetsen, ontdekt door het model zelf.
- **De bibliotheekmarges wegen zwaarder dan het bibliotheekniveau.** `emargin` en `dmargin` staan samen boven de 7 procent. `library` en `dmax` staan niet in de top 15. Wat telt is niet hoe hoog een treffer is, maar hoeveel hoger dan het alternatief.

## Van score naar eindvolgorde

De rangschikker geeft per kandidaat een score. In de inzending wordt die gecombineerd met de documentatieprior, zoals vastgelegd in `final_score`:

```python
def final_score(winner, fusion, rank, dmax, emax, pop=None, w_pop=0.):
    base = rank if winner.startswith('R') else fusion
    if w_pop and pop is not None:
        z = (base - base.mean()) / (base.std() + 1e-9)    # standaardiseren binnen de lijst
        return z + w_pop * pop + (gate(tag) if gated else 0.)
    ...
```

Voor R+fp is er geen poort, en de eindscore is dus de gestandaardiseerde rangschikkerscore plus 0,15 keer de prior. Het standaardiseren binnen de lijst maakt het gewicht van de prior onafhankelijk van de schaal van de rangschikker. Zonder standaardisatie zou een lijst met weinig spreiding in de rangschikkerscore door de prior worden gedomineerd, en een lijst met veel spreiding niet.

Daarna volgt de ontdubbeling op de wedstrijdsleutel: de eerste veertien tekens van de InChIKey, na tautomeernormalisatie met RDKit 2026.03.3 en zonder stereochemie. De bovenste 25 unieke sleutels vormen de inzending. Voor de fusie schrijft het notebook per molecuul ook de sleutels en de vlag voor een sterke bibliotheektreffer weg. Die vlag staat aan als de eerste kandidaat een directe overeenkomst van minstens 0,7 heeft.

## Wat de rangschikker nog niet kan

De rangschikker herordent de lijst die hij krijgt. Een structuur die niet in de lijst staat, kan hij niet vinden. Op het natuurproductprotocol staat de juiste structuur in klasse 2 en 3 bij 92 procent van de identiteiten in de lijst. Dat panel is echter geselecteerd op aanwezigheid in COCONUT. Op de echte test is de dekking in klasse 3 veel lager, zoals de kalibratie in hoofdstuk 49 laat zien. Daar ligt de grens van dit onderdeel. De volgende winst moet uit de kandidatengeneratie komen, met de rangschikker als het filter dat nieuwe kandidaten op hun plaats zet. Het negatieve resultaat van de naïeve catalogusvereniging laat zien hoe nodig dat filter is: meer kandidaten zonder goede rangschikking kostte 0,07 MRR.

## Een cascade van klassificaties getoetst

Een logische uitbreiding van de rangschikker is een cascade. Daarin beslist eerst een apart model in welke situatie een molecuul zich bevindt. Daarna rangschikt een specialist voor die situatie. Op verzoek van de opdrachtgever is zo'n cascade vooraf vastgelegd en op het ontwikkeldeel van het natuurproductprotocol getoetst. De opzet had vier niveaus:

1. **Klasse-router.** Een router op molecuulniveau schat de kans dat het spectrum van de juiste stof in de bibliotheek staat, dus klasse 1. Hij gebruikt de sterkste bibliotheek-, entropie- en vingerafdruksignalen uit de kandidatenlijst.
2. **Dekkingsrouter.** Een tweede router schat de kans dat de juiste structuur überhaupt in de lijst staat.
3. **Specialisten.** Twee rangschikkers met dezelfde kenmerken: één getraind op alleen klasse 1, één op alleen klasse 2 en 3.
4. **Combinatie.** Een zachte combinatie (gewogen met de routerkans), een harde keuze, een specialist alleen voor klasse 1, en een ensemble van vier paden.

Elke router en elke kansschatting gebruikte drie schatters, waarvan de uitkomsten werden gemiddeld: gradient boosting, logistische regressie en isotone regressie op het sterkste afzonderlijke kenmerk.

**De routers werken.** De klasse-router scheidt klasse 1 van de rest met een AUC van 0,80, de dekkingsrouter haalt 0,92. Het sterkste afzonderlijke signaal voor klasse 1 is de hoogste entropie-overeenkomst in de lijst. Voor dekking is dat de hoogste analoge score.

**De cascade wint niet.** Geen van de vier combinaties haalde de vooraf vastgelegde drempel van +0,011 boven de klassengemengde rangschikker met prior. De specialist voor klasse 1 verbeterde klasse 1 duidelijk: +0,030 op schone en +0,047 op verstoorde spectra, met intervallen boven nul. Hij kostte in klasse 2 en 3 echter 0,03 tot 0,05. De harde keuze kostte in klasse 1 zelfs 0,08 tot 0,19.

![Figuur 9. De cascade getoetst tegen de klassengemengde rangschikker met prior. Elke variant die meer gewicht aan een specialist voor klasse 1 geeft, wint in klasse 1 en verliest in klasse 2 en 3.](figuren/fig09_cascade.png)

De verklaring zit in de nauwkeurigheid van de router. Een AUC van 0,80 betekent dat een merkbaar deel van de moleculen zonder bibliotheekspectrum toch naar de specialist voor klasse 1 gaat. Die specialist heeft geleerd sterke treffers te vertrouwen, en voor die moleculen is dat precies verkeerd. De klassengemengde rangschikker heeft dat probleem niet: hij weegt de bewijzen per kandidaat en hoeft geen harde beslissing per molecuul te nemen.

Hieruit volgt een scherpere vraag voor het verse bevestigingspaneel. Is er een groep moleculen die met zeer hoge zekerheid herkend wordt, bijvoorbeeld met een routerkans van 0,9 of hoger, waar de specialist alleen voordeel brengt? Die drempel is achteraf bedacht. Hij mag daarom pas op een nieuw paneel worden beoordeeld.

**De antwoordbanden.** Voor elk molecuul is ook de kans geschat dat de eerste kandidaat juist is, en de verwachte reciproque rang. Dat gebeurde kruisgevalideerd: een schatter beoordeelt nooit een molecuul dat hij in zijn training heeft gezien. De kansen zijn informatief: Brier-score 0,18, verwachte kalibratiefout 0,04. Per klasse zijn ze echter 0,05 tot 0,07 te optimistisch. De voorspelde gemiddelde reciproque rang in klasse 2 was bijvoorbeeld 0,68, de werkelijke 0,61. Banden die per groep kloppen, vragen kalibratie per groep. Conforme kandidatenverzamelingen zijn daar de logische volgende stap voor (hoofdstuk 53).

## Naschrift (30-11): overdracht tussen domeinen

Een geleerde rangschikker combineert scores zoals een *mixture of models*: hij leert per querytype welke bron te vertrouwen. Dat werkt alleen als hij traint op queries die op het doeldomein lijken. Een LambdaRank-model dat op de blinde set BLIND was getraind, verloor op de NP-ontwikkelsets 0,02 tot 0,03 tegenover de eenvoudige basisscore. Dat gebeurde ook als residu op die basisscore. Eén geleerd gewicht droeg wel over. Hoofdstuk 123, §5.2 beschrijft deze toets. De MassSpecGym-audit (2026) gebruikt om dezelfde reden een nul-geïnitialiseerde residu-uitvoer en een schadegrens.
