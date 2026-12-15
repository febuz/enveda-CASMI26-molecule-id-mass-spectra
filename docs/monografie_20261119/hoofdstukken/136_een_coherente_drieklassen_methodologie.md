# Een coherente methodologie voor de drie identificatieklassen

Dit hoofdstuk brengt de verspreide onderdelen samen in één toetsbaar methodologisch contract. De drie klassen geven aan welke kandidaatbronnen en bewijsvormen per foutmechanisme prioriteit moeten krijgen. Zij veranderen de definitie van de competitie-identiteit niet. Iedere uiteindelijke kandidaat wordt na dezelfde standaardisatie vergeleken op de eerste veertien tekens van de InChIKey.

De klasse is bij een verborgen testmolecuul niet rechtstreeks bekend. De *operationele situatie* van een testquery mag daarom alleen uit beschikbare spectra en bronnen worden afgeleid; zij is geen waarheidslabel. Een *harnasklasse* is daarentegen een vooraf geconstrueerde conditie op een gelabelde ontwikkelidentiteit. Hoofdstuk 6 behoudt voor klasse 1 een spectrum uit een andere bron, verwijdert voor klasse 2 de spectra van de ware identiteit en verwijdert voor klasse 3 bovendien sterk gelijkende referentiestructuren. Hoofdstuk 42 beschrijft de verwante, maar niet identieke hypothese over de verborgen test. Die drie begrippen worden hieronder niet onder één noemer gemengd.

De huidige productie-uitvoer gebruikt bron- en meetindicatoren, geen verborgen klasse. De volledige klassegerichte routering in dit hoofdstuk is een methodologisch contract. Alleen de onderdelen die onder paragraaf 10 als uitgevoerd zijn aangeduid, mogen als bestaand resultaat worden gelezen.

## 1. De drie operationele situaties

De methodologie gebruikt de volgende werkdefinities.

| Situatie | Gelabelde toetsconditie | Beschikbare routeaanwijzing op testtijd | Eerste kandidaatbron |
|---|---|---|---|
| Klasse 1 | Een spectrum van de ware identiteit blijft uit een andere bron aanwezig | Sterke spectrale match met een kandidaatidentiteit, voldoende pieksteun en afstand tot de tweede identiteit | gemeten referentiespectra |
| Klasse 2 | Spectra van de ware identiteit zijn verwijderd; de structuur kan nog in de pool staan | Geen betrouwbare directe match, wel massa- en fragmentcompatibele structuren of analogen | structuurcatalogus, analogen en geleerde fingerprint |
| Klasse 3 | Ook nabije referentiestructuren zijn verwijderd; poolaanwezigheid van de waarheid wordt apart gemeten | Zwakke directe en analoge steun, of onvoldoende geldige kandidaatdekking volgens een bevroren proxy | afgeleide, biosynthetische en virtuele kandidaten |

Deze indeling is een routebeslissing. De grens tussen klasse 2 en 3 hangt af van de bevroren referentiebibliotheek en kandidatenpool. De harnasklasse 3 is door het verwijderen van nabije analogen *structureel moeilijk*; zij bewijst op zichzelf niet dat de ware structuur ook buiten elke catalogus valt. Omgekeerd is een catalogusblinde identiteit zonder nabije analogen een strengere klasse-3-conditie. Beide krijgen daarom een afzonderlijke `pool_present`-indicator. Er zijn geen officiële verborgen klasselabels beschikbaar: een publieke totaalscore kan de klasseverdeling niet identificeren.

## 2. Stap 0: bron- en splitcontract

Voor elke uitvoering wordt eerst een manifest geschreven met de wedstrijdversie, de bron-ID, de bronlicentie, de bestandshash, de codecommit, de RDKit-versie en de exacte uitvoerparameters. Bronnen die alleen als provenance zijn toegestaan, mogen geen kandidaten leveren. Een geladen bron telt pas als actieve component wanneer ten minste één kandidaat uit die bron de ranglijst kan beïnvloeden.

De splitsing gebeurt op metrische identiteit. Alle spectra, stereovrije aliassen, tautomere equivalenten en afgeleide kandidaten van een identiteit blijven binnen één split. Voor klasse-3-validatie wordt daarnaast een scaffold- of bronholdout gebruikt. Een willekeurige spectrumsplit zou dezelfde chemische identiteit in training en evaluatie kunnen plaatsen en de drie klassen onvergelijkbaar maken.

De zichtbare voorbeeldtest wordt alleen gebruikt voor uitvoercontrole. Zij bepaalt geen drempel, modelkeuze of klasseprior.

## 3. Stap 1: spectrum-QC en canonieke identiteit

Elke query krijgt een stabiele `molecule_id` en één of meer spectrumrecords. De parser controleert precursor-​$m/z$, adduct, polariteit, botsingsenergie, piekmassa's en intensiteiten. Niet-parseerbare adducten worden geteld met een reden. Zij worden niet stilzwijgend naar een standaardadduct omgezet.

Voor ieder spectrum wordt de neutrale massa berekend volgens het numerieke contract. Pieken met ongeldige massa of niet-positieve intensiteit worden verwijderd. Intensiteiten worden genormaliseerd volgens één vaste regel. Replicaten worden eerst per spectrum gescoord. Daarna worden scores op identiteitsniveau geaggregeerd. Zo telt een molecuul met vijf metingen niet automatisch vijf keer mee in MRR.

De structuurstandaardisatie gebruikt RDKit 2026.03.3. Eerst wordt stereochemie verwijderd voor de wedstrijdsleutel, daarna wordt de canonieke tautomeer bepaald en wordt de eerste veertien tekens van de InChIKey opgeslagen. De oorspronkelijke SMILES en de gestandaardiseerde sleutel blijven beide bewaard voor audit.

## 4. Stap 2: kandidaatdekking per klasse

Voor klasse 1 wordt de neutrale massa binnen de afgesproken tolerantie gekoppeld aan gemeten referentiespectra. De match gebruikt polariteit, precursorcompatibiliteit en een piekovereenkomst. Een sterke match mag later de kandidaatvolgorde beschermen, maar alleen wanneer de identiteit na canonicalisatie gelijk is.

Voor klasse 2 wordt een massavenster opgebouwd uit de eigen structuurcatalogus en toegestane externe catalogi. Fingerprintnetwerken, analoge zoekers en fragmentkenmerken leveren een shortlist. De shortlist wordt ruim genoeg gekozen om kandidaatdekking te meten. Een kandidaat die alleen op massa past, krijgt geen directe-identiteitsstatus.

Voor klasse 3 worden nieuwe kandidaten uit expliciet beschreven transformaties gegenereerd. Voorbeelden zijn biosynthetisch gemotiveerde hydroxylatie, methylering, glycosylering of een virtuele natuurlijke-producttier. Iedere transformatie bewaart de ouderidentiteit, de toegepaste actie, de massafout en de bron. Kandidaten zonder valide RDKit-structuur of zonder toegestane massa worden verwijderd en geteld.

Voor iedere query wordt vóór de rangschikking vastgelegd:

$$
D_q = \mathbb{1}[k(c^\ast)\in\{k(c):c\in C_q\}], \qquad
N_q = |C_q|, \qquad
L_q = \mathbb{1}[\text{referentiespectrum met }k(c^\ast)\text{ aanwezig}].
$$

Hier is $k$ de gepinde metrische sleutel en $c^\ast$ de gelabelde ware structuur. $D_q$ en $L_q$ zijn dus alleen op gelabelde panels observeerbaar. De productie mag wel een *sterkste gemeten bibliotheekmatch* en $N_q$ berekenen, maar zij kan niet bewijzen dat die match de ware identiteit heeft. Het vervangen van $L_q$ door een drempel op de beste match zou een modelbeslissing met een waarheidsvariabele verwarren.

De kandidaatpool wordt op drie grenzen gemeten: ruwe unie $C_q^{\mathrm{raw}}$, geselecteerde pool $C_q^{K}$ en finale lijst $C_q^{25}$. Schrijf $J_q$ voor de vooraf vastgelegde harnasklasse. Rapportage noemt voor elke grens $\Pr(D_q=1\mid J_q=j)$ met teller en noemer. Dit scheidt *generatiefalen* (waarheid nooit in de ruwe unie), *selectiefalen* (wel in de unie, niet in de werkpool) en *rangfouten* (wel in de werkpool, niet in de top 25).

## 5. Stap 3: deduplicatie en provenance

Alle kandidaten uit alle bronnen worden samengevoegd op de metrische identiteitssleutel. Een kandidaat mag meerdere provenance-records hebben. Die records verhogen de brontransparantie, maar worden niet als onafhankelijke stemmen opgeteld. De fusie bewaart minstens `candidate_key`, `smiles`, `neutral_mass`, `parent_key`, `source_ids`, `transformation_ids` en `mass_error_ppm`.

Bij een conflict tussen twee SMILES met dezelfde wedstrijdsleutel wordt één representatieve SMILES gekozen volgens een vaste stabiele regel. De bronrecords blijven gekoppeld. De uitvoer controleert dat de eerste 25 kandidaten unieke metrische sleutels hebben.

## 6. Stap 4: vier bewijskanalen

De rangschikking gebruikt vier soorten bewijs.

**Gemeten spectra.** Een cosinus- of entropiegelijkenis vergelijkt query en referentie. Een externe bibliotheekmatch krijgt alleen effect wanneer de bronhash, licentie, polariteit, massa en het minimumaantal gematchte pieken geldig zijn.

**Inverse voorspelling.** FPNet voorspelt fingerprintbits uit het spectrum. Kandidaten worden gescoord met een probabilistische Tanimoto of een equivalent vastgelegd fingerprintcontract. Dit kanaal is vooral nuttig wanneer de identiteit niet rechtstreeks in de meetbibliotheek staat.

**Voorwaartse voorspelling.** Een toegestane forward-MS/MS-modelroute voorspelt een spectrum uit een kandidaatstructuur. De overeenkomst met de query levert een aanvullende score. ICEBERG- en GLACIER-uitvoer worden alleen gebruikt met de vastgelegde checkpoints, eigen runner en vooraf geregistreerde pariteitscontrole.

**Chemische prior.** Documentatie, natuurproductstatus, ouderstructuur en adductcompatibiliteit geven een voorafkans. De prior wordt als logterm of als afzonderlijk rangkenmerk vastgelegd. Zij mag een kandidaat met zwak spectraal bewijs niet zelfstandig naar rang 1 brengen.

De samengestelde score heeft de vorm

$$
s(q,c)=w_M z_M(q,c)+w_F z_F(q,c)+w_P z_P(q,c)+w_B z_B(q,c),
$$

waar $M$ gemeten spectra, $F$ fingerprint, $P$ forward-MS/MS en $B$ biologische of documentatieprior aanduiden. De $z$-termen zijn per query gekalibreerde kenmerken; een ruwe cosinus, fingerprintlogit en logprior mogen niet rechtstreeks worden opgeteld. De gewichten zijn een *algemene notatie*, geen bewering dat de huidige productie vier vaste gewichten gebruikt. Een daadwerkelijk ingediend model krijgt zijn exacte kenmerklijst, transformaties en gewichten uit zijn versiegebonden manifest. Afwezige kanalen worden met een beschikbaarheidsmasker verwerkt, niet als gemeten nulscore. Gewichten en drempels worden uitsluitend op gegroepeerde ontwikkeldata gekozen en daarna bevroren.

De kanalen zijn bovendien niet automatisch onafhankelijk. Twee fingerprints van dezelfde chemische familie of twee spectrale voorspellingen uit hetzelfde trainingscorpus vormen gecorreleerd bewijs. Bij scorefusie krijgt ieder gedeeld model- of databrongezin één vooraf begrensde bijdrage. De ablatie verwijdert een *hele familie* en meet het gepaarde verschil op dezelfde kandidaatpool; een gewicht of een geladen bestand is geen empirisch aandeel in de officiële score.

## 7. Stap 5: klassegerichte beslislaag

Dezelfde kandidaatset doorloopt drie opeenvolgende beslissingen. De volgorde hieronder is een ontwerp voor één inferentieketen; de werkelijke klasse wordt nergens als invoer gebruikt. Een route-indicator bestaat uit uitsluitend testtijd-beschikbare kenmerken, bijvoorbeeld de beste bibliotheekscore, de marge tussen verschillende metrische identiteiten, het aantal ondersteunde fragmenten, kanaalbeschikbaarheid en de grootte van de geldige kandidaatpool. De bijbehorende drempels worden op trainings-OOF gekozen en daarna bevroren. Een onbekende of tegenstrijdige indicator leidt naar de algemene rangschikker; zij wordt niet naar klasse 1 gedwongen.

Bij **klasse 1** wordt een directe identiteit beschermd wanneer de beste bibliotheekmatch boven de vooraf vastgelegde overeenkomstsdrempel ligt, voldoende fragmenten deelt en een marge boven de tweede identiteit heeft. Een externe bron mag een bestaande sterke trainingsmatch niet verdringen op alleen massa.

Bij **klasse 2** worden kandidaten uit de volledige massa- en structuurpool door de vier bewijskanalen gerangschikt. Analoge informatie mag de rangorde beïnvloeden, maar niet de identiteit van een kandidaat veranderen. Bij conflicterende kanalen blijft de samengestelde score bepalend. De uitvoer registreert per query hoeveel kandidaten uit elke bron de top 25 bereiken.

Bij **klasse 3** wordt de gegenereerde kandidaat eerst op chemische geldigheid, massa en ouderprovenance gecontroleerd. Daarna moet zij een positieve fingerprint- of forward-score hebben. Een kandidaat die alleen door een natuurproductprior wordt ondersteund, krijgt geen top-1-promotie. Nieuwe kandidaten kunnen in de staart van de lijst worden ingevoegd wanneer zij herhaalde of bronoverschrijdende spectrale ondersteuning hebben. De maximale staartinvoeging wordt vooraf vastgelegd.

De beslislaag produceert per query een stapeling:

1. basisrangschikking;
2. directe bibliotheeklaag;
3. inverse fingerprintlaag;
4. forward-MS/MS-laag;
5. prior- en provenancecontrole;
6. finale unieke top 25.

Een stap mag geen kandidaat verwijderen zonder een auditregel. Een stap die geen kandidaat wijzigt, wordt als nulbijdrage geregistreerd. Dit voorkomt dat een geladen databron ten onrechte als modelwinst wordt beschreven.

De uitvoerbare keten heeft per query de volgende contracten:

| Grens | Invoer | Uitvoer | Verplichte controle |
|---|---|---|---|
| Q | ruwe spectra en metadata | geaccepteerde spectra, afwijzingen met reden | precursor, adduct, polariteit, piekvaliditeit |
| C | toegestane bronversies | gededupliceerde kandidaten met bronverwijzingen | massa, metrische sleutel, bronhash, ruwe-unieomvang |
| E | Q × C | score en beschikbaarheidsmasker per bewijskanaal | kanaalversie, eindige waarden, ontbrekende waarden |
| R | E en bevroren beslisparameters | geordende kandidaatidentiteiten | tie-break, familiegewicht, beschermingspoort |
| O | R | maximaal 25 unieke SMILES per `molecule_id` | RDKit-sleutel, volgorde, rij-aantal, uitvoerhash |

Een GPU verandert de betekenis van deze grenzen niet. Zij versnelt de gebatchte spectrale embeddings of kandidaatmodellering; canonicalisatie, provenance, kandidatenfusie en finale audit blijven op dezelfde identiteitssleutel gedefinieerd. Voor een GPU-claim worden het uitgevoerde accelerator-type, de werkelijk gebruikte kernels, de batchgrootte, piekgeheugen en CPU/GPU-pariteit op een vooraf bevroren steekproef geregistreerd. Een op GPU *getraind* checkpoint dat in een CPU-notebook inferentie doet, is geen GPU-uitvoering van de inzendketen.

## 8. Stap 6: validatie voor de drie klassen

De primaire maat blijft MRR@25. Daarnaast worden top-1, recall@25, kandidaatdekking, aantal nieuwe top-25-identiteiten, rangwisselingen, runtime en geheugen gerapporteerd. De maten worden op identiteitsniveau berekend en aanvullend op spectrumniveau getoond.

Voor klasse 1 wordt vooral directe herkenning getest met een bronholdout. Voor klasse 2 wordt de juiste identiteit uit de directe bibliotheek verwijderd terwijl structuurverwante kandidaten behouden blijven. Voor klasse 3 worden scaffold-disjoint en bron-disjoint holdouts gebruikt. Een klasse-3-test waarin de juiste structuur vooraf in de catalogus is geplaatst, meet alleen rangschikking binnen een vaste pool.

Iedere variant wordt gepaard tegen dezelfde bevroren baseline. Bootstrap-intervallen resamplen identiteiten of scaffoldclusters, niet afzonderlijke pieken. De paper toont voor elk resultaat de noemer, het aantal spectra, de bronmanifest-hash en de status `measured`, `proxy` of `unavailable`.

De primaire score laat zich voor een gelabelde klasse $j$ exact ontleden. Schrijf $A_q=\mathbb{1}[k(c^\ast)\in C_q^{25}]$ en $r_q$ voor de eerste rang van de ware sleutel wanneer $A_q=1$; voor $A_q=0$ is de bijdrage per definitie nul. Dan geldt, als minstens één identiteit is bereikt,

$$
\operatorname{MRR}_{25,j}=\frac{1}{n_j}\sum_{q:J_q=j,\ A_q=1}\frac{1}{r_q}
=\frac{h_j}{n_j}\cdot\frac{1}{h_j}\sum_{q:J_q=j,\ A_q=1}\frac{1}{r_q},
\qquad h_j=\#\{q:J_q=j,\ A_q=1\}.
$$

De eerste factor $h_j/n_j$ is bereik@25; de tweede is de conditionele reciproke rang onder bereikte identiteiten. Bij $h_j=0$ is de tweede factor ongedefinieerd en wordt zij als `null` met reden gerapporteerd; de totale MRR is dan nul. Dezelfde ontleding op $C_q^{\mathrm{raw}}$ en $C_q^K$ lokaliseert verlies vóór de finale rangschikking. Een hoge conditionele MRR met lage dekking is geen sterk klasse-3-resultaat. Top-1 en runtime zijn aanvullende assen, geen vervanging van deze ontleding.

Een gepaarde ablatie gebruikt per identiteit $\Delta_q=\operatorname{RR}_{25}^{\mathrm{nieuw}}(q)-\operatorname{RR}_{25}^{\mathrm{basis}}(q)$. Beide armen gebruiken dezelfde query's, dezelfde bevroren bronversies en, voor een *zuivere rangablatie*, dezelfde kandidaatpool. Voor een generatiearm worden ruwe-unie- en selectieverschillen apart gerapporteerd. De bootstrap trekt identiteiten of scaffoldgroepen, nooit afzonderlijke spectra. De drie klassendelta's kunnen met vooraf vastgelegde scenario-gewichten worden samengevat, maar die gewichten zijn geen gemeten aandelen van de verborgen test; hoofdstuk 128 definieert de historische $W_{COMP}$- en gevoeligheidsscenario's.

Een officieel leaderboardresultaat wordt uitsluitend als officiële score gerapporteerd. DEV-MRR, pool-MRR en voorbeeldtestresultaten blijven afzonderlijke metingen. Een klasse-indicator zonder verborgen waarheidslabel krijgt de status `LABEL_UNAVAILABLE`.

## 9. Stap 7: vrijgave en reproduceerbaarheid

Een modelversie kan pas worden vrijgegeven wanneer de volledige hidden-test-capable rerun 400/400 queries verwerkt, geen degradatiefallback gebruikt, alle kandidaten valideert, de bronpolicy passeert en een onafhankelijke bron- en outputcontrole heeft. De release bewaart notebookhash, codecommit, datasetversies, uitvoerhash, kandidaatstatistieken en AgentBus-claim.

Een verbetering wordt pas als inhoudelijke klassewinst beschreven wanneer de relevante klassemeting op een verse, gegroepeerde validatieset positief is en het interval nul uitsluit. Een officiële score is nodig voor een leaderboardclaim. De drie klassen mogen niet worden samengevoegd tot één gemiddelde wanneer één klasse geen kandidaatdekking heeft.

## 10. Wat in de huidige keten daadwerkelijk bestaat

Een methodebeschrijving mag een gewenste beslislaag niet achteraf als uitgevoerde inzendcode voorstellen. De volgende stand is een bevroren inventaris van **6 december 2026** en verwijst naar de betreffende versies, niet naar een toekomstige gemeenschappelijke eindversie.

| Onderdeel | Aantoonbare stand | Reikwijdte |
|---|---|---|
| Canonicalisatie en finale top 25 | Productiecode, gepinde RDKit-metriek en uitvoeraudit in de V39s/V39v-lijn | Uitgevoerd; de verborgen juistheid blijft onbekend |
| Gemeten bibliotheek en structuurkandidaten | Eigen wedstrijdtrain, eigen PubChem- en natuurproductkanalen; V39v las daarnaast de toegestane GNPS/MassBank-bronnen | Kandidaatbeschikbaarheid is geen bewijs van een juiste verborgen identiteit |
| FPNet, ensemble en biologische prior | V39s-lijn bevat de vastgelegde model- en priorversies | Een gewichtsverandering is geen afzonderlijke officiële componentbijdrage |
| Extra externe spectra in V39v | 307.719 gelezen spectra; 30 externe kandidaatidentiteiten bij drie van 400 zichtbare queries; geen gewijzigde top-1 of top-25-lijst | Gemeten uitvoerbijdrage nul op die zichtbare uitvoering; geen klasse- of verborgen scoreconclusie |
| Klassegerichte routepoort en klasse-3-generatie | In dit hoofdstuk als contract en in afzonderlijke onderzoeksarmen uitgewerkt | Nog geen bewezen, gezamenlijke productieketen voor alle drie de klassen |

Voor elke volgende release hoort een versiegebonden bijlage met een *uitvoergraaf*: iedere actieve kandidaatbron en ieder scorekanaal, hun exacte hash, de volgorde van fusie, het aantal bereikte query's, het aantal gewijzigde top-25-lijsten en de GPU- of CPU-uitvoering. Alleen een daadwerkelijke, gevalideerde GPU-run rechtvaardigt de aanduiding GPU-inferentie. De bijlage verwijst daarnaast naar de gelabelde klassepanelen met hun bronuitsluitingen; wanneer die ontbreken staat er `LABEL_UNAVAILABLE` en geen afgeleide klasseclaim.

De V39v v1-kerneluitvoer bevat de bewijsbestanden `external_retrieval_audit.json` en `submission_audit.json` in de versiegebonden map onder `reports/official_submission`. Het eerste registreert 109.787 geladen MassBank- en 197.932 GNPS-spectra, drie query's met externe treffers en 30 kandidaatidentiteiten; het tweede registreert nul gewijzigde top-1- en top-25-lijsten. Het gaat om de 400 zichtbare uitvoerquery's, niet om gelabelde kwaliteitsmetingen of een causaliteitsclaim voor de verborgen score.

## 11. Interpretatie en resterende falsificatietoetsen

De methode geeft een gecontroleerde route van pieken naar kandidaatidentiteiten. Zij maakt zichtbaar of een fout ontstaat door ontbrekende kandidaatdekking, een slechte rangschikking of een onbetrouwbare fusiebeslissing. Zij levert geen bewijs dat een biologische pathway, een ouderstructuur of een documentatieprior de ware identiteit is. Zulke informatie is ondersteunend bewijs en blijft ondergeschikt aan de gemeten en voorspelde spectrale compatibiliteit.

De beslislaag moet nog drie afzonderlijke toetsen doorstaan: (1) klasse-1-top-1 behouden wanneer een werkelijk correcte directe match beschikbaar is, (2) klasse-2-isomeren verbeteren zonder verlies door bronpopulariteit, en (3) klasse-3-bereik in de ruwe unie en de top 25 vergroten op een scaffold- en bron-disjunct panel. Iedere toets vereist een vooraf geregistreerde baseline, dezelfde metrische sleutel, een gemeten runtime en een negatieve controle. Als een extra bron geen rang wijzigt, is de geobserveerde bijdrage nul; als zij wel rangen wijzigt, bepaalt alleen gelabelde, gepaarde evaluatie of die verschuiving een verbetering is. De officiële verborgen score blijft de enige geldige beoordeling van een wedstrijdbrede claim.

## Negatieve controle: hoeveel ranginformatie komt werkelijk uit het spectrum?

*Toegevoegd 15 december 2026, naar aanleiding van een onafhankelijke review. Dit is een **voorgestelde toets**, nog niet uitgevoerd; de uitkomsten hieronder zijn verwachtingen, geen metingen.*

Onze drieklassenmaat zegt hoe goed een lijst is, maar niet waar de ordening vandaan komt. Een rangschikker kan hoog scoren op structuurprioren alleen: bekendheid, catalogusdekking, massaligging en brondocumentatie. Een negatieve controle scheidt die twee bronnen.

**Opzet.** Houd voor elk molecuul de kandidatenpool, de massa, de bronkenmerken en de fold vast. Verwissel uitsluitend de fragmentinformatie tussen verschillende identiteiten, en alleen binnen vergelijkbare meetcondities en massabereiken: anders meet de permutatie een adduct- of instrumentverschil in plaats van het ontbreken van spectraal bewijs. Herhaal de permutatie en bewaar de volledige verdeling.

**Rapporteer per klasse** de oorspronkelijke MRR, de verdeling over de herhaalde permutaties, en de score met uitsluitend bronkenmerken. Blijft de gepermuteerde score hoog, onderzoek dan eerst de structuurprioren voordat een datalek wordt geconcludeerd: de gebruikelijke oorzaak is een prior die ook zonder spectrum werkt.

**De kansgrens moet worden afgeleid, niet aangenomen.** De winnende oplossing hanteert een vaste grens van 0,100 voor zo'n permutatietoets. Die waarde is niet universeel. Bij een uniforme ordening van $n$ kandidaten met de juiste identiteit in de pool is de verwachte MRR gelijk aan $H_n/n$, met $H_n$ het $n$-de harmonische getal:

| Poolomvang $n$ | Verwachte MRR@25 bij uniforme ordening |
|---:|---:|
| 10 | 0,2929 |
| 25 | 0,1526 |
| 50 | 0,0900 |

Bij 25 kandidaten met de waarheid aanwezig is de nulverwachting dus ongeveer **0,153**, niet 0,100. Een toets die 0,100 als kans beschouwt, keurt bij die poolomvang een rangschikker goed die in werkelijkheid onder toeval presteert. Gebruik daarom de feitelijke poolomvang en de feitelijke dekking (het aandeel pools waarin de waarheid voorkomt) om de nulverwachting te berekenen, en meld die verwachting samen met de uitkomst.
