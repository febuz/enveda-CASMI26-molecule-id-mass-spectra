# Vijfvoudige biologische inferentie met AlphaFold en expliciete bewijsafhankelijkheid

## Onderzoeksvraag en betekenis van vijfvoudige inferentie

In dit hoofdstuk werk ik uit hoe taxonomie, enzymkennis, eiwitstructuur, metabole netwerken en relaties tussen moleculaire schaalniveaus gezamenlijk kunnen bijdragen aan identificatie uit tandemmassaspectra. De vijf modules uit het BIO5-protocol zijn afzonderlijk schakelbare informatiekanalen. AlphaFold vormt een structurele kennisbron binnen dit systeem. Het is geen rechtstreeks spectrum-naar-moleculemodel en levert niet vanzelf vijf onafhankelijke voorspellingen van het juiste CASMI-antwoord.

De centrale onderzoeksvraag is conditioneel: welke biologische kenmerken verbeteren de rangorde nadat het bestaande chemische bewijs, de kandidaatruimte en reeds aanwezige documentatiekennis zijn vastgezet? Een tweede vraag is of die verbetering overblijft bij onbekende moleculen, ontbrekende organismemetadata en een andere verhouding tussen biologische groepen. Een goede beschrijving van een bekend natuurproduct beantwoordt die tweede vraag nog niet.

De in hoofdstukken 110 en 111 beschreven databanken bieden aanknopingspunten. De biologische modules M1 tot en met M5 krijgen hier echter een striktere scheiding. M1 behandelt taxonomie; M2 enzymen en orthologie; M3 daadwerkelijke structurele kenmerken; M4 metabole relaties; M5 getypeerde verbindingen tussen motieven, structuren en fragmentatie. Een laag met betrouwbare bronrelaties kan door meerdere modules worden gebruikt. Een module mag de uitvoer van een andere module niet stilzwijgend nodig hebben om zelfstandig te kunnen worden getoetst.

Eenvoudig uitgelegd: we vragen niet of meer biologie overtuigender klinkt. We vragen of dezelfde juiste molecule door aantoonbaar aanvullende informatie vaker hoger eindigt.

![Gegevensstromen van vijf modules. De pijlen zijn geen bewezen biologische causaliteiten.](figuren/h113_vijfvoudige_inferentie.png)

## De chemische referentie blijft vast

Voor attributie gebruiken we een bevroren referentie met dezelfde vragen, kandidaten, chemische kenmerken, scores en beslisregels. Productie-V17 is daarbij een concrete versie met productie-MLP en transformer. Zijn identiteit blijft behouden; een gewijzigde checkpointbundel is een andere evaluatievariant. De gecontroleerde varianten V17-FS en V17-FS-MLP moeten daarom afzonderlijk worden benoemd. De eerste gebruikt opnieuw uitgesloten modellen van de oorspronkelijke architecturen; de tweede gebruikt uitsluitend de uitgesloten MLP. Een score van de laatste variant bewijst geen numerieke pariteit met de ingediende V17.

Dit onderscheid geldt ook voor de eerste BIO5-diagnostiek. Het rapport noemt als referentie expliciet H2e_ens_spec op HX-00 DEV, niet productie-V17. Het is bruikbaar ontwikkelbewijs voor het mechanisme, maar geen rechtstreekse V18-versus-V17-bevestiging. Het onderzoeksregister moet de naam van de daadwerkelijke referentie dragen, ook wanneer een vereenvoudigde projectnaam anders suggereert.

De eerste vraag betreft uitsluitend herordening. Een module die nieuwe structuren toevoegt verandert ook de dekking van de kandidatenruimte. Die uitbreiding is een afzonderlijk onderzoeksspoor. Anders kunnen we niet vaststellen of een hogere score door beter rangschikken of door het beschikbaar komen van het juiste antwoord ontstaat.

## Een conditioneel probabilistisch model

Schrijf het spectrum en zijn toegestane meetmetadata als $x$, een kandidaatstructuur als $m$ en de beschikbare kennis als $K$. Latente biologische context bestaat uit taxonomische toestand $t$, enzymfamilie $e$, structurele toestand $s$ en metabole context $r$. Deze toestanden zijn bij een onbekende CASMI-query doorgaans niet rechtstreeks gemeten. Zij mogen niet worden ingevuld door de achteraf bekende juiste molecule op te zoeken.

Schrijf de gezamenlijke latente context compact als $z=(t,e,s,r,c)$, met $c$ de cross-scale relatie. Een algemeen conditioneel model is:

$$p_\theta(m,z\mid x,K)=\frac{q_0(z\mid m,K)}{Z_\theta(x,K)}\exp\left[S_0(x,m)+\sum_{j=1}^{5}\lambda_j\phi_j(x,m,z,K)\right].$$

Hier is $q_0$ een per kandidaat genormaliseerde referentieverdeling over de contexttoestanden, met een expliciete onbekende toestand wanneer broninformatie ontbreekt. Daardoor verandert een kandidaat met veel annotaties niet alleen door het aantal beschikbare contextrecords zijn nulmodelscore. Als alle $\lambda_j=0$, geeft marginalisatie weer een rangorde op $\exp(S_0)$; die is dezelfde als de chemische rangorde, met behoud van de afgesproken tie-break. $S_0$ is de vastgezette chemische score. De functies $\phi_j$ zijn getypeerde biologische kenmerken en $\lambda_j$ vooraf geleerde gewichten. De normalisator $Z_\theta$ loopt over de toegestane kandidaten en contexttoestanden. Dit is een log-lineair onderzoeksmodel; de vijf termen zijn niet zonder meer onafhankelijk gemeten log-likelihoods. Een betekenisvolle kansinterpretatie vereist bovendien aparte kalibratie.

De moleculaire rangschikking volgt uit marginalisatie:

$$p_\theta(m\mid x,K)=\sum_{t,e,s,r,c}p_\theta(m,t,e,s,r,c\mid x,K).$$

De sommatie is conceptueel belangrijk. Een onzekere organismepredictie mag niet worden vervangen door één schijnbaar zeker rijk. In een uitvoerbaar model kan zij worden benaderd met een beperkt aantal contexttoestanden, een sparse kennisgraaf of vooraf berekende embeddings. De benadering en haar kosten worden op ontwikkeldata gekozen.

Zonder querybiologie wordt $K$ vooral een kandidaatprior: nuttig voor natuurstoffen, maar geen nieuw spectraalsignaal. Een uit het spectrum voorspelde taxonomie is evenmin onafhankelijk bewijs.

## M1 taxonomische context en kandidaatprior

Taxonomische plausibiliteit kent twee verschillende implementaties. De sterke inferentiehypothese gebruikt een spectrum-only voorspelling $q_s(t\mid x)$ en vergelijkt die met de kandidaatannotatie $a(t,m)$:

$$\phi_{1S}(x,m)=\sum_t q_s(t\mid x)a(t,m).$$

De predictor krijgt alleen toegestane spectrum- en instrumentinformatie, wordt met identiteitsgroepen getraind en levert op TRAIN-OOF een voorspelling. Dit is de variant die een spectrumafhankelijke taxonomische hypothese test. Een kandidaat kan in meerdere rijken voorkomen; dat is een meervoudige annotatie, niet een label dat willekeurig tot één rijk moet worden teruggebracht.

De feitelijke BIO5-run gebruikte een andere, zwakkere maar uitvoerbare variant. Hij bouwde voor iedere query een consensusprofiel uit de taxonomie van de eerste vijftien kandidaten van de bevroren H2e-baseline. Kandidaatannotaties kwamen uit LOTUS/NPAtlas; elke kandidaat woog mee met $1/\log_2(r+1)$, waarbij $r$ de baseline-rang is. De profielvector werd genormaliseerd tot $q_r(t\mid x,C_0)$ en daarna tegen de taxonomie van iedere kandidaat afgezet:

$$q_r(t\mid x,C_0)\propto\sum_{m\in\operatorname{top15}(C_0)}\frac{a(t,m)}{\log_2(\operatorname{rank}_{C_0}(m)+1)},\qquad
\phi_{1R}(x,m)=\sum_t q_r(t\mid x,C_0)a(t,m).$$

Deze code gebruikt geen verborgen ware taxonomie van de query. Het blijft echter een **retrieval-conditioned prior**: dezelfde baseline-rangorde helpt eerst de queryconsensus vormen en wordt vervolgens opnieuw gerangschikt met die consensus. De meting toetst dus de samengestelde regel `baseline-top-15-consensus × kandidaat-taxonomie`, niet een zelfstandig spectrum-naar-taxonomieclassificatiemodel. Een algemene natuurstoffenprior kan een deel van het effect verklaren.

De juiste controles vergelijken M1-R met (i) een vaste prevalentie zonder queryspecifiek profiel, (ii) alleen kandidaatannotatie zonder top-15-consensus, (iii) een rang- en documentatiedeciel-gematchte verwisseling en (iv) M1-S, een identiteit- en bronveilige predictor die geen baseline-kandidaten als context gebruikt. Als M1-R wint maar M1-S niet, is het resultaat een bruikbare tweede-fase rerankheuristiek; het bewijst geen taxonomische herkenning rechtstreeks uit het spectrum. Ontbrekende kandidaatannotatie blijft onbekend en is geen negatief biologisch bewijs.

## M2 enzymatische rollen en orthologe families

M2 beschrijft gerichte relaties tussen moleculen, reacties, enzymen en functionele families. Een relatie bevat minstens de rol substraat of product, het reactie-ID, het enzym- of eiwit-ID, de bron, het bewijsniveau en de gebruikte versie. Een algemene aanwezigheid in een enzymdatabank is minder specifiek dan een gecureerde substraatrelatie.

Orthologie levert een hypothese over functionele verwantschap. Zij rechtvaardigt geen automatische overdracht van exacte substraatspecificiteit. Een verwante eiwitfamilie kan dezelfde globale reactiesoort ondersteunen terwijl een kleine verandering in de bindingsplaats tot een ander substraat leidt. Daarom moeten een orthologiecomponent en een gecureerde reactiecomponent afzonderlijk kunnen worden uitgeschakeld.

Een mogelijke score marginaliseert over plausibele enzymen:

$$\phi_2(x,m)=\sum_e q(e\mid x,K)\,a_{\mathrm{reactie}}(m,e).$$

Zonder gemeten eiwit- of genoomcontext is $q(e\mid x,K)$ een modelmatige hypothese of een algemene voorafverdeling. Het is geen waargenomen enzymprofiel van het monster. In een toekomstig laboratoriumonderzoek met werkelijk gemeten proteomics of genoomgegevens kan hetzelfde contract rijker worden gevuld. Die extra meetmodaliteit moet dan expliciet als uitbreiding van de taak worden vermeld.

WASP combineert Foldseek-proteoomvergelijking met annotatieoverdracht. In twintig industriële organismen rapporteren de auteurs betere verborgen-label-F1, annotaties voor 20–30% van ongekarakteriseerde eiwitten en kandidaten voor 75–100% van orphan reactions. Dit zijn eiwitfunctie-, geen spectraresultaten. Zonder query-organisme is EC/Rhea alleen een kandidaatprior. Toets op held-out organismen, families en moleculen; registreer de AFDB-cutoff (WASP gebruikte v4, 2024).

## M3 wat AlphaFold werkelijk toevoegt

M3 vraagt gekoppelde structuur, pocket en lokale confidence. AlphaFold 3 voorspelt complexen maar kan fouten maken in stereochemie, dynamiek en moeilijke targets; dit bewijst geen enzymfunctie.

Voor een pocket $\mathcal{P}$ kunnen lokale betrouwbaarheid, geometrische compatibiliteit en de kwaliteit van een gekoppeld structureel voorbeeld gezamenlijk worden onderzocht. Conceptueel:

$$\phi_3(m,e)=g\left(v_{\mathcal{P}},v_m,c_{\mathcal{P}},u_{\mathrm{koppeling}}\right).$$

Hier vertegenwoordigt $v_{\mathcal{P}}$ pocketkenmerken, $v_m$ kandidaatkenmerken, $c_{\mathcal{P}}$ lokale structurele confidence en $u_{\mathrm{koppeling}}$ onzekerheid over de relatie. De functie $g$ moet op TRAIN worden vastgelegd of geleerd. Zij is niet identiek aan de globale gemiddelde pLDDT van het eiwit.

AlphaFill projecteert liganden uit structurele templates op AlphaFold-modellen via sequentie- en structuurovereenkomst, met herkomst- en clashmetadata. In 28.619 transplantaten met 100%-identieke donorstructuur correleerden lokale RMSD en clashscore met lokale fout (Pearson $r=0.51$; 8.039 observaties). Dit helpt hypothesen op risico te rangschikken, maar een transplantaat bewijst geen binding in het monster en is geen onafhankelijk CASMI-bewijs (Hekkelman et al., 2023).

pLDDT meet lokale confidence; PAE relatieve domeinplaatsing. Geen van beide bewijst monsterherkomst, binding of generalisatie. Registreer de modelcutoff en screen sequentie- én structuurhomologie: BETA toont dat overlap met AlphaFold-training/templates evaluaties vertekent en zelfs optimale pLDDT-drempels verschuift (Dobson et al., 2025). Toets daarom op post-cutoff, familiegescheiden eiwitten.

Een zuivere ablatie houdt annotaties gelijk en schakelt alleen structuurkenmerken uit; zo meet zij structuurmeerwaarde.

De feitelijke BIO5-implementatie combineerde binnen M3 globale AlphaFold-confidence, AlphaFill-pocketkenmerken en een taxonomische alignmentscore. Die laatste gebruikt hetzelfde retrieval-conditioned $q_r$-profiel als M1. M1 en M3 krijgen in het huidige evidencebestand verschillende `family_id`-waarden. Dit is een gedeelde query-side afleiding en dus een afhankelijkheid tussen features; het is niet per se dezelfde waarneming, omdat M1 en M3 die queryvector tegen andere kandidaatannotaties vergelijken. De huidige familie-averaging ziet deze gedeelde invoer niet. Een M3-aan/uit-verschil is daarom geen zuivere AlphaFold-structurele ablatie; het betreft een samengestelde M3-featurebundel.

Eenvoudig uitgelegd: een scherp voorspelde sleutelvorm kan een bindingshypothese ondersteunen. Zij bewijst niet dat die sleutel in dit monster aanwezig is, dat zij daadwerkelijk bindt of dat de deur vervolgens de veronderstelde reactie uitvoert.

## Structurele confidence en thermodynamica

Een structurele confidence-score is geen bindingsvrije energie. Onder gespecificeerde condities geldt:

$$\Delta G^\circ=-RT\ln K.$$

Dit maakt pLDDT niet omzetbaar in $\Delta G$. Binding hangt ook af van protonatie, oplosmiddel, ionsterkte, temperatuur en conformationele toestand; een statische structuur legt die niet vast. Voor CASMI is gekalibreerde pocketcompatibiliteit een voorzichtiger eerste toets dan een affiniteitsclaim. Zonder querycontext blijft dit indirecte kandidaatprior, geen directe identificatie.

## M4 metabole netwerken onder massabeperkingen

Een metabole graaf bestaat uit getypeerde molecuul- en reactieknooppunten. Reacties zijn gericht en waar mogelijk stoichiometrisch gecontroleerd. Een pad kan biosynthetische nabijheid suggereren, maar hoog verbonden cofactoren kunnen vrijwel alles met alles verbinden. Het aantal paden is daardoor geen onbevooroordeelde waarschijnlijkheid.

Een te onderzoeken padscore is:

$$\phi_4(m)=\sum_{\pi\in\Pi(m)}\alpha^{|\pi|}\prod_{v\in\pi}\frac{c(v)}{1+\deg(v)},\qquad 0<\alpha<1.$$

De factoren dienen om onzekere, lange en door hubs gedomineerde paden te temperen. Deze formule is een hypothese, geen reeds gevalideerde biochemische wet. De graadcorrectie kan ook echte, belangrijke centrale metabolieten benadelen; daarom vergelijken we een gecontroleerde en een ongecontroleerde versie.

Een smal precursor-massavenster maakt het probleem specifiek. Veel enzymreacties veranderen de massa, zodat een éénstapsreactie weinig onderscheid tussen isomeren binnen hetzelfde venster hoeft te geven. Isomerases, massabehoudende omzettingen of tweestapspaden kunnen daar relevanter zijn. Nieuwe reactieproducten toevoegen hoort bij het afzonderlijke generatieonderzoek. Daar worden recall en rangschikking opnieuw uit elkaar gehouden.

## M5 getypeerde verbindingen tussen schaalniveaus

Het principe As Above, So Below krijgt hier een afgebakende betekenis: we onderzoeken of een expliciete relatie tussen niveaus voorspellend overdraagbaar is. Er wordt geen algemene zelfgelijkheid tussen eiwitten en kleine moleculen aangenomen. De relevante niveaus zijn bijvoorbeeld een atomaire subgraaf, een functioneel motief, een driedimensionale interactieomgeving, een enzymatische rol en een metabole context.

Een chemisch motief kan met een bepaalde fragmentatieroute verenigbaar zijn. Een pocket kan een interactiepatroon ondersteunen dat op dat motief aansluit. Beide verbindingen worden voorzien van een bron, richting, toepassingsgebied en onzekerheid. De samenstelling van zulke verbindingen wordt als een gedeeltelijke mapping onderzocht, niet als een universele één-op-één vertaling.

Een contrastieve leerdoelstelling kan positieve, ondersteunde relaties vergelijken met chemisch en bibliografisch gematchte negatieve relaties. Daarbij moeten de evaluerende molecuulidentiteiten en hun directe kennisrelaties uit de training blijven. Zonder die uitsluiting kan een netwerk bekende relaties opslaan terwijl het lijkt een algemene brug tussen schaalniveaus te hebben geleerd.

Een belangrijke controle verwisselt mappings binnen massabereik, documentatieklasse en structurele complexiteit. Als de echte mapping niet beter is dan die controle, ontbreekt bewijs dat het veronderstelde cross-scale verband iets toevoegt. Een mooie graaf is geen vervanging voor deze toets.

## Waarom vijf termen geen vijf onafhankelijke bewijzen zijn

Taxonomie kan uit dezelfde publicatie komen als een enzymannotatie. De enzymannotatie kan weer de reden zijn waarom een AlphaFold-model of een ligandtransplant is geselecteerd. Het metabole pad kan uit precies dezelfde reactie zijn afgeleid. Vijf bronnenbestanden kunnen zo één oorspronkelijk feit vertegenwoordigen.

De implementatie kent daarom een evidencefamilie $f$ toe aan relaties met dezelfde oorsprong. Een conservatieve score boven de baseline is:

$$S_A(x,m)=S_0(x,m)+\sum_f\frac{1}{|A_f|}\sum_{j\in A_f}\beta_j u_{jf}(x,m),$$

waar $A$ de actieve modules bevat en $A_f$ de actieve modules die familie $f$ gebruiken. De som loopt uitsluitend over families met $|A_f|>0$; een familie zonder actieve bijdrage levert nul. Binnen een module worden herhaalde records eerst samengevat. Een gedeelde familie wordt daarna gemiddeld in plaats van voor iedere kopie nogmaals opgeteld. Deze regel is een reproduceerbare keuze om duplicatie te begrenzen; zij bewijst geen onafhankelijkheid tussen de overblijvende families.

### Software-interventies en een afgebakend effect

Voor deze factorproef is een causaal diagram vooral een kaart van de software-afhankelijkheden. Het beschrijft geen biologische oorzaak-gevolgketen in het monster. De huidige M1-consensus volgt uit de bevroren baselinekandidaten en hun annotaties:

$$q_r=f(C_0,A_{tax}).$$

De twee BIO5-bijdragen kunnen dan schematisch worden geschreven als:

$$\phi_{1R}(x,m)=g(q_r,a_{tax}(m)),\qquad \phi_{3}(x,m)=h(q_r,a_{AF}(m),a_{AFill}(m)).$$

Hier is $C_0$ de gerangschikte kandidaatset, $A_{tax}$ de beschikbare taxonomieannotaties, en $a_{AF}$ en $a_{AFill}$ respectievelijk model- en pocketkenmerken. Dezelfde afgeleide $q_r$ komt dus terug in de M1-score en in een deel van M3. AlphaFold- en AlphaFill-kenmerken zijn aanvullende featurebronnen, maar maken de hergebruikte taxonomiescore niet onafhankelijk. Populariteit en documentatiediepte beïnvloeden bovendien welke annotaties en structuurrelaties beschikbaar zijn. Het diagram maakt die gedeelde invoer en het onderscheid tussen scorevorming en uitkomstmeting zichtbaar.

![Computationele afhankelijkheden in de BIO5-factorproef. De pijl van de ontwikkeluitkomst naar maskselectie markeert selectie op hergebruikt DEV; het diagram stelt geen biologische causaliteit voor.](figuren/h113_causale_afhankelijkheden.png)

Een schakelaar is een software-interventie op een vaste rangschikker. Voor een vooraf vastgelegde queryverzameling $Q$, kandidaatpool $C_0$ en actieve moduleverzameling $A$ definieer:

$$V_Q(A)=\frac{1}{|Q|}\sum_{i\in Q}\frac{\mathbf{1}[r_i(A)\leq 25]}{r_i(A)},\qquad \Delta_j(A)=V_Q(A\cup\{j\})-V_Q(A).$$

$r_i(A)$ is de rang van de juiste identiteit in de kandidaatpool; als zij buiten de eerste 25 valt of ontbreekt, is haar bijdrage nul. Deze paired delta schat de invloed van het aan- of uitzetten van module $j$ **binnen dit systeem, deze kandidaatpool, deze gewichten en deze steekproef**. Zij schat niet het natuurlijke causale effect van taxonomie, een enzym of een eiwitstructuur. Wanneer modules een bron of afgeleide feature delen, is $\Delta_j(A)$ bovendien conditioneel op de andere actieve modules en hun huidige implementatie.

De beste van 32 maskers kiezen en op dezelfde 750 query-/klassepanelen rapporteren gebruikt de ontwikkeluitkomst tweemaal: eerst voor selectie, daarna als schatting. Daardoor kan de geselecteerde score optimistisch zijn, zelfs met vaste modulegewichten. Een volgende bevestiging moet de identiteit en de hele bronfamilie buiten de selectiefold houden: de maskers en alle hyperparameters worden in binnenste TRAIN-OOF-folds gekozen; één vooraf vastgelegde kandidaat wordt daarna op buitenste molecuulidentiteiten beoordeeld. Bootstrap en betrouwbaarheidsintervallen resamplen op identiteit en bronfamilie, niet op losse panelrijen. MRR@25 en top-1 blijven uitkomsten; kandidaatdekking wordt daarnaast apart gerapporteerd zodat een betere rangschikking niet wordt verward met het beschikbaar komen van de juiste structuur.

Eenvoudig gezegd: als dezelfde taxonomische inschatting eerst uit baselinekandidaten wordt gemaakt en daarna in twee modules wordt gebruikt, meet een module-uit-schakelaar de waarde van die samengestelde route. Hij bewijst niet dat er twee onafhankelijke biologische aanwijzingen zijn.

Andere aggregaties, bijvoorbeeld een gezamenlijk geleerde rangschikker met regularisatie, blijven mogelijke vervolgproeven. Zij worden tegen dezelfde bronfamilies en dezelfde gesloten toets vergeleken. Geen aggregatieregel kan door slechte provenance ontbrekende onafhankelijkheid terugbrengen.

### Een afhankelijkheidsbewuste factorrepresentatie

De vijf modules zijn vijf vragen aan de kennisbasis, geen vijf onafhankelijke sensoren. Om dit onderscheid in de software af te dwingen, leggen we ieder bewijsrecord vast als een getypeerde relatie:

$$r=(m,j,c,s,v,t,\ell,\epsilon,q,\mathcal{P}),$$

waar $m$ de molecuulidentiteit is, $j$ de module, $c$ het claimtype, $s$ de directe bron, $v$ de gegevens- en pipelineversie, $t$ de datum of releasegrens, $\ell$ de licentie, $\epsilon$ de evaluatie-exposureklasse, $q$ de vooraf gedefinieerde bewijskwaliteit en $\mathcal{P}$ de verzameling ouderrecords. Een relatie kan meer dan één ouder hebben. Dezelfde publicatie die een enzym koppelt aan een soort en een AlphaFold-model wordt niet daardoor drie nieuwe biologische waarnemingen.

De huidige executable `rerank.py` accepteert alleen `query_id`, `candidate_key`, `module_id`, `relation_id`, één `family_id`, één `source_id`, `raw_score` en `confidence`. Zij controleert geen meerdere ouder-ID's, bronrelease, licentie of exposureklasse. De bredere velden hieronder vormen het **doelschema voor lineage**, niet een claim dat het huidige reranker deze metadata al uitvoert of afdwingt. De huidige run kan daarom niet aantonen dat alle gedeelde afhankelijkheden in de vijf bronnen correct zijn gededupliceerd.

Representatie in een lineagegraaf maakt de afhankelijkheid zichtbaar. Twee records zijn aan elkaar verwant als zij hetzelfde primaire experimentele resultaat erven of als het ene record deterministisch uit het andere is afgeleid. De graaf mag niet automatisch twee claims samenvoegen enkel omdat zij dezelfde databank gebruiken: een databank kan onafhankelijke experimenten bevatten. De groepering steunt daarom op record-ID's, verwijzingen naar primaire artikelen, structurele sjablonen en bewerkingsstappen, met een conservatieve categorie `provenance_uncertain` wanneer afkomst niet kan worden vastgesteld. Dit is controleerbaarder dan een enkele ongedocumenteerde bronbonus.

Een relatie met meerdere ouders is een hyperedge in deze graaf. Als de score uit afzonderlijke bewijscomponenten kan worden ontleed, krijgt elke component een eigen, herleidbare bijdrage. Als dat niet kan, wordt de samengestelde factor als één afhankelijk geheel behandeld en in de bijbehorende ablaties samen aan- of uitgezet. Hem willekeurig één bronfamilie geven is geen geldige oplossing: dan blijft gedeeld bewijs via een andere ouder onzichtbaar.

![Schematisch gegevensmodel voor bronrelaties, afleidingen en aggregatie. Het schema illustreert het lineagecontract; het beweert geen concrete BIO5-recordkoppeling.](figuren/h113_bewijs_lineage.png)

Voor een bewijsfamilie $f$ en actieve verzameling modules $A$ definiëren we eerst een gedempte samenvatting:

$$\psi_f^{(A)}(x,m)=\frac{\sum_{r\in f,\,j(r)\in A}w_r u_r(x,m)}{\sum_{r\in f,\,j(r)\in A}w_r},\quad \text{als de noemer positief is},$$

waar $u_r$ de richting en sterkte van een vooraf toegestane relatie weergeeft en $w_r$ een op TRAIN vastgezette kwaliteitsweging is. Exact gekopieerde records tellen binnen de familie dus niet opnieuw mee. Een ontbrekende relatie levert geen negatieve score op: zij betekent dat de kennisbasis hier geen uitspraak geeft. Een expliciete tegenstrijdige meting krijgt een apart claimtype en kan wel tegengesteld bewijs leveren.

De samenvatting krijgt vervolgens een noveltycorrectie voor bekende dekking en bekendheid:

$$\widetilde\psi_f=\psi_f^{(A)}-\widehat{\mathbb{E}}_{\mathrm{TRAIN}}[\psi_f^{(A)}\mid S_0,\,d,\,c_f,\,b_f],$$

met $d$ de documentatiegraad, $c_f$ de brondekking en $b_f$ de chemische of biologische stratum. Een praktische scorehypothese is:

$$S_A(x,m)=S_0(x,m)+\sum_{f:\,|A_f|>0}\beta_f\widetilde\psi_f(x,m)+\sum_{(f,g)\in\mathcal{I}_A}\theta_{fg}\widetilde\psi_f(x,m)\widetilde\psi_g(x,m).$$

De eerste som waardeert bronfamilies; de tweede kan alleen vooraf benoemde interacties bevatten. De parameters $\beta_f$ en eventuele $\theta_{fg}$ worden uitsluitend op molecule- en bronveilige TRAIN-folds geleerd. Voor kleine panels worden interactiegewichten sterk naar nul geregulariseerd. Als het aantal onafhankelijke identiteiten ontoereikend is, wordt de interactiesom weggelaten in plaats van met veel panelrijen een schijnbaar precieze cross-term te fitten. De eerder gebruikte vaste modulegewichten blijven de huidige BIO5-diagnostiek beschrijven; deze afhankelijkheidsbewuste formule is een nieuwe, nog te toetsen methode.

Een controleerbaar record heeft minimaal deze auditvelden:

| Veld | Vraag die het beantwoordt |
| --- | --- |
| Molecuul-ID en structurele normalisatie | Op welke exact genormaliseerde structuur slaat de relatie? |
| Claimtype, richting en organismen/context | Wat wordt verbonden en in welke richting? |
| Primaire bron-ID en bronrelease | Waar komt het oorspronkelijke bewijs vandaan en wanneer was het beschikbaar? |
| Afleidingsstappen en voorouder-ID's | Welke andere records delen dezelfde bewijsketen? |
| Model/checkpoint en parameterhash | Welke berekening produceerde het afgeleide kenmerk? |
| Trainings- en evaluatie-exposure | Was deze identiteit of bron in een ontwikkelfold aanwezig? |
| Licentie, confidence en missingness-code | Mag het record worden gebruikt, hoe onzeker is het en waarom ontbreekt het anders? |

Deze tabel is tegelijk een business glossary en een technische contracttest. Een relation row zonder primaire bron, versie, licentie of lineage wordt niet stilzwijgend als volledig bewijs geaggregeerd. De toegestane fallback is een expliciet onvolledige status met nul bijdrage, niet een verzonnen zekerheid.

### Marginaliseren over vijf onzekerheidskanalen

De kandidaatposterior moet ook onzekerheid over de biologische context en over de betrouwbaarheid van afgeleide bronnen meenemen. Definieer $h=(t,e,s,r,c)$, waarbij $c$ de cross-scale koppeling is. De gezochte grootheid is dan:

$$p(m\mid x,K)=\sum_h\int p(m,h,\omega\mid x,K)\,d\omega,$$

waar $\omega$ de onzekere module- en bronbetrouwbaarheid bevat. In een groot systeem kan deze integraal benaderd worden met bootstrapmodellen waarin hele bronfamilies of moleculeclusters worden geresampled. Records binnen één artikel moeten samen bewegen; ze onafhankelijk per rij resamplen zou de werkelijke onzekerheid onderschatten.

Voor query $i$ en kandidaat $m$ levert elk bootstrapmodel een rang $r_{i,m}^{(b)}$. Naast gemiddelde MRR volgen we daarom per stratum de rangspreiding, het aandeel modellen dat de kandidaat in de top-25 houdt en de gevoeligheid van de chemische topkandidaat. Een kandidaat die alleen bij één bronfamilie sterk stijgt, verschilt van een kandidaat die onder veel onafhankelijke source-family resamples stabiel blijft. Deze stabiliteit is een aanvullende robuustheidsmaat; zij vervangt geen labels en wordt niet als nauwkeurigheid gepresenteerd.

Een onzekerheidsafhankelijke biologische correctie kan worden onderzocht als:

$$S_{\mathrm{gated}}(x,m)=S_0(x,m)+a(x,m)S_{\mathrm{bio}}(x,m),\quad 0\le a\le 1,$$

waar $a$ alleen uit vooraf kalibreerbare bronkwaliteit, onafhankelijke familiecoverage en modelonzekerheid volgt. Het is geen functie van de verborgen juiste identiteit. De gate zelf moet binnen TRAIN worden geleerd en op een apart ontwikkelpanel worden vastgezet; anders wordt onzekerheid een nieuwe validatieset-tuner. Bij afwezige of onbetrouwbare biologische informatie wordt $a$ klein en valt de rangorde terug naar de chemische baseline.

### Redundantie-index en leerbare rangschikking

Per query nemen we de vijf OOF-scorecontrasten tussen de juiste structuur en chemisch gematchte decoys. Noem hun TRAIN-OOF-correlatiematrix $R$ en de vaste, niet-negatieve modulegewichten $w$ (som één). De redundantie-index is $n_{eff}=1/(w^T Rw)$. Bij gelijke gewichten en onderlinge correlatie $\rho$ wordt dit $5/(1+4\rho)$: $\rho=0,8$ geeft 1,19; $\rho=0$ geeft 5. Dit bewijst geen onafhankelijke metingen; documentatie en query's correleren ook. Schat $R$ met shrinkage op identiteitsgegroepeerde TRAIN-OOF-contrasten; bron-lineage blijft leidend.

Een vervolg-ranker kan de chemische score als vaste offset behouden: $P(m^+\succ m^-\mid x)=\sigma(\Delta S_0+\sum_f\boldsymbol{\beta}_f^T\Delta\mathbf{u}_f)$, met groepspenalty $\lambda\sum_f\lVert\boldsymbol{\beta}_f\rVert_2$. Dit is de RankNet-benadering (Burges et al., 2005). De paarwaarschijnlijkheid is geen identificatiekans; fit binnen TRAIN-OOF en evalueer buiten folds met MRR@25 en top-1.

### Uitvoerbare vijfstapsprocedure

De conceptuele vijfvoudige inferentie wordt in de volgende volgorde uitgevoerd. De volgorde organiseert berekening en audit, maar is geen claim dat de natuur deze stappen causaal in die volgorde uitvoert.

1. **Bevries de chemische referentie.** Normaliseer het spectrum volgens de gepinde pipeline, maak de toegestane kandidaatset en bewaar $S_0$, de versie en hashes.
2. **Maak onzekere contextvoorstellen.** M1 levert een verdeling over taxonomische context; M2 levert plausibele reactie- en enzymfamilies. Onbekend blijft een expliciete waarde.
3. **Beoordeel structurele steun.** Koppel het eiwit via versievaste UniProt/EC/Rhea-relaties; registreer model-, database- en cutoffversie en screen sequentie- plus structuurhomologie. Behandel pLDDT, PAE en interfaceconfidence als aparte maten. Noteer bij AlphaFill donorherkomst en clashsignalen als afgeleide hypothese, nooit als experimentele binding. Evalueer de M3-meerwaarde met familiegescheiden, post-cutoff-eiwitten.
4. **Voeg reactionele en cross-scale relaties toe.** M4 controleert richting, stoichiometrie en massaverandering; M5 verbindt alleen vooraf gedefinieerde motief-, fragment- en pocketclaims met lineage en negatieve controles.
5. **Vouw afhankelijke bronnen samen en marginaliseer.** Records worden in bewijsfamilies geaggregeerd, de correcties worden op TRAIN-geleerde parameters toegepast en de kandidaatposterior wordt over context en brononzekerheid gemarginaliseerd. De uitvoer bewaart baseline-score, biologische score, actieve families en onzekerheidsdiagnostiek naast de uiteindelijke volgorde.

Voor ieder van deze vijf stappen bestaat een afzonderlijke aan/uit-schakelaar. Daarnaast registreert de uitvoer of een score uit een rechtstreekse spectrumwaarneming, een databasefeit, een modelvoorspelling of een afgeleide relatie komt. Daarmee kan een reviewer precies zien of een verbetering door spectrale herkenning, brede bekendheid van het molecuul of een structurele hypothese werd veroorzaakt.

## Documentatie als gemeenschappelijke verstorende factor

Een veel onderzocht molecuul heeft vaker een taxonomielabel, enzymrelatie, structuurverwijzing en pathwayvermelding. Het bestaande V17 bevat al een documentatieprior. Een biologische module kan daardoor bestaande bekendheid opnieuw belonen.

Als aanvullende diagnostiek kan een TRAIN-model de verwachte modulewaarde op basis van massa, documentatie, annotatiedekking en bron schatten. We onderzoeken dan het residu:

$$\widetilde\phi_j=\phi_j-\widehat{\mathbb{E}}_{\mathrm{TRAIN}}\left[\phi_j\mid d,\mathrm{massa},\mathrm{dekking},\mathrm{bron}\right].$$

Hier is $d$ de documentatiemaat. De vergelijking van ruwe en geresidualiseerde kenmerken helpt vaststellen of een effect vooral met bekendheid samenhangt. Residualiseren is geen volledige causale correctie en kan ook relevante biologische informatie verwijderen. Daarom worden beide uitkomsten en hun aannames gerapporteerd.

## Een eenvoudig rekenvoorbeeld

Neem twee hypothetische isomeren met dezelfde precursorcompatibiliteit. Kandidaat A heeft chemische score 2,10 en kandidaat B 2,05. Een vooraf bevroren biologische bijdrage van 0,01 voor A en 0,08 voor B zou de volgorde omkeren: 2,11 tegenover 2,13. Als B de juiste structuur is, verandert de reciprocal rank van een half naar één. Als A juist is, verslechtert de score even sterk.

Het voorbeeld laat zien waarom biologische plausibiliteit geen vrijblijvende versiering is: zij kan een goed chemisch antwoord verdringen. Het bewijst geen geschikte gewichtsgrootte en geen verwachte gemiddelde winst. De gewichten komen uit TRAIN-OOF en blijven tijdens evaluatie vast.

## Factoriële attributie en causale grenzen

Vijf schakelaars geven $2^5=32$ configuraties. Het effect van module $j$ alleen is $v(\{j\})-v(\varnothing)$, waarbij $v$ de MRR op dezelfde vragen en kandidaten is. De interactie tussen twee modules luidt:

$$I_{ij}=v(\{i,j\})-v(\{i\})-v(\{j\})+v(\varnothing).$$

Een positieve interactie betekent dat de combinatie in dit systeem meer oplevert dan de afzonderlijke wijzigingen samen. Zij bewijst niet dat twee biologische mechanismen in de natuur causaal samenwerken. Het betreft een interventie in software op een specifieke dataset.

Met alle configuraties kan een exacte Shapley-attributie worden berekend. Laat $\mathcal{A}_j$ alle deelverzamelingen zonder module $j$ bevatten, schrijf $A+j$ voor het toevoegen van module $j$ en definieer $\omega_k=k!(4-k)!/5!$. Dan geldt:

$$\varphi_j=\sum_{A\in\mathcal{A}_j}\omega_{|A|}\left[v(A+j)-v(A)\right].$$

De bijdragen tellen op tot het verschil tussen alle modules aan en alle modules uit. Een module kan afzonderlijk vrijwel neutraal zijn en toch bijdragen in combinaties. De attributie hangt af van de gekozen implementaties, kandidaatpool en gewichten. Een negatieve bijdrage is een bruikbare falsificatie van die moduleversie, geen algemeen oordeel over een heel biologisch vakgebied.

## De eerste ontwikkelmeting begrenst de theorie

Het bewaarde BIO5-rapport van 24 november evalueert 32 maskers op hergebruikt HX-00 DEV. De baseline is H2e_ens_spec. Het rapport vermeldt 750 query-/klassepanelen; die mogen niet zonder identiteitscontrole als 750 onafhankelijke moleculen worden geteld. De vijf vaste modulegewichten zijn ieder 0,06. Dit is ontwikkelonderzoek, geen onaangeraakte bevestiging of officiële leaderboardmeting.

| Configuratie | Gewogen MRR | Verschil met baseline | Gewogen top 1 |
| --- | ---: | ---: | ---: |
| Alle modules uit | 0,343661 | 0 | 0,297333 |
| M1-R retrievalconsensus | 0,344094 | ongeveer +0,000433 | 0,297333 |
| M1-R plus M2 plus M3-bundel | 0,344272 | +0,000611 | 0,297333 |
| Alle vijf modules | 0,343367 | −0,000294 | 0,295667 |

De Colab-v2-run gebruikte dezelfde HX-00-evaluatie en rerankerhash als v1; het is dus geen onafhankelijke replicatie. M3-rijen stegen van 565 naar 638. Masker `11100` bleef op MRR +0,000611 (puntgewijs 95%-interval 0,000157–0,001194); top-1 bleef gelijk. Het interval is niet selectiegecorrigeerd.

De netwerkkoppeling is een aparte labelconcordantiemeting. De 2.790 labels delen organismen, releases en publicaties; ze zijn geen onafhankelijke validatieproeven.

| Netwerkbuild | NP-bibliotheek | AF-gelinkte moleculen | Dubbel gelabeld | Rijklabels gelijk | Match (%) |
|---|---:|---:|---:|---:|---:|
| BIO5 v2: LOTUS + NPAtlas tegen AlphaFold DB v6 | 478.914 | 6.861 | 2.790 | 2.299 | 82,40% |

De 82,40% is alleen agreement tussen kingdomlabels, geen nauwkeurigheid van onbekende-sampletaxonomie, spectra-identificatie of enzymfunctie. De eerdere LOTUS-only build had andere filters en een andere unie: 1.704/2.432 (70,07%). Die percentages zijn niet vergelijkbaar als modelwinst. Ook zijn 638 M3-rijen geen 638 onafhankelijke eiwitten.

Een codecontrole verfijnt wat deze verschillen betekenen. In `run_bio5_factorial_dev.py` wordt het queryprofiel voor M1 opgebouwd uit de top-15 H2e-baselinekandidaten met LOTUS/NPAtlas-taxonomie, gewogen naar baseline-rang. M3 gebruikt hetzelfde profiel opnieuw in zijn `tax_align`-term, naast AlphaFold-confidence en AlphaFill-pocketkenmerken. De M1- en M3-relaties krijgen verschillende familie-ID's (`fam_m1_taxonomy` en `fam_m3_alphafold_3d`), terwijl de huidige `rerank.py` daardoor beide bijdragen kan optellen. Het lineagecontract in deze versie heeft geen ouder-ID waarmee de gedeelde invoer zichtbaar wordt.

De maskers beschrijven deze featurebundels, maar isoleren geen vijf onafhankelijke kanalen. M1 is retrieval-conditioned; M3 hergebruikt een deel van dezelfde taxonomische signalering. De +0,000611 voor `11100` is dus geen geïsoleerd AlphaFold-effect of bewijs voor onafhankelijke M1/M3-bijdragen. De bootstrap dekt afhankelijkheid en selectie uit 32 maskers niet.

Splits M3 in globale modelkwaliteit, pocket/AlphaFill-kenmerken en tax-align. Noem de pocketfeature $u_3$ en cross-fit $u_{3\perp}^{(-k)}=u_3-\hat f_{-k}(u_1,u_2,q_r,d,a)$, met $d$ voor documentatiediepte en $a$ voor bronbeschikbaarheid. Groepeer folds op molecule én eiwitfamilie; fit $\hat f$ alleen op TRAIN-OOF. Voeg $u_{3\perp}$, niet het ruwe $u_3$, toe aan de vaste kandidaat-ranker. Vergelijk met de volledige feature en familie-interne permutatie; rapporteer MRR, top-1 en kalibratie. Dit meet conditionele voorspelbijdrage, geen causaal effect. Voor M1 blijven de drie priorcontroles nodig.

De v2-Shapleybijdragen zijn M1 +0,000463, M2 +0,000027, M3 +0,000034, M4 +0,000015 en M5 −0,000834. Dit zijn featurebundel-attributies; gedeeld $q_r$ maakt M1/M3 niet onafhankelijk. M5 faalt zijn verwisselde-mappingcontrole en toont geen cross-scale doorbraak.

De `protein-only`-controle is feitelijk een vaste placeholder (`raw_score=confidence=0.50`), geen aparte sequentie-feature. De −0,000028 (interval omvat nul; drie panelen veranderd) vergelijkt dus de M3-bundel met een constante score, geen structuur met een gelijkwaardige eiwitbasis. Het is geen AlphaFold-ablatie. De M4 éénstapsproef is neutraal; productieverbetering is niet aangetoond.

![Beschrijvende Shapley-attributie uit het bewaarde ontwikkelrapport. Een onzekerheidsinterval per bijdrage is niet beschikbaar.](figuren/h113_bio5_shapley.png)

## Toetsbare vervolghypothesen en verder onderzoek

H1 vraagt of voorspelde taxonomische context meer oplevert dan een constante contextprior. H2 vergelijkt gecureerde enzymrelaties met orthologie-overdracht, met gelijk gehouden brondekking. H3 houdt eiwitannotatie constant en test de afzonderlijke bijdrage van structurele kenmerken. H4 vergelijkt massabehoudende netwerkrelaties en gecontroleerde tweestapspaden met generieke nabijheid. H5 vereist dat echte getypeerde mappings hun chemisch en bibliografisch gematchte negatieve controle verslaan.

Voor iedere hypothese worden de eindpunten, kandidaatpool, gewichten en upstream uitsluitingen vooraf vastgelegd. Onzekerheid wordt per molecuulidentiteit geresampled. Strata naar organismefamilie, chemische scaffold, bron, massa, polariteit en documentatie moeten zichtbaar blijven. Een ontbrekende structurele referentiewaarde wordt niet als nulmeting van affiniteit behandeld.

Een zuivere herordening verandert de onderliggende vingerafdrukvoorspellingen niet. Zij mag daarom geen verlaging van vingerafdruk-RMSE claimen. Verandert een module het fingerprintmodel zelf, dan wordt dat een apart experiment met dezelfde structurele referentiedoelen. MRR, top-1 en robuustheid beantwoorden andere vragen dan die RMSE.

De verdere ontwikkeling concentreert zich op informatie die werkelijk ontbreekt: betrouwbare querycontext, structureel specifieke relaties, gecontroleerde netwerkpaden en nieuwe motief-fragmentkoppelingen. AlphaFold kan daarbij een belangrijke bron zijn. Of de bijdrage groot genoeg is om een ingewikkelder systeem te rechtvaardigen, blijft een empirische onderzoeksvraag.

## Bronnen en reproduceerbare artefacten

Abramson et al. (2024), Accurate structure prediction of biomolecular interactions with AlphaFold 3, Nature 630, 493–500. DOI https://doi.org/10.1038/s41586-024-07487-w. Gebruikt voor de algemene interactiemodellering en beperkingen; niet als bewijs voor eigen CASMI-prestaties.

AlphaFold Protein Structure Database, FAQ, https://alphafold.ebi.ac.uk/faq, geraadpleegd op 24 november 2026. Confidence-uitvoer en modelinterpretatie. Hekkelman, M. L., de Vries, I., Joosten, R. P. & Perrakis, A. (2023), AlphaFill: enriching AlphaFold models with ligands and cofactors, Nature Methods 20, 205–213. DOI https://doi.org/10.1038/s41592-022-01685-y. Gebruikt voor de transplantmethode, herkomstmetadata, validatie-indicatoren en beperkingen. Dobson, L. & Tusnády, G. E. (2025), Regularly updated benchmark sets for statistically correct evaluations of AlphaFold applications, Briefings in Bioinformatics 26(2), bbaf104. DOI https://doi.org/10.1093/bib/bbaf104. Burges, C. et al. (2005), Learning to rank using gradient descent, Proceedings of ICML, 89–96. DOI https://doi.org/10.1145/1102351.1102363. Gebruikt als methodische basis voor probabilistische paarvoorkeuren; niet als bewijs voor BIO5-prestatie. Del Missier, G., Shabestary, K. & Ledesma-Amaro, R. (2026), WASP: a pipeline for functional annotation prediction based on AlphaFold structural models, Nature Communications 17, 9156. DOI https://doi.org/10.1038/s41467-026-75956-z. Geïnterpreteerd als eiwitannotatie, niet als spectra-identificatiebewijs.

Primaire projectartefacten: `experiments/biology_modules_20261124/PROTOCOL.md`, `rerank.py`, `experiment_manifest.json` en `adapters/run_bio5_factorial_dev.py`; de eerste run in `reports/bio5_factorial_dev_20261124/out/bio5_factorial_dev_report.json`; de opgeschaalde run in `reports/bio5_factorial_v2_colab_20261124/out/bio5_factorial_dev_report.json` en `casmi26-bio5-factorial-dev.log`; de relatie-unie en herkomst in `reports/bio5_colab_scaled_20261124/network_bridge_summary.json` en `reports/bio5_factorial_v2_colab_20261124/bio5_v2_reconciliation.json`; het seed-audit in `reports/bio5_m234_evidence_20261124/out/bio5_m234_audit.json`; en het provenance-contract in `experiments/checkpoint_guard_20261124/README.md`. Dit zijn interne ontwikkelartefacten, geen onafhankelijke leaderboardtoets. Bronhashes en de renderingsnapshot staan in de metadata bij dit hoofdstuk.
