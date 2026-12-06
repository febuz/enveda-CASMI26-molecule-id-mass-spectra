# Een coherente methodologie voor de drie identificatieklassen

Dit hoofdstuk maakt van de verspreide onderdelen één reproduceerbare methode. De drie klassen bepalen welke kandidaatbronnen en welke bewijsvormen prioriteit krijgen. Zij veranderen de definitie van de competitie-identiteit niet. Iedere uiteindelijke kandidaat wordt na dezelfde standaardisatie vergeleken op de eerste veertien tekens van de InChIKey.

De klasse is bij een verborgen testmolecuul niet rechtstreeks bekend. Daarom gebruikt de productiecode geen voorspelde klasse als waarheidslabel. Zij berekent eerst klasse-indicatoren uit de beschikbare meet- en catalogusgegevens. Deze indicatoren sturen de hoeveelheid berekening en de toegestane bron, maar krijgen geen zelfstandig stemrecht in de eindrangschikking.

## 1. De drie operationele situaties

De methodologie gebruikt de volgende werkdefinities.

| Situatie | Operationele aanwijzing | Hoofdvraag | Eerste kandidaatbron |
|---|---|---|---|
| Klasse 1 | Een gevalideerde spectraalmatch met dezelfde metrische identiteit is aanwezig | Is dit molecuul rechtstreeks in een meetbibliotheek herkenbaar? | gemeten referentiespectra |
| Klasse 2 | De identiteit ontbreekt als directe match, maar structuurcatalogi of nabije analogen leveren massa- en fragmentcompatibele kandidaten | Welke bekende structuur verklaart het spectrum het best? | structuurcatalogus, analogen en geleerde fingerprint |
| Klasse 3 | De identiteit ontbreekt in de directe bibliotheek en in de bekende structuurpool, of de kandidaatdekking is onvoldoende | Welke nieuwe of virtuele structuur is chemisch en spectraal verenigbaar? | afgeleide, biosynthetische en virtuele kandidaten |

Deze indeling is een routebeslissing. Zij is geen vervanging van de officiële verborgen labels. In een ontwikkelset wordt de indeling achteraf gecontroleerd tegen de waarheid. In de paper worden route-indicatoren en officiële klasse-uitkomsten daarom afzonderlijk gerapporteerd.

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
D_q = \frac{\#\{c^\ast \in C_q\}}{1}, \qquad
N_q = |C_q|, \qquad
L_q = \mathbb{1}[\text{directe bibliotheekidentiteit aanwezig}].
$$

In een ontwikkelset is $D_q$ kandidaatdekking van de ware identiteit. In een verborgen test is zij onbekend. $N_q$ en $L_q$ zijn wel uitvoerbare diagnostieken.

## 5. Stap 3: deduplicatie en provenance

Alle kandidaten uit alle bronnen worden samengevoegd op de metrische identiteitssleutel. Een kandidaat mag meerdere provenance-records hebben. Die records verhogen de brontransparantie, maar worden niet als onafhankelijke stemmen opgeteld. De fusie bewaart minstens `candidate_key`, `smiles`, `neutral_mass`, `parent_key`, `source_ids`, `transformation_ids` en `mass_error_ppm`.

Bij een conflict tussen twee SMILES met dezelfde wedstrijdsleutel wordt één representatieve SMILES gekozen volgens een vaste stabiele regel. De bronrecords blijven gekoppeld. De uitvoer controleert dat de eerste 25 kandidaten unieke metrische sleutels hebben.

## 6. Stap 4: vier bewijskanalen

De rangschikking gebruikt vier soorten bewijs.

**Gemeten spectra.** Een cosinus- of entropiegelijkenis vergelijkt query en referentie. Een externe bibliotheekmatch krijgt alleen effect wanneer de bronhash, licentie, polariteit, massa en het minimumaantal gematchte pieken geldig zijn.

**Inverse voorspelling.** FPNet voorspelt fingerprintbits uit het spectrum. Kandidaten worden gescoord met een probabilistische Tanimoto of een equivalent vastgelegd fingerprintcontract. Dit kanaal is vooral nuttig wanneer de identiteit niet rechtstreeks in de meetbibliotheek staat.

**Voorwaartse voorspelling.** Een toegestane forward-MS/MS-modelroute voorspelt een spectrum uit een kandidaatstructuur. De overeenkomst met de query levert een aanvullende score. ICEBERG- en GLACIER-uitvoer worden alleen gebruikt met de vastgelegde checkpoints, eigen runner en vooraf geregistreerde pariteitscontrole.

**Chemische prior.** Documentatie, natuurproductstatus, ouderstructuur en adductcompatibiliteit geven een voorafkans. De prior wordt als logterm of als afzonderlijk rangkenmerk vastgelegd. Zij mag een kandidaat met zwak spectraal bewijs niet zelfstandig naar rang 1 brengen.

De samengestelde score is bijvoorbeeld

$$
s(q,c)=w_M z_M(q,c)+w_F z_F(q,c)+w_P z_P(q,c)+w_B z_B(q,c),
$$

waar $M$ gemeten spectra, $F$ fingerprint, $P$ forward-MS/MS en $B$ biologische of documentatieprior aanduiden. De gewichten worden uitsluitend op gegroepeerde ontwikkeldata gekozen en daarna bevroren.

## 7. Stap 5: klassegerichte beslislaag

Dezelfde kandidaatset doorloopt drie opeenvolgende beslissingen.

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

## 8. Stap 6: validatie voor de drie klassen

De primaire maat blijft MRR@25. Daarnaast worden top-1, recall@25, kandidaatdekking, aantal nieuwe top-25-identiteiten, rangwisselingen, runtime en geheugen gerapporteerd. De maten worden op identiteitsniveau berekend en aanvullend op spectrumniveau getoond.

Voor klasse 1 wordt vooral directe herkenning getest met een bronholdout. Voor klasse 2 wordt de juiste identiteit uit de directe bibliotheek verwijderd terwijl structuurverwante kandidaten behouden blijven. Voor klasse 3 worden scaffold-disjoint en bron-disjoint holdouts gebruikt. Een klasse-3-test waarin de juiste structuur vooraf in de catalogus is geplaatst, meet alleen rangschikking binnen een vaste pool.

Iedere variant wordt gepaard tegen dezelfde bevroren baseline. Bootstrap-intervallen resamplen identiteiten of scaffoldclusters, niet afzonderlijke pieken. De paper toont voor elk resultaat de noemer, het aantal spectra, de bronmanifest-hash en de status `measured`, `proxy` of `unavailable`.

Een officieel leaderboardresultaat wordt uitsluitend als officiële score gerapporteerd. DEV-MRR, pool-MRR en voorbeeldtestresultaten blijven afzonderlijke metingen. Een klasse-indicator zonder verborgen waarheidslabel krijgt de status `LABEL_UNAVAILABLE`.

## 9. Stap 7: vrijgave en reproduceerbaarheid

Een modelversie kan pas worden vrijgegeven wanneer de volledige hidden-test-capable rerun 400/400 queries verwerkt, geen degradatiefallback gebruikt, alle kandidaten valideert, de bronpolicy passeert en een onafhankelijke bron- en outputcontrole heeft. De release bewaart notebookhash, codecommit, datasetversies, uitvoerhash, kandidaatstatistieken en AgentBus-claim.

Een verbetering wordt pas als inhoudelijke klassewinst beschreven wanneer de relevante klassemeting op een verse, gegroepeerde validatieset positief is en het interval nul uitsluit. Een officiële score is nodig voor een leaderboardclaim. De drie klassen mogen niet worden samengevoegd tot één gemiddelde wanneer één klasse geen kandidaatdekking heeft.

## 10. Wat de methode wel en niet concludeert

De methode geeft een gecontroleerde route van pieken naar kandidaatidentiteiten. Zij maakt zichtbaar of een fout ontstaat door ontbrekende kandidaatdekking, een slechte rangschikking of een onbetrouwbare fusiebeslissing. Zij levert geen bewijs dat een biologische pathway, een ouderstructuur of een documentatieprior de ware identiteit is. Zulke informatie is ondersteunend bewijs en blijft ondergeschikt aan de gemeten en voorspelde spectrale compatibiliteit.

Voor de huidige V39v-uitvoering werden 307.719 extra GNPS- en MassBank-spectra gelezen. Zij leverden 30 externe kandidaatidentiteiten voor drie van de 400 zichtbare queries, maar de vaste beslislaag wijzigde geen top-1- of top-25-rang. Dit is een gemeten nulbijdrage van deze laag. De officiële verborgen score blijft de enige geldige beoordeling van de inzending.
