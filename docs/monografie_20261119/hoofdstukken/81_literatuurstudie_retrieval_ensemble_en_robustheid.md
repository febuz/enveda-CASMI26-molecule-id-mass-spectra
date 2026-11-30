# Literatuurstudie over retrieval, rangschikking en robuuste modelselectie

## Vraagstelling en afbakening

Deze literatuurstudie plaatst de CASMI 2026-aanpak naast drie relevante kennisvelden: tandem-massaspectrometrie en molecuulidentificatie, retrieval en leren om kandidaten te rangschikken, en empirische methoden voor robuuste wedstrijdmodellen. De bijbehorende inventaris van openbare Kaggle-write-ups staat in hoofdstuk 82, het addendum over het spelersveld. Dat addendum beschrijft welke technieken deelnemers publiekelijk rapporteren. Dit hoofdstuk toetst welke van die technieken aansluiten op bestaande theorie en literatuur, en welke slechts als hypothesen voor ons experiment dienen.

De onderzoeksvraag is niet of één modelklasse universeel het beste is. Zij luidt welke informatiebron de rangorde van kandidaatstructuren verbetert wanneer een spectrum, precursor-ion en kandidaatverzameling gegeven zijn, en hoe die verbetering buiten de gekozen ontwikkelset standhoudt. De relevante uitkomsten zijn MRR@25, top-1-accuratesse, recall@25, klassegebonden prestaties, gevoeligheid voor spectrumperturbaties en, waar probabilistische vingerafdrukken beschikbaar zijn, RMSE of Brier-score. Deze maten zijn niet onderling uitwisselbaar.

## Tandem-MS als inverse probleem

Bij MS/MS wordt een geselecteerd precursor-ion onder bepaalde botsingscondities gefragmenteerd. De waargenomen pieken zijn een gedeeltelijke projectie van structuur, ionisatievorm, adduct, energieoverdracht, instrumentrespons en meetruis. Het inverse probleem is daardoor niet één-op-één: verschillende structuren kunnen vergelijkbare fragmenten opleveren, terwijl één structuur bij verschillende energieën uiteenlopende spectra kan geven. MassSpecGym formaliseert dit onderscheid tussen identificatie, retrieval en de-novo-voorspelling en biedt een benchmark om kandidaten uit spectra te rangschikken. De benchmark ondersteunt een belangrijke ontwerpkeuze: retrieval en structurele generatie moeten apart worden beoordeeld, omdat een correcte structuur buiten de kandidaatcatalogus niet door een zuivere rangschikker kan worden hersteld.

De bestaande CASMI-pijplijn is daarom een cascade. Eerst worden kandidaten verkregen uit bekende structuren, spectrale bibliotheken en expliciete uitbreidingslagen. Daarna worden ongeldige of dubbele identiteiten verwijderd en worden kandidaten gerangschikt met massa-, fragment-, formule- en fingerprintinformatie. Deze volgorde voorkomt dat een hoge rangschikkingsscore ten onrechte wordt geïnterpreteerd als goede dekking. De kandidaat-recall begrenst de maximaal haalbare MRR: als de ware identiteit ontbreekt, kan de eerste correcte kandidaat geen positie krijgen.

Pollmann et al. bespreken in *MassSpecGym in the Wild* evaluatieproblemen zoals blootstelling tussen train en test, onbedoelde shortcuts en verschillen tussen benchmarkopzet en werkelijk gebruik. Dit maakt identiteitssplitsing op molecuulniveau en expliciete blootstellingsregistratie noodzakelijk. Een willekeurige spectra-split kan dezelfde structuur in training en validatie laten terugkomen en generalisatie overschatten. Voor CASMI hoort een evaluatie daarom ten minste de identiteit, scaffold, databron en waar mogelijk instrument- of acquisitiecampagne te groeperen.

## Retrieval als herkenningskanaal

Een bibliotheekhit levert directe empirische evidentie: een spectrum van dezelfde stof kan een kandidaat sterker ondersteunen dan een generiek molecuulmodel. Similarity-searchmethoden vergelijken piekposities en intensiteiten, vaak met cosine-achtige of entropy-gebaseerde maten. Hun prestaties hangen af van instrument, collision energy, precursoradduct, resolutie en piekcuratie. Dezelfde nominale piekoverlap kan ontstaan door contaminatie of door pieken boven de precursor, daarom moeten de pre-processingstappen consistent zijn tussen query en referentie.

DreaMS laat zien hoe zelf-supervised representaties uit grote aantallen tandem-MS-spectra kunnen worden geleerd en vervolgens voor retrieval of downstreamtaken kunnen worden gebruikt. De representatie kan spectra met gedeeltelijk verschillende fragmentpatronen dichter bij elkaar brengen dan exacte piekoverlap. Dezelfde schaal introduceert echter een blootstellingsvraag. Als pretraining spectra of structuren bevat die overlappen met benchmarkidentiteiten, moet dit worden gedocumenteerd. Retrievalkwaliteit op bekende verbindingen is geen bewijs van de-novo-identificatie op ongeziene chemische ruimte.

Voor het huidige project is het meest verdedigbare gebruik van een embeddingmodel kandidaatselectie of een onafhankelijke scorekolom. Het moet afzonderlijk worden getest naast de bestaande rangschikker en met exacte kandidaatrecall worden gerapporteerd. Een embedding die sterk correleert met de huidige score voegt mogelijk geen nieuwe informatie toe. De test die daarop volgt meet dus niet alleen marginale MRR, maar ook de foutcorrelatie per klasse en per scaffold.

## Gerichte rangschikking en leren om te rangschikken

De metriek MRR@25 kent een rangafhankelijke opbrengst. Een verschuiving van rang 2 naar 1 levert meer op dan een verschuiving van rang 25 naar 24. Dit maakt pairwise- of listwise-rankingverlies vaak geschikter dan gewone classificatie als het operationele doel kandidaatvolgorde is. Een model kan daarbij features gebruiken die alleen betekenis krijgen binnen een querygroep, zoals de massa-afwijking van kandidaten ten opzichte van dezelfde precursor, fragmentmatches, formulecompatibiliteit en kandidaatbron.

Gradient-boosted decision trees en LambdaMART zijn aantrekkelijk voor dergelijke tabulaire rangschikking omdat zij niet-lineaire interacties tussen features modelleren, ontbrekende waarden aankunnen en snel te valideren zijn. Hun voordeel is geen garantie op externe winst. Querygroepering moet kloppen, alle kandidaten van een query moeten in dezelfde fold blijven en de validatiemetriek moet overeenkomen met de wedstrijdscore. Hyperparameterselectie op een klein of herhaald gebruikt holdout-paneel kan de ranking naar de ontwikkelset trekken.

De addendum-write-ups laten zien dat meerdere succesvolle Kaggle-teams retrievalkanalen combineren met een supervised rangschikker of een zware blend. Een zichtbaar patroon is niet automatisch overdraagbaar. De publieke scores, datasetgrootte, validatievorm en taakstructuur van bijvoorbeeld eiwitfunctievoorspelling verschillen van molecuulidentificatie uit spectra. De overdraagbare les betreft de architectuur, zoals meerdere kandidaatbronnen, een querybewuste rangschikker en out-of-fold stackfeatures. De concrete gewichten of modelkeuzes moeten opnieuw op CASMI-identiteitssplitsingen worden geschat.

## Ensembles en diversiteit van fouten

Ensembletheorie verklaart waarom meerdere voorspellers kunnen helpen, mits hun fouten voldoende uiteenlopen. Voor een gewogen gemiddelde van regressievoorspellingen kan de fout worden ontleed in gemiddelde componentfout minus een diversiteitsterm. Voor identieke variantie en paarsgewijze correlatie \(\rho\) geldt voor het gemiddelde van \(M\) modellen:

$$
\operatorname{Var}(\bar f)=\sigma^2\left(\rho+\frac{1-\rho}{M}\right).
$$

Wanneer \(\rho\) dicht bij één ligt, reduceert meer van hetzelfde model vooral niet de variantie. Bij molecuulidentificatie zijn daarom verschillende bewijskanalen interessant: spectrumoverlap, learned spectral embedding, onafhankelijke literatuur- of populatieprior, formulebeperking en structurele kandidaatuitbreiding. Verschillende neurale architecturen die dezelfde trainingsspectra en labels gebruiken kunnen juist sterk gecorreleerde fouten maken.

Een bruikbaar ensembleprotocol meet per kanaal eerst standalonekwaliteit, vervolgens paarsgewijze foutcorrelatie en ten slotte gepaarde marginale bijdrage. De testset blijft buiten deze keuze. Gewichten worden op out-of-fold voorspellingen bepaald, bij voorkeur met regularisatie en een eenvoudige baseline. Een nieuwe bron wordt alleen behouden wanneer zij op een vooraf afgebakend validatiepaneel verbetering laat zien zonder substantiële klasse- of robuustheidsverliezen.

Krogh en Vedelsby formuleren deze ambiguïteitsdecompositie voor neurale ensembles. De kern geldt breder als intuïtie voor voorspellers, maar de exacte formule hangt af van verliesfunctie en aggregatie. Bij MRR is er geen eenvoudige variantiedecompositie die rechtstreeks de scorewinst garandeert. Daarom moet de ensemblehypothese in dit werk empirisch worden getoetst op de werkelijke rankingmetriek.

## Kennisoverdracht tussen domeinen

De write-ups uit CAFA en andere Kaggle-wedstrijden bevatten ideeën over multi-source kNN, grafische modellen, embeddings, supervised stacking, distillatie, sequentiële netwerken en modelensembles. De overdracht naar spectra vraagt een expliciete vertaalslag. Eiwitsequentie- of RNA-structuurfeatures zijn geen massaspectrale features. Wat wel overdraagbaar kan zijn, is het principe om complementaire bronnen gescheiden te houden, informatie per bron te meten, en de uiteindelijke combinatie op out-of-fold data te leren.

De combinatie van retrieval en rangschikking verdient bijzondere aandacht. Retrieval zorgt voor recall van plausibele kandidaten, waarna de rangschikker precieze maar heterogene signalen integreert. Dit is een tweestapsarchitectuur met bekende analogen in informatiezoeken en recommendation systems. Een candidate generator moet snel en ruim genoeg zijn; de ranker kan vervolgens duurder zijn. Als de generator kandidaten weglaat, kan zelfs een perfecte ranker de fout niet herstellen. Daarom rapporteren we recall@K vóór ranking en MRR na ranking.

Kandidaatuitbreiding via brede chemische catalogi heeft een afzonderlijk risico. Een grotere catalogus verbetert alleen de herkenning als de ware structuur vaker wordt teruggevonden en de rangschikker nieuwe false positives voldoende laag houdt. Een massa-window dat honderdduizenden structuren toevoegt kan de ruwe coverage verbeteren maar ranking verslechteren. De vooraf vastgelegde uitbreidingstesten meten daarom nieuwe identiteiten, verlies van bestaande treffers, kandidaatvolume en de verandering in ranking onder dezelfde frozen ranker.

Voor modelkennis binnen het spectrumdomein zelf geeft de literatuur van 2022–2026 twee concrete aanwijzingen:
- **Eerst de kop trainen, daarna voorzichtig het geheel** (LP-FT, Kumar e.a. 2022), en alleen de laatste blokken ontdooien. Beide beschermen voorgetrainde kenmerken bij een verschuiving.
- **Gewichten middelen** (WiSE-FT en model soups, Wortsman e.a. 2022) maakt modellen robuuster.

De zwakke kant is even belangrijk: een gating- of stackingmodel dat op het ene domein is getraind, kan op het andere verliezen. In dit project scoorde een LambdaRank-rangschikker die op BLIND was getraind, op de NP-sets 0,02 tot 0,03 onder de eenvoudige basisscore, terwijl één geleerd gewicht wel overdroeg. Hoofdstuk 123, §2.4 en §5.2 werken dit uit.

## Validatie, onzekerheid en klasseverschuiving

Een public leaderboard is een steekproef en kan bij herhaald indienen als impliciete validatieset worden gebruikt. Wanneer teams veel varianten proberen en de hoogste publieke score selecteren, stijgt de verwachte maximumscore door toeval. Dit is het winner's curse-effect. Het mechanisme is algemeen bekend in statistiek en machine learning. De omvang ervan hangt af van het aantal adaptieve pogingen, de variantie van de leaderboard-schatting en de correlatie tussen varianten. Een exact getal voor deze competitie moet uit onafhankelijke aannames en data worden geschat; een theoretische relatie is geen bewijs dat specifieke teams overfitten.

Voor CASMI worden leaderboardresultaten daarom behandeld als externe, beperkte feedback. Elke inzending hoort een vooraf beschreven hypothese, verwachte scoreband en beslisregel te hebben. De uiteindelijke methodekeuze gebruikt niet alleen publieke MRR maar ook externe validatie, top-1, recall@25, robuustheid en klasseprestaties. Een kandidaat die op DEV wint maar op het publieke bord sterk daalt, wordt als mogelijk domeinverschuivingssignaal gerapporteerd en niet via nieuwe parameterzoektocht gerepareerd op dezelfde test.

Gepaarde bootstrap-intervallen over molecuulidentiteiten zijn bruikbaar om onzekerheid van scoreverschillen te beoordelen, mits de steekproefeenheid passend is. Als dezelfde chemische scaffold meerdere moleculen levert, scaffold-cluster bootstrap geeft conservatievere onzekerheid. Repeated splits en een onaangeroerd confirmatiepaneel kunnen selectieoptimisme verder beperken. Voor kleine testgroottes kunnen verschillen van enkele duizendsten statistisch onbeslist blijven.

Robuustheid vergt ook inputstress. Relevante variaties zijn piekdropout, lichte massashift, intensity scaling, verwijdering van lage intensiteitspieken, alternatieve energiecombinaties en onzekere adductlabels. Een model dat onder zulke plausibele variaties instort is moeilijk betrouwbaar te gebruiken, zelfs als de gemiddelden op een schoon DEV-paneel stijgen. Iedere stressconditie krijgt daarom haar eigen noemer en gepaarde vergelijking.

## Kwantificering en kalibratie

MRR@25 en top-1 zijn primaire rangschikkingsmaten. Recall@25 maakt zichtbaar of het systeem de correcte structuur überhaupt in de lijst heeft opgenomen. Een fingerprint-RMSE of Brier-score beoordeelt probabilistische substructuurvoorspellingen en blijft een afzonderlijke maat. Een rank-only wijziging die fingerprintvoorspellingen ongemoeid laat, heeft geen direct gemeten RMSE-winst; de RMSE mag dan niet als verbeterd worden gepresenteerd.

Wanneer het model een waarschijnlijkheidsverdeling levert, moet kalibratie worden beoordeeld met reliability plots, Brier-score en eventueel log-loss, uitgesplitst per klasse. Een hoge discriminatie-AUC betekent niet automatisch goede kanskalibratie. Voor routekeuze kan onzekerheid leiden tot abstentie of een terugval naar een conservatieve retrievalscore. Dat vereist aparte evaluatie van coverage versus risk.

## Synthese van de literatuur en de openbare write-ups

De literatuur en write-ups ondersteunen drie werkhypothesen. Ten eerste is een cascade van kandidaatgeneratie en rangschikking methodologisch passend voor een open identificatietaak. Ten tweede voegen ensembles vooral waarde toe wanneer bronnen complementaire fouten maken. Ten derde zijn identiteitsbewuste validatie, bronregistratie en onafhankelijke bevestiging noodzakelijk om leaderboardselectie en datalekken te beheersen.

De literatuur ondersteunt geen claim dat een bepaald aantal modellen, een quantumcomponent, een brede catalogus of een Kaggle-topteamrecept automatisch de CASMI-score verhoogt. Zulke ideeën worden als hypotheses geformuleerd, met een vooraf bepaalde evaluatie en negatieve uitkomsten die worden behouden in de rapportage. Het spelersveld-addendum scheidt waargenomen openbare methoden van interpretaties en van methoden die we zelf hebben uitgevoerd. Deze scheiding maakt het mogelijk nieuwe inzichten toe te voegen zonder de bewijskracht van onze eigen metingen te overschatten.

## Bronnen

- Bushuiev, R. et al. (2024). *MassSpecGym: A Benchmark for the Discovery and Identification of Molecules*. NeurIPS 2024 Datasets and Benchmarks Track. https://proceedings.neurips.cc/paper_files/paper/2024/hash/c6c31413d5c53b7d1c343c1498734b0f-Abstract-Datasets_and_Benchmarks_Track.html
- Pollmann, J. et al. (2026). *MassSpecGym in the Wild: Uncovering and Correcting Evaluation Pitfalls in AI-Driven Molecule Discovery*. arXiv:2606.19624. https://arxiv.org/abs/2606.19624
- DreaMS Consortium (2026). *Self-supervised learning of molecular representations from millions of tandem mass spectra using DreaMS*. Nature Biotechnology 44, 630–640. https://doi.org/10.1038/s41587-025-02663-3
- Krogh, A. & Vedelsby, J. (1995). Neural network ensembles, cross validation, and active learning. *Advances in Neural Information Processing Systems* 7, 231–238.
- Kuhn, H. W. (1955). The Hungarian method for the assignment problem. *Naval Research Logistics Quarterly* 2, 83–97.
- Gumbel, E. J. (1958). *Statistics of Extremes*. Columbia University Press.
- Zie hoofdstuk 82 voor de geïnventariseerde openbare Kaggle-write-ups en hun verificatiestatus.
