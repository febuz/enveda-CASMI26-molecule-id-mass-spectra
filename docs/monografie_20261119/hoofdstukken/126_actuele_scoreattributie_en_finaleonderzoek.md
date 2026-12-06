# Actuele scoreattributie en onderzoek voor de finale

Scorestand gecontroleerd op 30 november 2026, 22:34 UTC. De CAS9-trainingsstatus hieronder is een afzonderlijke momentopname van 21:18 UTC. Officiële publieke scores zijn opnieuw via de ingelogde Kaggle-CLI gelezen. Het uitgangspunt blijft **V26e = 0,381**. **V26i = 0,381** evenaart die score. **V27f = 0,371** is inmiddels gescoord en verbetert de referentie niet. Voor een score strikt boven 0,40 is meer dan **+0,019 absolute MRR** nodig: bijna 5% relatieve verbetering. Praktisch mikken we op minimaal 0,401, dus +0,020.

De grootste kans ligt in een betere beslissing tussen isomeren binnen het volledige productiepad, met behoud van kandidaatdekking. CAS9 is daarvoor een kandidaat, maar zijn interne scores zijn nog geen wedstrijdwinst. Extra trainingsduur, grotere databases en extra modellen hebben afzonderlijk geen bewezen positieve opbrengst.

## Wat de officiële score wel laat ontleden

De [officiële evaluatie](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/overview/evaluation) gebruikt MRR@25 per molecuul. De eerste juiste structuur op rang 1 levert 1 op, op rang 2 een half en op rang 25 een vijfentwintigste; een ontbrekende juiste structuur levert nul op. Matching gebruikt de voorgeschreven RDKit-canonicalisatie en InChIKey14.

Er zijn drie verschillende ontledingen:

1. **Score per query en rang.** De officiële score is de som van de reciproke rangen gedeeld door de officiële noemer. De verborgen labels en rangen zijn niet beschikbaar. Daardoor kunnen we niet vaststellen welk gedeelte van 0,381 uit rang 1, rang 2–5, rang 6–25 of uit elk chemisch domein komt.
2. **Historische scorestappen.** De opeenvolgende gemeten totaalscores vormen wel een sluitende rekening. Die staat hieronder. Ze schrijft winst toe aan een versieovergang, niet automatisch aan één databron of één model.
3. **Marginale componentbijdragen.** Een gecontroleerde ablatie meet wat uitzetten of toevoegen van een component doet binnen een bepaalde configuratie. De M1-ablatie bestaat; een volledige ablatiematrix van V26e bestaat nog niet. Ensemblegewichten zijn geen percentages van de officiële score.

De projectgewichten 0,25/0,20/0,55 en het eerdere 0,28/0,20/0,52 zijn **ontwikkelproxies**, geen in deze audit geverifieerde officiële klassegewichten. Gebruik ze niet om bijvoorbeeld 55% van 0,381 als een gemeten klasse-3-bijdrage te presenteren. Ook de 297 library-locks in de downloadbare 400-query-uitvoer bewijzen geen aandeel in de verborgen officiële score.

## Sluitende historische rekening

Onderstaande route gebruikt uitsluitend gescoorde officiële inzendingen. De verschillen zijn berekend uit de op drie decimalen gerapporteerde scores. Gelijke afgeronde scores kunnen kleine tegengestelde query-effecten verbergen.

| Stap | Configuratie of verandering | Publieke score | Verschil met vorige rij | Interpretatie |
|---|---|---:|---:|---|
| Productie | Oorspronkelijke fragment- en analoogmotor | 0,177 | uitgangspunt | Gezamenlijke basis; intern niet verdeeld |
| V4 | Bibliotheek naar 1.024.092 spectra plus sterke-trefferregel | 0,263 | +0,086 | Twee veranderingen samen |
| V7 | R+fp en verwijdering van de harde poort | 0,303 | +0,040 | Via V6: +0,035 en daarna +0,005 |
| V9 | Eigen PubChem-documentatieprior, zonder poort | 0,313 | +0,010 | Effect in deze R+fp-configuratie |
| V10 | Eigen NP-uitbreiding met ouderprior | 0,334 | +0,021 | Generatie en behandeling van nieuwe kandidaten samen |
| V12 | Eigen PubChem-kandidaatkanaal | 0,341 | +0,007 | Aanvullende retrievalroute |
| V14 | H1-selectie met PCP300 | 0,344 | +0,003 | Andere selectie binnen PubChem |
| V16 | H2b-ensemble | 0,349 | +0,005 | Meerdere rankers samen |
| V22 M1-only | H2eSpec plus M1 | 0,353 | +0,004 | Versieovergang; M1 heeft daarnaast een gematchte controle |
| V23a | M1-gewicht naar 0,28 | 0,354 | +0,001 | Klein afgerond verschil |
| V23b | E5SpecR4 | 0,359 | +0,005 | Ensemblewijziging |
| V25c | FPNet v6 TF/MLP-ensemble, met gerepareerde integratie | 0,371 | +0,012 | Modelupgrade plus integratie; geen zuivere architectuurablatie |
| V26a | CSI-achtige Bayes/logodds-blend op 0,5 | 0,377 | +0,006 | Andere fingerprintscore |
| V26e | FPNet v7 in V26a | **0,381** | **+0,004** | Checkpointupgrade binnen dezelfde lijn |

**Rekensom:** 0,177 + 0,086 + 0,040 + 0,010 + 0,021 + 0,007 + 0,003 + 0,005 + 0,004 + 0,001 + 0,005 + 0,012 + 0,006 + 0,004 = **0,381**. Verbetering sinds de oorspronkelijke productie: **+0,204**, oftewel 115,3% relatief.

V5 en V5b staan bewust buiten deze optelling. V5 gebruikte een prior van een derde en haalde 0,284; V6 en V7 gingen verder zonder die prior. Hun +0,021 nog eens optellen bij de route via V7 en de eigen V9-prior zou dubbeltellen en verschillende configuraties mengen.

Bronnen: live scoresnapshot, historische attributie, V26e-resultaat.

## Methodieken en datasets die daadwerkelijk in V26e zitten

De runtime-audit noemt E5_specR4, FPNet TF/MLP-gemiddelde, CSI-blend 0,5, documentatiegewicht 0,15 en M1-gewicht 0,28. De vijf E5-termen hebben gewichten **0,40 PROD / 0,20 E_bal / 0,15 E_spec / 0,10 R4_bal / 0,15 R4_spec** op gestandaardiseerde scores. Deze getallen beschrijven het recept; ze betekenen niet dat PROD 40% van de leaderboardscore verdient.

| Methode of data | Functie in V26e | Wat de gemeten bijdrage ondersteunt | Wat nog onbekend is |
|---|---|---|---|
| Officiële train.parquet | Spectrale referenties, FPNet-training en rankertraining | Onderdeel van de 0,177-basis en vrijwel alle vervolgmodellen | Geen afzonderlijke scorewaarde voor deze dataset |
| Eigen bibliotheekasset, 1,02 miljoen spectra | Directe matches en analoge spectra | V4-bundel +0,086 officieel | Verdeling bibliotheek versus trefferregel op het LB |
| Spectrale overeenkomst, entropie en analoogkenmerken | Referentiebewijs voor rangschikkers | Historisch ontwikkelbewijs; verweven met R+fp | Marginale opbrengst binnen V26e |
| COCONUT, eigen catalogus en structuurcache | Structuurkandidaten, kenmerken, metricidentiteit | Basis voor catalogus en expansie | Geen officiële COCONUT-uit-ablatie |
| Eigen NP-expansie uit COCONUT | Kandidaten buiten de bestaande catalogus | V10 versus V9: +0,021 officieel | Marginale expansiewinst na de V26e-upgrades |
| Eigen PubChem-structuurlaag | X7-massavenster, vervolgens fingerprint/prior-selectie naar maximaal 300 | V12 +0,007 en V14 +0,003 historisch | Hoeveel huidige juiste antwoorden exclusief uit deze bron komen |
| Eigen PubChem-documentatieprior | Bekendheidsprior in voorselectie en eindscore | V9 versus V7: +0,010; oudere V5-basis +0,021 | Huidige marginale waarde en interactie met M1 |
| FPNet v7, transformer plus MLP | Spectrum naar 4096 fingerprintkansen | V26e versus V26a: +0,004; eerdere v6-bundel +0,012 | Transformer- en MLP-bijdragen apart, op de actuele lijn |
| CSI-achtige fingerprintscore | Bayes/logodds naast de bestaande score | V26a versus V25c: +0,006 | Zelfstandige bijdrage in aanwezigheid van CAS9 |
| R+fp, H2b/H2e en E5/R4 | Leren welke spectrale en chemische kenmerken kandidaten rangschikken | Historisch +0,040, vervolgens ensembleovergangen +0,005 en +0,005 | Shapley- of leave-one-outbijdragen van de vijf E5-termen |
| M1 en eigen gequantiseerde NP-annotaties, LOTUS/NPAtlas-lijn | Taxonomische/NP-compatibiliteit | V22 M1-only 0,353 tegenover noBIO5 0,349: **+0,004** | Nieuwe gepaarde M1-ablatie op V26e nodig |
| M2 enzym/orthologie en M3 structuurrelaties | Afzonderlijke biologische onderzoeksmodule | BIO5 0,353 tegenover M1-only 0,353: **gezamenlijk 0,000 extra afgerond** op die V22-basis | Geen zelfstandige M2- of M3-bijdrage; niet actief in V26e |
| M4 metabool netwerk | Onderzoekskandidaat | Niet geïmplementeerd volgens registry | Geen gemeten bijdrage |
| M5 cross-scale mappings | Onderzoekskandidaat | Negatieve controle gefaald; uit de productielijn verwijderd | Geen positieve bijdrageclaim |
| RDKit 2026.03.3, stereo/tautomeer-identiteit en deduplicatie | Geldige unieke chemische antwoorden | Noodzakelijke correctheid, uitvoer gevalideerd | Geen apart geclaimde MRR-opbrengst |

V26e verwerkt in de lokale commit-uitvoer 400 moleculen, zonder degradatie, in **12.221 seconden = 3,39 uur**. De audit telt 2.764.724 expansieproducten, mediaan 245 expansie- en 289,5 PubChem-kandidaten per molecuul, en 724.680 sleutels in de documentatieprior. Dit zijn uitvoeringsaantallen; geen aantallen juiste identificaties en geen runtimegarantie voor de verborgen finale.

Bronnen: V26e-runtime-audit, bronbeleid tijdens de run, M1–M5-registratie, assetregister. Een bron in het register is niet noodzakelijk een actief inferentiekanaal; de runtimeconfiguratie beslist.

## Wat de recente experimenten aan de attributie toevoegen

| Kandidaat | Officieel publiek | Vergelijking | Betekenis voor de finale |
|---|---:|---:|---|
| V26i NPX/APRIOR/MASS | **0,381** | 0,000 versus V26e | Geen aangetoonde winst; niet toevoegen om het aantal modules |
| V26f Pad57 TriModal | 0,367 | −0,014 versus V26e | Afwijzen als huidige vervanging |
| V26g Pad57 in X7-selectie | 0,372 | −0,009 versus V26e | Gewijzigde shortlist draagt de ontwikkelwinst niet over |
| V27e testnetwerk | 0,378 | −0,003 versus V26e | Huidige netwerkvariant afwijzen |
| V27c testnetwerk op V26a | 0,376 | −0,001 versus V26a | Zelfde richting; andere basis |
| V26c andere fingerprintblend | 0,377 | −0,004 versus V26e | Geen betere finale op deze meting |
| V26d v8 binnen V26c-lijn | 0,370 | −0,007 versus V26c | Groter/nieuwer checkpoint helpt niet automatisch |
| V27f herfitte E5/M1-gewichten | **0,371** | **−0,010 versus V26e** | Positieve cross-fitproxy voorspelde de officiële richting niet |
| V27g grotere R3-A2-rankers | Nog geen score in snapshot | Ontwikkelbewijs | Lopend werk; geen bewezen 0,42 |
| V29 order-transplant | 0,372 | −0,009 versus V26e; diagnostisch | Geen verbetering; de notebook heeft nu een officiële score |
| V26K outputselectie | Geen score | Formatfout op verborgen rerun volgens AUDIT | Voorgerekende querylijsten zijn geen uitvoerbare finale |

De eigen readback van de opgeslagen detailbestanden geeft voor V26i **400/400 andere volgordes**, **0/400 andere rang-1-keuzes** en **0/400 andere sets van 25 sleutels** tegenover V26e. Dit is een echte herordening met dezelfde kandidaten, geen byte-identieke herinzending en geen onafhankelijke replicatie van dezelfde voorspellingen. De afgeronde MRR blijft gelijk.

V27f verandert tegenover V26e 399 lijsten, 9 rang-1-keuzes en 306 sets van 25. Hoewel de upstream kandidatenpools gelijk bedoeld waren, is de uiteindelijke top-25-selectie dus wel veranderd. Zijn snellere uitvoering en zijn scorewijziging moeten afzonderlijk worden beoordeeld.

R3-A2 plus N2 levert op FRESHDEV tegenover N2 **+0,02728** (90%-interval +0,01669 tot +0,03833), maar klasse 2 verliest **0,03787**. De oude V27g-verwachting rond 0,42 gebruikte bovendien de nog niet gescoorde V27f-lijn. Na V27f = 0,371 is zo'n verwachting niet bevestigd. Zelfs 0,371 + 0,9 × 0,02728 = **0,39555** is slechts een rekenillustratie met een nu twijfelachtige overdrachtsfactor, geen nieuwe voorspelling of wijziging van de oude preregistratie.

V30-fragmentmotieven en plaatslokalisatie zijn al onderzocht: A geeft FRESHDEV −0,0158, B ongeveer −0,0007, A+B −0,0082. V31-routers en herfit A–D haalden hun ontwikkelgate evenmin. Deze voorstellen opnieuw als ongeteste kansen presenteren zou eerdere negatieve resultaten negeren.

Bronnen: live scoresnapshot van 22:34 UTC; A2-metingen, V30, V31, AUDIT. De latere diagnostische V31D-opdracht en build in de preregistratie zijn geen geslaagde ontwikkelgate.

## CAS9 is beschikbaar als kandidaat voordat de lange training afloopt

De live node2-controle om 21:18 UTC vond de lange CAS9-worker actief. De laatste volledige logregel is **epoch 39/80**, dev_sel 0,70602; het bestand `cas9_best_partial.json` noemt **epoch 29 met dev_sel MRR 0,7207698581**. Het laatste epoch is dus niet het beste checkpoint. Dit zijn trainingsselectiemetingen, geen onafhankelijke generalisatie- of wedstrijdscores. Checkpointbestanden zijn niet geladen of gekopieerd en geen training is onderbroken.

Het eerdere 30M/8-epochmodel heeft in het dossier een blinde TriModal-winst van ongeveer +0,0125 en +0,0165 op de nieuwe-scaffoldsubgroep. Op PubChem-pools geeft z(v7) + z(CAS9) ongeveer +0,020 op FRESHDEV en NP-DEV, met ondergrenzen rond +0,002. Dit is de vierde getoetste variant op dezelfde sets; het bewijs is verkennend. FRESHDEV bevat 0% timsTOF en NP-DEV ongeveer 0,3%. BLIND-timsTOF is een andere chemische verdeling en heeft evenmin bewezen leaderboardoverdracht.

**Pariteit gaat vóór modelselectie.** De CPU-attention-fastpath behandelde de float attention-bias verkeerd. Het dossier rapporteert herstel door `torch.backends.mha.set_fastpath_enabled(False)`, met K1-Spearman 0,99997 tegen de trainingsroute. De negatieve V28-toetsen via het oude CPU-pad zijn daarom ongeldig voor CAS9. Pad57 gebruikt een andere maskersoort en zijn officiële verliezen blijven geldig.

Bronnen: CAS9-roadmap, pooltoetsen en controles, AUDIT onder de CPU-fastpathcorrectie. Het aanvullende live statusbestand bewaart de controle van vandaag.

## Nieuwe kandidaten en concrete uitwerking

Onderstaande kandidaten zijn onderzoeksontwerpen, geen geïmplementeerde of gevalideerde modellen. Waar een idee al in de roadmap staat, gaat het om een gerichte vervolgstap daarop. Nieuwe labels C1–C6 zijn lokale onderzoeksnamen; er worden geen bestaande V-nummers hergebruikt.

### C1 CAS9 als residu op het volledige productiepad

Gebruik eerst het 8-epochcheckpoint en later het vooraf gekozen beste lange checkpoint. Houd V26e-kandidaten en voorselectie vast. Voeg CAS9-bi, JEPA, rang, verschil met v7 en ontbrekende-score-indicatoren als kenmerken toe. Leer uitsluitend op trainingsfolds een kleine correctie op de V26e-score; een ontbrekend signaal geeft nul correctie. Breek ties met de oude score. Vergelijk met de al onderzochte lineaire z(v7)+z(CAS9)-arm om opnieuw falen van de LambdaRank-integratie zichtbaar te maken.

De relevante nieuwe toets is niet nog een pool-MRR, maar dezelfde modellen op **productiegetrouwe, query-afgeleide massa/adductselectie en dezelfde kandidaatpanelen**. Pas daarna komt een afzonderlijke generatiearm waarin CAS9 ook kandidaten toelaat. Zo wordt een winst door herordening gescheiden van poolverdringing.

Data: eigen train, eigen PubChem en COCONUT; bestaande uitsluitingslijsten plus een nog ongeopende bevestigingsfold. Controles: CPU/GPU-pariteit, verwisseld spectrum binnen massa/adductstratum, metadata-only, en CAS9 uit. Deliverable: per-query rangdelta, correctie, truth-in-pool en runtime. Raming voor uitvoering: 1–2 werkdagen na beschikbaarheid van passende panelen; geen nieuwe lange training nodig voor de eerste toets.

### C2 Rangschikker die klasse 2 beschermt tijdens training

V31 probeerde achteraf te kiezen tussen twee rankers; dat gaf geen winst. C2 verandert het **trainingsdoel**: train een kleine pairwise correctie op fouten tussen dezelfde-formule-isomeren, met de V26e-score als vaste basis. Penaliseer omkeren van sterke correcte referentievoorspellingen op trainingsfolds en kies hyperparameters onder een expliciete grens voor verlies per klasse/instrumentbron. Tijdens inferentie worden geen ware klasse-etiketten gebruikt.

Voer twee broncontroles uit: (a) catalogus-/documentatiekenmerken normaal en (b) dezelfde voorbeelden met gemaskeerde of chemisch gematcht verwisselde bronkenmerken. Eis dat nieuwe spectrale kenmerken aantoonbaar bijdragen naast alleen populariteit. Dit operationaliseert de oudere catalogusblinde ideeën in een beperkt residu, met een meetbare schadegrens.

Data: productiegetrouwe R3TRAIN-panelen en harde PubChem-isomeren, zonder evaluatie-identiteiten of hun canonieke aliases. Primaire vergelijking: C2 tegen V26e op vaste pools. Secundair: dezelfde correctie met C1 aan. Kostenraming: 1–2 werkdagen CPU-featurebouw en korte GPU-inferentie.

### C3 Overeenstemming tussen onafhankelijke spectra van dezelfde molecule

Maak per kandidaat een robuuste combinatie van bewijs uit verschillende adducten, collision energies en polariteiten. Bijna identieke herhaalspectra tellen samen als één bron. Kenmerken zijn bijvoorbeeld de gewogen mediaan, het minimum bij betrouwbare spectra en het verschil tussen de beste en zwakste ondersteunde spectrumscore. Een kandidaat die maar op één ruisachtig spectrum goed scoort krijgt zo een andere beoordeling dan een kandidaat met consistente steun.

Dit is een gerichte uitbreiding op bestaande multi-view-ideeën, geen testnetwerk tussen verschillende onbekende moleculen. Houd CAS9 en de bestaande fingerprintmodellen eerst bevroren; leer alleen aggregatie/correctie. Vergelijk met bestaand gemiddelde, maximum en het huidige productiegewicht. Rapportage per aantal onafhankelijke spectra voorkomt dat een effect op multi-spectrumqueries wordt veralgemeniseerd naar singletons.

Data: eigen train met identity-disjoint querygroepen en instrumentstrata. Negatieve controle: verwissel het tweede spectrum met een andere massa/adductgematchte identiteit. Raming: 1 werkdag voor een vaste-pooltoets.

### C4 Selectie met vaste bronquota en behoud van dekking

Gebruik een vast totaalbudget K voor de unie van v7/CSI, CAS9, analoogsteun en NP-generatie. Reserveer vooraf op trainingsfolds gekozen plaatsen per kanaal; dedupliceer daarna op de projectmetric. Een nieuw model mag de oude dekking niet ongemerkt wegdrukken. Vergelijk drie armen: V26e-selectie, alleen herschikken van de bestaande pool en quota-unie met dezelfde totale K.

Dit adresseert de verliezen van V26g en het L350-verdunningsprobleem. De kandidaat is de **selectiepolicy met vaste budgetten**, niet simpelweg meer structuren. Beslis op Recall@K én uiteindelijke MRR. Registreer voor elke verloren waarheid in welke filterstap ze verdwijnt. Alleen bij een positieve eindmeting door naar de finale.

Data: eigen PubChem, COCONUT en bestaande generatieproducten. Kies quota uitsluitend op trainings-OOF; geen keuze op de 400 voorbeeldqueries. Raming: 1–2 werkdagen; afhankelijk van C1-scores.

### C5 Instrument en ruis kalibreren met een beperkte adapter

De bestaande NOISE-1/TIMSDEV-voorstellen zijn nog geen bewijs voor een vaste 1%-filter. Gebruik daarom twee vooraf vastgelegde armen: bestaande invoer en een op trainingsspectra gekalibreerde signaalweging die zwakke pieken geleidelijk afzwakt. Houd naast de gefilterde weergave altijd het ruwe kanaal beschikbaar. Eventueel alleen een kleine CAS9-inputadapter of laatste blokken trainen; geen nieuwe grote transformer.

Toets op de kruising van **NP-chemie en werkelijk timsTOF**, aangevuld met andere Bruker-instrumenten als apart stratum. Bruker-maXis of Orbitrap-MS2 is geen timsTOF-equivalent. Voorkom dubbele identiteit over libraries. De pilot mag alleen beginnen nadat voldoende ongebruikte identiteiten op die kruising zijn vastgesteld; anders blijft dit een instrumentproef met beperkte interpretatie.

Data: toegestane GNPS-standaardbibliotheken en eigen competitie-train. MULTIPLEX-labels blijven apart door hun mogelijke isomeerambiguïteit. Raming: 1 dag broninventarisatie plus 1–2 dagen voor adapter en replay.

### C6 Externe data selecteren op nieuwe informatie

Voeg geen gehele compilatie toe. Maak per primaire bron een manifest met geldige metricidentiteiten, nieuwe structuren/scaffolds, instrument, adduct, energie, licentie, annotatiekwaliteit en overlap met alle evaluatiefolds. Test afzonderlijk (a) extra referenties, (b) extra training en (c) extra structuren. Rapporteer hoeveel nieuwe identiteiten elk spoor werkelijk bereikt.

Prioriteit: MassBank-standaarden, GNPS zonder gepropageerde annotaties en MSnLib-MS2. De [MSnLib-publicatie](https://www.nature.com/articles/s41592-025-02813-0) beschrijft meer dan twee miljoen MSn-spectra van 30.008 moleculen; alleen de geschikte MS2-subset gaat het referentiekanaal in. [MassSpecGym](https://github.com/pluskal-lab/MassSpecGym) biedt kandidaten en structurele splits voor harde negatieven en onafhankelijke evaluatie; voeg niet ongemerkt de eigen evaluatie-identiteiten aan de training toe.

LOTUS/NPAtlas zijn structuurbronnen, geen gemeten spectra. Synthetische spectra vormen een aparte, lager gewogen trainingsarm en tellen niet als nieuwe experimentele identificaties. GeMS krijgt geen prioriteit zolang de kleinere, direct toetsbare ingrepen niet werken. ISDB blijft onderzoek totdat de gebruikte CFM-ID-lineage is bevestigd.

ICEBERG/GLACIER mogen uitsluitend met de exacte goedgekeurde releases en hashes worden beoordeeld. De [auteursreactie](https://github.com/coleygroup/ms-pred/issues/47) meldt dat de MassSpecGym-checkpoints geen NIST-getrainde modellen gebruiken; dat vervangt geen controle van het specifieke bestand en de licentie. Het [officiële ms-pred-project](https://github.com/coleygroup/ms-pred) onderscheidt meerdere trainingsrecepten en checkpoints. Een eerder overlaylabel met nul succesvol gescoorde kandidaten bewijst geen werking van die modellen.

Raming: 1–2 dagen voor broninventarisatie en een beperkte CPU-ablatie; langere training alleen bij positieve bronwinst.

## Hoeveel winst de kandidaten moeten leveren

Geen van C1–C6 heeft al een officiële bijdrage. De volgende rekensom is een **doelbudget**, geen voorspelling: behoud 0,381 en zoek gezamenlijk +0,020 netto, bijvoorbeeld +0,010 uit betere isomeerranking, +0,006 uit nieuwe teruggevonden waarheden en +0,004 uit robuustere aggregatie. De werkelijke totale winst moet als één combinatie worden gemeten, omdat de onderdelen dezelfde moleculen kunnen helpen of elkaar kunnen schaden.

Bij gewone MRR met N beoordeelde moleculen vraagt +0,020 om 0,020 × N extra reciproke-rangsom. Een verplaatsing van rang 2 naar 1 levert 0,5/N; ontbrekend naar rang 1 levert 1/N. Het onbekende aantal en de identiteit van de publieke scorequeries laten geen exact aantal te repareren moleculen toe. Met uitsluitend als voorbeeld N=125 zijn ongeveer vijf verbeteringen van rang 2 naar 1 nodig voor +0,020. Dit voorbeeld bepaalt geen selectiebeleid.

## Attributietoets voor de volgende ronde

Bevries eerst de V26e-notebookhash, runtimebronlijst, checkpoints, seed, fingerprintpriorvector en volledige kandidaatpanelen. Reconstructies gebruiken geen steekproef na een ongesorteerde deduplicatie: die veroorzaakte al kleine basisdrift bij V30/V31.

Voer op Kaggle CPU de volgende kleine matrix uit met bestaande panelen; CAS9-inferentie kan vooraf in de toegestane GPU-omgeving worden berekend. Lokale uitvoering blijft beperkt tot kleine bewijsbestanden.

| Groep | Armen | Doel |
|---|---|---|
| Actuele basis | Volledige V26e | Exacte replay en noemers |
| Fingerprint | TF uit, MLP uit, CSI-blend uit | Welke huidige fingerprintinformatie zelfstandig helpt |
| Priors | Eind-pop uit, M1 uit, beide uit | Pop/M1-interactie; aparte voorselectieprior-ablatie daarna |
| Bronnen | Expansie uit; PubChem uit; referentiebibliotheek uit | End-to-end bronbijdrage, inclusief poolverlies |
| Ensemble | Iedere E5-term afzonderlijk uit, met vastgelegde hernormalisatie | Lokale marginale modelwaarde |
| Nieuwe signalen | CAS9, C2, CAS9+C2 | Interactie van nieuwe spectrale score en correctie |

Vaste-poolranking en opnieuw gebouwde bronpools krijgen verschillende labels. Een leave-one-outdelta is een marginale waarde; de som daarvan hoeft niet de totaalscore te zijn. Voor de finale twee à drie actieve nieuwe componenten kan een volledige 2^k-matrix Shapley-waarden en interacties opleveren. Die waarden gelden voor het betreffende evaluatiepanel, niet voor verborgen Kaggle-labels.

Iedere run bewaart per identiteit: oorspronkelijke bron, truth-in-pool, truth-rank na selectie, truth-rank na ranking, RR@25, top-1, Recall@25, timeout/fallback en rekentijd. Vergelijk gepaard over identiteit, met herhaalde klasse/spectrumwaarnemingen binnen dezelfde bootstrapcluster. Gebruik alleen querybeschikbare precursor/adductinformatie voor selectie; de exacte massa van het antwoord is geen inferentie-invoer.

## Beslismomenten tot de finale

De bestaande projectplanning noemt codevries op 11 december. De onderstaande volgorde wijzigt geen al vastgelegde preregistratie en neemt geen eigenaarschap van lopende runs over.

| Moment | Concrete uitkomst | Beslissing |
|---|---|---|
| 1–2 december | Basisreplay, bronbijdragen, CPU-pariteit CAS9 en manifest van ongebruikte bevestigingsidentiteiten | Alleen reproduceerbare kandidaten verder |
| 3–5 december | C1/C2 en beperkte C3/C6-ablatie | Hoogstens twee nieuwe mechanismen selecteren |
| 6–8 december | Geselecteerde combinatie op één vooraf vergrendelde bevestigingsfold; C4 alleen indien dekking knelpunt is | Stop bij klasseverlies of ontbreken van nettowinst |
| 9–10 december | Volledige Kaggle-herberekening en officiële probes volgens bestaande releaseafspraken | Bewezen referentie vergelijken met hoogstens één nieuwe finale |
| 11 december | Code, data, hashes en fallbackgedrag bevroren | Geen onbevestigde laatste toevoegingen |

Voorgestelde nieuwe doorgangsregel: productiegetrouwe end-to-endwinst minimaal +0,004 met gepaarde lo90 > 0, geen klasse meer dan 0,005 achteruit en aparte instrumentrapportage; daarna eenmaal bevestigen op nog ongeopende identiteiten. Dit is een nieuwe ontwerpregel en versoepelt geen bestaande gate. Als de data die grens niet ondersteunt, rapporteer de uitkomst als verkennend.

Een finalist rekent opnieuw op willekeurige nieuwe molecule-ID's, heeft alle invoerbronnen geregistreerd, houdt CPU/GPU-pariteit en blijft zonder gedegradeerde queries binnen het gemeten tijdsbudget. De Antigravity-versnellingsprojecties zijn daarvoor inspiratie; hun geprojecteerde 4,6–7,8× versnelling is geen gemeten finale-runtime. F1a heeft een afzonderlijke byte-pariteitstoets en kan onafhankelijk van de mislukte V27f-gewichten waarde houden.

## Herkomst van de gezamenlijke analyse

De inhoud is vergeleken met recente Claude-chatberichten en de gedeelde AUDIT, Antigravity's bewaarde runtimeonderzoek, de Z.ai/GLM-chat in de read-only ZCode-index en Codex' projectdossiers. Chatclaims zijn waar mogelijk gekoppeld aan runtime-audits, versiehashes en officiële scoreontvangsten. Er zijn geen berichten naar andere agenten verstuurd, geen trainingen gestart en geen officiële inzendingen gedaan voor deze analyse.

De bewijsindex noemt de gebruikte lokale bronnen en chatidentiteiten zonder volledige privégesprekken te kopiëren. Het onderzoek is documentatie; productiesymbolen en bestaande modellen zijn niet aangepast.


## Voorbereiding van de laatste inzending op 30 november

De reeds geclaimde Codex-kandidaat is V31D, Kaggle-notebook develuse/casmi26-v31-a2-recalibrated versie 1. De notebookhash is a8e9cfd0588c4e168e7aa46f024bb5f27485853bfa0190c909a9990751d085b6. Deze kandidaat gebruikt de live V27g-driver en herberekent de kandidaten op de werkelijke invoer. Alleen de vijf E5-gewichten worden 0,15/0,20/0,15/0,00/0,25 en M1 wordt 0,56; populariteit blijft 0,15.

De ontwikkelgate is niet gehaald: cross-fitted verschil −0,00092, 90%-interval −0,00540 tot +0,00347. Het eerder geregistreerde eigenaarsbesluit autoriseert een diagnostische proef; het vooraf geregistreerde scorevenster 0,39–0,45 is geen bevestigde verwachting. Bij de controle van 22:34 UTC draaide versie 1 nog. Een geslaagde build is geen geslaagde inferentie. Volledige versiegebonden outputcontrole, onafhankelijke review, actuele quotum- en duplicaatcontrole en een groene dry-run blijven vereist vóór een officiële inzending. De voorbereiding verandert het bevroren recept niet.


## Uitslag van V31D en voorbereiding op 1 december

De officiële uitslag van V31D (ref 59179053) is op 1 december via Kaggle gecontroleerd: **0,325**, tegenover **0,381** voor V26e. Het verlies bedraagt **0,056 punt**, of ongeveer **14,70%** relatief. De uitslag ligt buiten het vooraf geregistreerde venster 0,39–0,45. V31D wordt niet gepromoveerd. V27g is zonder inzending teruggetrokken. Zijn overeenkomstige voorbeeldlijsten zijn geen bewijs van een eigen verborgen score; het verlies kan niet exact over de A2-rangschikkers en de gewijzigde menggewichten worden verdeeld.

De volgende stap blijft C1 met V26e als vaste referentie. Een controle van de al berekende CAS9-kenmerkbestanden vond **36 van 72** verwachte panelbestanden. Vier delen, p01/p03/p04/p07, missen elk negen bestanden. Alle bestaande parenthashes kloppen. Zes bestanden hebben minder dan 99% eindige CAS9-rijscores. Dit is een voorbereidingsprobleem voor het volgende experiment; CAS9 was niet actief in V31D en verklaart zijn verlies dus niet.

De ontbrekende bestanden worden op node2 aangevuld met de bestaande, hashgecontroleerde provider en het vaste 8-epochcheckpoint. De taak draait met lage CPU-prioriteit en zonder GPU. Er worden geen modellen aangepast en geen gewichten gekozen. Ontbrekende querykenmerken mogen niet leiden tot een kleinere evaluatienoemer: de correctie blijft daar nul, zodat de V26e-basis behouden blijft. Volledige dekking, pariteit en een vastgelegd baselinepanel gaan vooraf aan de volgende kwaliteitstoets.

De lange CAS9-training liep bij de controle tot epoch 57 van 80. Het beste tussentijdse selectieresultaat komt uit epoch 57: 0,7236195516. Dit blijft een herhaald gebruikte trainingsselectiemaat. Het vervangt geen verse bevestiging en is niet optelbaar bij de leaderboardscore. De lopende training blijft ongewijzigd.

De afsluitende gegevenscontrole op 1 december vond **72 van 72** bestanden, met alle oorspronkelijke panelhashes intact. Bij **16 queries** blijven na preprocessing geen bruikbare pieken over. Zij blijven in de evaluatienoemer en behouden de basisvoorspelling. Alle 72 bestanden bevatten herhaalde query-kandidaatsleutels. De nieuwe export gebruikt daarom bronbestandhash en rijnummer als unieke koppeling, na verificatie van de oorspronkelijke rijvolgorde. Ruwe CAS9-scores blijven behouden; normalisatie en rang moeten binnen de uiteindelijke kandidaatpool opnieuw worden berekend.

Alle 1.800 query-identiteiten staan op de uitsluitingslijst van de CAS9-training. Dit bevestigt uitsluiting op de oorspronkelijke identiteitssleutels, niet automatisch op alle canonieke aliases. Ook deze complete gegevensvoorbereiding is nog geen modelvalidatie: productiepariteit, canonieke aliasuitsluiting en een ongeopend bevestigingscohort blijven vereist.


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


## Uitgevoerde isomeerproef: residuele OOF-rangschikker, 2 december

De vervolgproef is vóór uitvoering bevroren in commit 2ca69fd, bronhash
6c9c5ab9ba3cca3e250ff9b9b6e8de0b71d3f3ceb4b2415168fd0e6dc1b0fe3f.
Kaggle CPU `develuse/casmi26-isomer-residual-oof-20261202/1` is COMPLETE;
de broncel is na afloop exact teruggelezen. Dit is nieuw uitgevoerde modeltraining
en evaluatie op hergebruikte DEV, geen nieuwe onafhankelijke bevestiging.

De rangschikker leert twee residuele gewichten voor ICEBERG- en GLACIER-cosines.
De basiscoëfficiënt blijft één. Alle scores worden binnen de formulegroep met
de sample-standaardafwijking genormaliseerd; alleen structuren met dezelfde
formule kunnen plaatsen wisselen. De convex paarsgewijze logistieke verliesfunctie
heeft vast L2=0,1. Elke trainbare querygroep krijgt gelijk gewicht. Vijf folds
houden dezelfde identiteit en beide klassen samen. Elke voorspelling komt van
een model dat deze identiteit niet in de rankertraining heeft gezien. Er is
geen gewichtsrooster, hyperparameterzoektocht of selectie uit meerdere fits.

De proef omvat alle 108 exact-key non-MSG-identiteiten, 216 klassegroepen.
Waarheid die ontbreekt uit de pool blijft als nul meetellen. Non-MSG is geen
bewezen cataloguszwart cohort. Uitsluiting van canonieke aliases en onafhankelijkheid
van alle bronscoremodellen zijn niet aangetoond; OOF geldt hier voor de nieuwe
rangschikker en niet automatisch voor het gehele systeem. Klasse1 en de echte
V33a-kandidaatroute zijn niet getest.

| Arm | Klasse2 MRR@25 | Klasse3 MRR@25 |
|---|---:|---:|
| Bevroren basis | 0.503516 | 0.231510 |
| Vaste ICE 0,5 | 0.527893 | 0.234482 |
| Vaste ICE+GL elk 0,5 | 0.504107 | 0.239011 |
| Geleerd residu, OOF | 0.502975 | 0.227114 |
| Geleerd residu, geschudde signalen | 0.511993 | 0.230945 |

De vooraf gekozen primaire klasse3-delta van geleerd residu versus basis is
**−0,004397**, descriptief CI90 **[−0,013633; +0,000777]**. Klasse2 verschuift
met **−0,000541**, CI90 **[−0,010287; +0,009205]**. In klasse3 verbeteren twee
querygroepen en verslechteren er drie; één bestaande top1 gaat verloren en er
komt geen nieuwe top1 bij. Ook het contrast met de geschudde controle levert
geen overtuigend positief spectraal effect op. De interne W_COMP-verandering
is −0,002526 en W_C2 −0,001177. Dit zijn onvolledige klassegewichten, geen
geobserveerde officiële scoreveranderingen.

De tien optimalisaties convergeren met gradientnorm onder 1e-6. Beide vaste
forwardarmen reproduceren hun eerdere klasse-delta's binnen 1e-12; de basisscores
zijn gelijk aan de vorige diagnose. Alle 216 kandidaatsets en formuleposities
blijven behouden. De workerduur is 2,39 seconden, exclusief Kaggle-opstart en
gegevensmontage; er is geen nieuwe forwardinferentie gedraaid. De 10.000
bootstrapdraws trekken identiteiten met beide klassen samen, conditioneel op
de bestaande OOF-fits. Zij omvatten geen volledige hertrainingsonzekerheid of
correctie voor de secundaire contrasten.

**Besluit: deze vaste residuele variant niet promoveren.** De primaire richting
wordt niet gehaald. Geen nieuwe gewichten zoeken op deze uitslag, geen opening
van CONFIRM-200 en geen competitie-inzending. De grote oracle-ruimte bewijst
niet dat twee bestaande cosines die ruimte kunnen benutten. Dit resultaat
verwerpt de geteste rankerconfiguratie, niet elke spectrale isomeermethode.

Een inhoudelijk volgende hypothese moet nieuw onderscheidend bewijs toevoegen,
zoals energieafhankelijke fragment- of neutral-loss-residuen. Dat vraagt eerst
beschikbare piekvoorspellingen en herkomst-/aliascontrole, gevolgd door één nieuw
vooraf vastgelegde proef. De aanvullende-kandidatenarm en de 2x2-combinatie zijn
in deze run niet uitgevoerd. De bevestigingsset blijft behouden voor een kandidaat
die voorafgaande ontwikkeltoetsen wel doorstaat.

Bewijs: `reports/isomer_residual_oof_20261202/{validation.json,result/isomer_residual_oof.json}`;
protocol en uitvoerbare code in `experiments/isomer_residual_oof_20261202`.
De paperbron is aangevuld; de bestaande PDF is niet opnieuw opgebouwd.


## Voting panels en klassemetrieken — 4 december

De extra bronplannen worden als drie stemraden uitgewerkt: bibliotheekbewijs
(empirische matching en DreaMS), inverse structuurherkenning (FPNet-v7, CAS9,
JESTR) en voorwaartse fragmentatie (ICEBERG, GLACIER, FraGNNet en de gecontroleerde
FIORA-variant). Daarvóór staat een ruime kandidaatunie uit catalogi, retrieval
en generatie. Catalogusvermeldingen zijn geen extra onafhankelijke stemmen.
Varianten binnen één modelfamilie delen hun stemgewicht; live ICEBERG en de
bijbehorende atlas tellen dus niet dubbel. Ontbrekende experts onthouden zich.
De ware noveltyklasse en het public/private-lidmaatschap zijn geen routerinput.
Het integratiedoel blijft netto boven0,45, met nieuwe dekking én betere ranking.

De nieuwe stemcode is op Kaggle CPU met tien contracttests gecontroleerd.
Een vooraf bevroren, beperkte replay met alleen V26e/ICE/GL op108 hergebruikte
non-MSG-identiteiten vergelijkt een ankerraad en een forwardraad. Hij geeft
klasse2 MRR0,448908 en klasse3 MRR0,226298, tegenover0,503516 en0,231510 voor
de basis. De vaste gelijke weging wordt daarom afgewezen. Stemmen per raad is
wel beter dan drie losse modelstemmen: +0,009145 W_COMP, descriptief CI90
[+0,001981;+0,017726]. Dit is geen test van de volledige drie raden of van de
nog toe te voegen experts en geen voorspelling van een leaderboardscore.

De foutanalyse vond in alle acht klasse3-gevallen op rang26–60 de juiste formule
al op rang1:320 eerdere kandidaten met dezelfde formule tegenover één met een
andere. Geen exacte scoreties. Vijf queries hebben geen ICE/GL-logrecords; één
heeft nul ICE-signaal en geen GL-records; twee hebben niet-nulle scores. Geen
bestaande correctie herstelt deze acht tot top25. Het ontbreken uit een top60-
export bewijst niet dat de oorspronkelijke generator de waarheid niet vond:
ruwe kandidaatunie, bronselectie, top60 en top25 moeten afzonderlijk worden
getraceerd. De nieuwe stage-recallvoorbereiding en de bronactivatie-inventaris
richten zich op dat onderscheid. De waargenomen V39q-code laadt de atlas en
registreert zijn omvang, maar bevat daar nog geen atlas-scorecall of call naar
de analogengenerator. Deze observatie geldt uitsluitend voor de bekeken hash.

De eigen submissieregistratie volgt61 officiële referenties met drie klasseregels
per versie. Cijfers worden uitsluitend aan exact kernelnummer, notebookversie
en notebookhash gekoppeld. De bevroren top60-cache levert voor klasse2 de
verdeling18/5/44/41 en voor klasse3 38/8/48/14: afwezig, rang26–60, rang2–25,
rang1. Klasse1 blijft niet gemeten; de werkhypothese5/3/20/80 is apart opgeslagen
als scenario. Nieuwe versies erven geen oude cijfers. Veertien contracttests
zijn geslaagd. Een LaunchAgent actualiseert de read-only Kaggle-metadata elke
tien minuten zolang de Mac online/wakker is. Verse klassemetingen vereisen
nog steeds een gelabelde evaluatie van die exacte versie.

Volledige opzet, beperkingen en uitvoer staan in
`docs/VOTINGPANELS_EN_KLASSEMETRIEKEN_2026-12-04.md` en de bijbehorende
`reports/voting_panels_20261204`, `reports/rank_error_audit_20261202` en
`reports/submission_class_metrics`. De bron is aangevuld; PDF niet herbouwd.


## Ontwikkelmetingen voor rangschikking en kandidaatdekking — 6 december

Deze metingen toetsen drie onderdelen van het vervolgonderzoek: rangschikking
op de eerder gebruikte klassepanelen, bereikbaarheid bij ruimere
massavensters, en het spectraalsignaal in het eigen vingerafdrukmodel. Ze zijn
geen nieuwe officiële inzendingen en veranderen de historische rekening van
0,381 niet. De score per klasse op de verborgen competitie-evaluatie blijft
onbekend.

### Selectieve rangschikking op het hergebruikte klassepaneel

Een vooraf vastgelegde, vijfvoudige identiteitsgescheiden OOF-proef gebruikte
108 hergebruikte non-MSG-identiteiten per klasse. Voor klasse 1 was geen paneel
beschikbaar. De basispool bleef vast, zodat dit experiment geen moleculen buiten
de top 60 kan terughalen. De intervallen zijn gepaarde bootstrapintervallen
over identiteiten op hetzelfde ontwikkelpaneel.

| Klasse | Waarheid buiten top 60 | Recall@25 basis | MRR@25 basis | Geleerde combinatie, delta MRR@25 (90%-BI) |
|---|---:|---:|---:|---:|
| 2 | 18/108 | 85/108 | 0,50352 | +0,00255 [−0,00393; +0,01214] |
| 3 | 38/108 | 62/108 | 0,23151 | +0,00014 [−0,00058; +0,00110] |

De intervallen omvatten nul; de geleerde combinatie is daarom niet gepromoveerd.
Het steeds op rang 1 houden van de basisstructuur gaf voor klasse 2 een delta
van −0,00208 [−0,00512; −0,00005]. De evaluatie gebruikte bestaande ICE- en
GL-scores, geen nieuwe spectrale inferentie, en is geen verse bevestiging of
productiegetrouwe test. Klasse 1, canonieke-aliasuitsluiting en
scaffoldgescheiden bevestiging ontbreken. De uitvoer staat in
`reports/selective_oof_20261206/RESULTAAT.md`.

### Bereikbaarheid bij ruimere massavensters

Een aparte toets nam één eerste bruikbare spectrumweergave voor elk van 2.705
eigen DEV-identiteiten en vergeleek afgeleide neutrale massa met een eigen
referentie-universum van 91.004 identiteiten. De waarheid was bij 10 ppm binnen
de massapoel voor 2.590 identiteiten; bij 20 ppm waren dat er 2.618 en bij
50 ppm 2.626.

| Massavenster (minimum 0,003 Da) | Waarheid in de vaste massarang-60 |
|---|---:|
| 10 ppm | 2.590/2.705 (95,75%) |
| 20 ppm | 2.618/2.705 (96,78%) |
| 50 ppm | 2.626/2.705 (97,08%) |

De ruimere vensters maakten in deze eigen bibliotheek 36 extra waarheden
bereikbaar tussen 10 en 50 ppm. Dit is geen herbouw van de productiepool, geen
klasse-uitkomst en geen rangscore. Vooral op PubChem-schaal kunnen de
kandidaatdichtheid en de top-60-afkap anders uitvallen. De productiegetrouwe
bron-voor-bron dekkingstoets blijft open; zie
`reports/reachability_dev_20261206/RESULTAAT.md`.

### Echte wrong-spectrumcontrole voor de eigen FP-engine

De eigen single-FPNet uit trainingsrun v2, checkpoint stap 11.409, is getest op
3.000 deterministisch geselecteerde ontwikkelgroepen. Van die groepen waren
2.534 scorebaar met minstens twee kandidaten en de juiste identiteit in de
massapoel. Voor elk daarvan kwam de verkeerde piekenset van een andere
identiteit met hetzelfde adduct, instrument en ionisatiemodus, gekozen op de
kleinste beschikbare massa-afstand. Querymetadata, kandidaatpool en scorefunctie
bleven gelijk; de aparte nul-piekencontrole behield eveneens de querymetadata.

| Voorspelling | Groepen | Top-1 | MRR | Gemiddelde kans-top-1 |
|---|---:|---:|---:|---:|
| Echt queryspectrum | 2.534 | 49,37% | 0,6559 | 15,78% |
| Werkelijk spectrum van andere identiteit | 2.534 | 14,56% | 0,3740 | 15,78% |
| Nul pieken, querymetadata behouden | 2.534 | 17,36% | 0,3691 | 15,78% |

Het verschil in top-1 tussen het echte spectrum en de verkeerde spectrumcontrole
was +34,81 procentpunt (paired identiteitsbootstrap-90%-BI [+32,72; +36,97]);
tegenover nul pieken was het +32,00 procentpunt ([+29,82; +34,37]). Dit is
sterk bewijs dat de eigen FP-engine op deze ontwikkelpool spectraalsignaal
gebruikt bovenop de gematchte meetmetadata. Het is geen bewijs voor een
leaderboardwinst: de bibliotheek is de eigen trainingsreferentie, het paneel is
niet per CASMI-klasse uitgesplitst en voor de donor is geen maximale
massaverschilgrens opgelegd. De checkpointstatus blijft
`TRAINED_UNPROMOTED`. Zie
`reports/matched_spectrum_control_20261206/RESULTAAT.md`.

### Besluit voor de volgende experimenten

De eigen FP-engine haalt spectraalsignaal uit de pieken, maar de geteste
residuele OOF-combinatie liet op het hergebruikte klassepaneel geen zekere
MRR-winst zien. Het gemeten massavenster effect is klein en beperkt tot de
eigen referentie-universum. Daarom ondersteunen deze resultaten nog geen claim
dat de inzending boven 0,40 komt. De eerstvolgende kwaliteitstoets moet de
productiekandidaatgenerator per bron volgen, top-60-verlies scheiden van
top-25-ranking en identiteiten buiten elke trainingsbron houden. Pas na die
dekkingstoets hoort een stem- of rankermodel op een nieuwe, vooraf vastgelegde
klasse- en scaffoldgescheiden DEV-set te worden beoordeeld.
