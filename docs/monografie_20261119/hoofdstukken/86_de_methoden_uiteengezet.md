# De methoden uiteengezet: acht families van het CASMI-veld

In de 2.046 openbare notebooks van CASMI 2026 komen 43 methodecomponenten voor (hoofdstuk 87). Dit hoofdstuk ordent ze in acht families. Voor elke familie beschrijven we vier dingen:

- het principe, met de wiskunde waar die helpt;
- hoe vaak het veld de familie gebruikt;
- de mediane publieke scoreclaim van de notebooks die haar noemen;
- de plaats in onze eigen pijplijn.

De getallen tussen haakjes zijn aantallen notebooks die de component noemen. Noemen is nog geen gebruiken: een notebook dat MetFrag als literatuur aanhaalt, telt ook mee. De scoreclaims komen van slechts 82 notebooks met een getal in de tekst. Ze zijn wat de auteurs zelf zeggen, niet geverifieerd.

Het rekenkundige kader is overal hetzelfde. Een testspectrum $x$ met precursormassa $m$ krijgt een kandidatenverzameling $C(m)$ uit één of meer bronnen. Een scorefunctie $s(x,c)$ ordent die kandidaten, en de MRR@25 meet de rang van de juiste structuur $c^{\ast}$:

$$
\mathrm{MRR@25} = \frac{1}{|T|}\sum_{x\in T}\frac{\mathbb 1[r(c^{\ast})\le 25]}{r(c^{\ast})}
$$

Elke familie werkt op één van drie plaatsen: op $C(m)$ (welke kandidaten er zijn), op $s$ (hoe ze vergeleken worden), of op de combinatie en toewijzing (hoe scores samengaan en over moleculen verdeeld worden).

## 1. Spectrale gelijkenis en bibliotheek

**Componenten:** cosinusgelijkenis (968), gemodificeerde cosinus (67), entropiegelijkenis (645), MS2DeepScore (2), faiss/kNN (7), externe bibliotheek (738), poort op de bibliotheekscore `lib_max` (1.006), analoog- en netwerkpropagatie (1.339).

**Principe.** Vergelijk het testspectrum met referentiespectra van bekende structuren. De cosinus tussen twee piekvectoren $a, b$ na binning is $\cos(a,b)=\frac{\sum_i a_i b_i}{\lVert a\rVert\,\lVert b\rVert}$. De gemodificeerde cosinus laat ook pieken matchen die verschoven zijn met het precursorverschil. Zo vindt ze analogen: dezelfde kern, een andere zijgroep. Entropiegelijkenis (Li et al. 2021) gebruikt de spectrale entropie $S(p) = -\sum_i p_i \ln p_i$ van de genormaliseerde intensiteiten:

$$
\mathrm{sim}_{\mathrm{ent}}(a,b) = 1 - \frac{2S\!\left(\tfrac{a+b}{2}\right) - S(a) - S(b)}{\ln 4}
$$

Deze maat is robuuster voor ruispieken dan de cosinus. Netwerkpropagatie zet de score van een sterke bibliotheektreffer door naar structureel verwante kandidaten, als een soort label-propagatie over de molecuulgraaf.

**Wat het veld doet.** Ruim twee derde van de notebooks (71%) noemt een component uit deze familie. De poort `lib_max` vertrouwt de bibliotheekrangorde als de beste treffer sterk is, en laat anders de andere kanalen beslissen. Die poort is het belangrijkste element van de publieke lijn: het is precies de klasse-1-route.

- Notebooks die alleen cosinus- of entropiegelijkenis noemen, claimen het laagst (mediaan 0,446 en 0,438).
- Notebooks die een externe bibliotheek of de poort noemen, claimen het hoogst (0,487 en 0,479).

**Bij ons.** Bibliotheekkanalen zitten als kenmerken in de R+fp-rangschikker. De V4-poort bleek op het klassement overbodig zodra de rangschikker de bibliotheeksignalen zelf weegt (hoofdstuk 49).

## 2. Kandidaatbronnen en generatie

**Componenten:** PubChem (1.309), COCONUT (1.288), LOTUS (739), NPAtlas (729), BRICS/generatie (1.433).

**Principe.** De juiste structuur moet in $C(m)$ zitten, anders is de score voor dat molecuul 0. De dekking $\Pr[c^{\ast}\in C(m)]$ is de bovengrens van alles wat volgt. Grotere bronnen verhogen de dekking, maar ook de verdunning: het aantal concurrerende kandidaten $N$ (hoofdstuk 83, paragraaf 3).

$$
E[1/R] = \frac{1-(1-q)^{N+1}}{(N+1)\,q}
$$

Generatie bouwt nieuwe kandidaten: BRICS-fragmentrecombinatie, of in ons geval biosynthetische maatwerkstappen op natuurproducten. Zo zijn ook structuren bereikbaar die in geen enkele database staan (klasse 3).

**Wat het veld doet.** De publieke lijn gebruikt een grote PubChem-pool met een documentatieprior van een derde partij. Veel notebooks noemen ook BRICS-generatie, maar meestal als experiment, niet als hoofdbron.

**Bij ons.**

- **Eigen PubChem-laag:** 102,8 miljoen structuren uit NCBI FTP (X7).
- **COCONUT-expansie:** 2,76 miljoen producten (T9), goed voor +0,021 op het klassement.
- **LOTUS en NPAtlas:** toetsten we als extra ouders. Dat leverde niets op (X8), omdat COCONUT ze al bevat.

## 3. Voorwaartse modellen: van structuur naar spectrum

**Componenten:** ICEBERG (1.160), GLACIER (1.142), FIORA (405), CFM-ID (32), MAGMa (35), MetFrag (1.260), fragmentherscoring (1.401).

**Principe.** Voorspel uit kandidaat $c$ een spectrum $\hat x(c)$ en vergelijk dat met het gemeten spectrum:

- **combinatorisch:** MetFrag en MAGMa breken bindingen in silico en tellen verklaarde pieken;
- **probabilistisch:** CFM-ID modelleert fragmentatie als een Markov-proces over fragmenten, met overgangskansen die per bindingstype geleerd zijn;
- **neuraal:** ICEBERG en GLACIER (ms-pred, Coley-groep) en FIORA (een GNN) voorspellen fragmenten en hun intensiteiten met grafen.

De score is een likelihood of gelijkenis $s_{\mathrm{fwd}}(x,c) = \mathrm{sim}(x, \hat x(c))$. Het grote voordeel is dat dit werkt voor elke structuur, ook voor een structuur die nooit gemeten is. Het nadeel is de rekentijd per kandidaat, en de fouten van het voorwaartse model zijn gecorreleerd.

**Wat het veld doet.** De publieke lijn mengt ICEBERG- en GLACIER-scores als extra termen. FIORA staat in de sterkere varianten: mediane claim 0,487, en 1,26× vaker in de notebooks van rang 11–500 dan in alle notebooks. De klassieke modellen CFM-ID en MAGMa noemt het veld zelden (32 en 35), en vooral in notebooks met lagere scores: in rang 11–500 is het 0,37× en 0,08× hun gemiddelde aandeel.

**Bij ons.** Fragmentkenmerken zitten in de rangschikker (fragmentcontract, hoofdstukken 45 en 79). Neurale voorwaartse modellen hebben we niet in productie ingezet (zero-trust vereist eigen training); ze staan op de lijst van eigen ontwikkelingen (G5 in de serverbacklog en de eerste eigen voorwaartse T1-v2-proef).

## 4. Inverse modellen en embeddings: van spectrum naar structuur

**Componenten:** fingerprintnet (1.321), DreaMS (1.061), MIST (45), SIRIUS/CSI:FingerID (72), JESTR (5), transformer (177), GNN (5), Morgan/ECFP (783), MassSpecGym (54).

**Principe.** Voorspel uit het spectrum een moleculaire representatie en zoek die op in de kandidaten:

- **CSI:FingerID en MIST** voorspellen een fingerprint $\hat f(x)\in[0,1]^d$. Kandidaten scoren dan met een probabilistische Tanimoto $\sum_i \hat f_i f_i(c) / \sum_i(\hat f_i + f_i(c) - \hat f_i f_i(c))$.
- **DreaMS** is een transformer die zelfgesuperviseerd op miljoenen ongelabelde spectra is voorgetraind (Bushuiev et al. 2024). Zijn embeddings dienen voor gelijkenis en als kenmerken.
- **JESTR** leert een gezamenlijke ruimte voor spectra en structuren (contrastief), zodat zoeken een kNN-opzoeking wordt.
- **MassSpecGym** is de benchmark en trainingsset die de meeste van deze modellen gebruiken.

**Wat het veld doet.** Een fingerprintnet staat in de publieke lijn; DreaMS-embeddings in de sterkere varianten (claim 0,480). De volledige academische inverse modellen (MIST, CSI:FingerID, JESTR) noemt het veld weinig. Ze komen vooral voor in notebooks van teams die een eigen pijplijn bouwen, en die zijn in de sterke groepen ondervertegenwoordigd (hoofdstuk 87, paragraaf 3).

**Bij ons.** FPNet (eigen fingerprintnet, foldveilig getraind) is een kernkanaal van R+fp. Het levert ook het prefilter voor het PubChem-kanaal (X7).

## 5. Priors

**Componenten:** documentatieprior (1.157), NP-prior (446), APRIOR (4).

**Principe.** Volgens de regel van Bayes is $p(c\mid x)\propto p(x\mid c)\,p(c)$. Een prior $p(c)$ zegt hoe waarschijnlijk een structuur vooraf is.

- **Documentatieprior:** $\log p(c)\approx \alpha\cdot\log(1+\#\mathrm{literatuur}(c))$. Veel bestudeerde stoffen worden vaker gemeten en gedeponeerd. Dit is de sterkste afzonderlijke component in het veld.
- **NP-prior:** verhoogt structuren die als natuurproduct gedocumenteerd zijn. Dat past bij de test, die vooral natuurproducten bevat.
- **APRIOR:** weegt de kans dat een structuur het waargenomen adductpatroon geeft (hoofdstuk 80, paragraaf 4).

**Wat het veld doet.** De NP-prior is de sterkste onderscheidende component tussen de groepen. In notebooks van rang 11–500 staat hij 1,43× vaker dan gemiddeld (mediane claim 0,487). Met de LambdaRank-rangschikker (1,48×) is hij het duidelijkste teken van de sterkere varianten.

**Bij ons.**

- **Eigen documentatieprior:** uit NCBI-FTP. De rangcorrelatie met die van de derde partij is 0,985, en hij leverde +0,010 op (V9).
- **Ouderprior:** pop(ouder) − δ voor expansieproducten (T9-E1).
- **NP-prior en APRIOR:** staan vooraf vastgelegd als toetsen (X3).

## 6. Leren rangschikken

**Componenten:** LightGBM (937), LambdaRank (112), XGBoost (24), CatBoost (6).

**Principe.** Een rangschikker leert $s(x,c) = F(\phi(x,c))$ uit kenmerken $\phi$: gelijkenissen, fragmentscores, prior, massafout. LambdaRank optimaliseert een rangmaat zoals NDCG direct, via de gradiënten

$$
\lambda_{ij} = \frac{-\sigma}{1+e^{\sigma(s_i - s_j)}}\,\bigl|\Delta\mathrm{NDCG}_{ij}\bigr|
$$

Paren waarvan een verwisseling de maat sterk verandert, krijgen zo het meeste gewicht. Voor MRR@25 is dat de natuurlijke keuze: het eerste juiste antwoord telt het zwaarst.

**Wat het veld doet.** Een LightGBM-rangschikker staat in de helft van de notebooks. LambdaRank is zeldzamer (112), maar komt het sterkst verrijkt voor in de groepen 11–500.

**Bij ons.** De klassegemengde LightGBM-rangschikker R+fp gebruikt al de LambdaRank-doelstelling. `analyze_v3.py` specificeert `objective=lambdarank`; de productiecode combineert drie seedmodellen (17, 41 en 83). LambdaRank is dus geen nog ontbrekend ensemblelid. De R-, fp- en V4-kenmerken worden samen gebruikt. De panel- en encoderuitsluitingen moeten afzonderlijk worden gecontroleerd; het op 23 november gemelde catalogusmetadata-probleem verhindert een algemene claim van onafhankelijke validatie. Een nieuwe vaste proef combineert deze LambdaRank-modellen met drie modellen met doelstelling `rank_xendcg`, met een vooraf gekozen genormaliseerde 50:50-menging. Deze proef is ontwikkeldiagnostiek en nog geen bewezen productieverbetering.

## 7. Fusie en toewijzing

**Componenten:** RRF (1.239), ensemble/blend (1.453), rang 1 vastzetten (496), UNIQ (25).

**Principe.** Combineer de rangordes van meerdere kanalen. Reciprocal rank fusion telt per kandidaat $\sum_k 1/(k_0 + r_k(c))$, met $k_0\approx 60$. Dat is robuust tegen schaalverschillen tussen kanalen.

- **Rang 1 vastzetten:** houdt de toptreffer van het sterkste kanaal op rang 1 en laat alleen rang 2–25 herordenen. Dat beschermt de klasse-1-winsten.
- **UNIQ:** gebruikt dat elke structuur bij hoogstens één testmolecuul hoort. Het lost een toewijzingsprobleem op (Hongaarse methode) over alle moleculen tegelijk.

**Wat het veld doet.** Fusie is standaard (73% van de notebooks). Rang 1 vastzetten staat in de sterkere varianten (1,34× in rang 11–500, claim 0,487). UNIQ is zeldzaam, maar statistisch sterk gekoppeld aan APRIOR. Die twee verschijnen 82× vaker samen dan toeval voorspelt, als één recept.

**Bij ons.** Onze fusieroute (RRF met het publieke notebook) is ingetrokken onder zero-trust. Rang 1 vastzetten (X5) en UNIQ (X2) staan vooraf vastgelegd als Colab-toetsen.

## 8. Datahygiëne

**Componenten:** adductbehandeling (1.529), botsingsenergie (1.403), tautomeer-canonieke sleutel (1.319).

**Principe.** De maat vergelijkt InChIKey14-sleutels na het canoniek maken van tautomeren. Wie kandidaten niet op dezelfde manier ontdubbelt, verliest rangen aan dubbele vormen van dezelfde stof. Adducten bepalen de neutrale massa en dus het kandidaatvenster. Botsingsenergie bepaalt welke fragmenten zichtbaar zijn.

**Wat het veld doet.** Driekwart van de notebooks noemt deze punten. Ze onderscheiden de groepen niet: iedereen doet het.

**Bij ons.** Vastgelegd in het numerieke en het fragmentcontract (RDKit 2026.03.3, stereo verwijderen vóór de tautomeersleutel). Die contracten zijn bevroren.

## 9. Synthese: de anatomie van de publieke lijn

Leg de families naast elkaar, dan blijkt de publieke lijn van 0,49–0,50 een **stapel van vijf lagen**:

1. een grote PubChem-pool met documentatieprior (bron plus prior);
2. een bibliotheekkanaal met de poort `lib_max` (klasse 1);
3. een fingerprintnet en DreaMS-embeddings (inverse modellen);
4. ICEBERG-, GLACIER- en FIORA-termen (voorwaartse modellen);
5. RRF-fusie met rang 1 vastgezet, en in de beste varianten een NP-prior en een LambdaRank-herordening.

Geen van die lagen is op zichzelf geheim. Het verschil tussen het middenveld en de top 10 zit vermoedelijk in de kalibratie van de lagen ten opzichte van elkaar. Dat suggereert de afwezigheid van publicaties in G1 (hoofdstuk 85), maar het is niet bewezen.

Onze pijplijn heeft eigen versies van de lagen 1 tot en met 3: een eigen PubChem-laag en prior, een eigen bibliotheek en FPNet. De zwaarste ontbrekende stukken zijn eigen neurale voorwaartse modellen (laag 4) en de kalibratie van de prior op de PubChem-pool. Daar ligt de afstand tot de top 25%.
