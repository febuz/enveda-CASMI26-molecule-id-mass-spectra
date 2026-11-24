# Waarom hybride identificatie nauwkeuriger en efficiënter kan worden

**Waarom meerdere modellen soms helpen**

Denk aan twee onderzoekers die dezelfde moeilijke spectra beoordelen. Hun samenwerking helpt vooral als zij verschillende fouten maken. Twee modellen die telkens hetzelfde verkeerde molecuul kiezen, leveren samen weinig nieuwe informatie. Een extra model kan ook trager zijn dan zijn kleine winst rechtvaardigt.

We onderzoeken daarom drie afzonderlijke mogelijkheden: voorspellingen combineren, een goedkoper model van een duurder model laten leren, of alleen moeilijke queries extra laten berekenen. De theorie hieronder geeft voorwaarden voor mogelijke winst. De winst en de totale rekentijd moeten vervolgens op dezelfde bevroren queries worden gemeten.

## Centrale onderzoekshypothese

De onderzoekshypothese is dat een systeem met chemische kandidaatgeneratie, gespecialiseerde voorspellers, een compacte neurale student en een gemeten beslisbeleid een gunstiger verhouding tussen identificatiekwaliteit en rekentijd kan bereiken dan één onveranderlijke scoringsroute. Het mechanisme is niet uitsluitend meer modelcapaciteit. De verwachte meerwaarde ontstaat wanneer verschillende componenten aanvullende informatie benutten, fouten op andere moleculen maken en alleen worden aangeroepen wanneer hun verwachte rangwinst hun kosten rechtvaardigt.

Deze formulering onderscheidt drie prestaties. Statistische superioriteit betekent betere voorspellingen op een vooraf gekozen onafhankelijke populatie. Computationele superioriteit betekent lagere gemeten kosten bij een vooraf afgesproken kwaliteitsgrens. Een betere kwaliteit-kostenverhouding kan ook bestaan wanneer de nauwkeurigheid gelijk blijft en de benodigde berekening daalt. Geen van deze prestaties volgt automatisch uit het gebruik van een neuraal netwerk, een LLM of reinforcement learning. De onderbouwing hieronder geeft voorwaarden en falsifieerbare mechanismen; zij is geen reeds bewezen CASMI-resultaat.

## Eerst dekking en daarna discriminatie

Laat C de gebeurtenis zijn dat de juiste metric-identiteit in de kandidaatset voorkomt. Voor de wederkerige rangbijdrage geldt exact

$$
\mathbb E[RR]=P(C)\,\mathbb E[RR\mid C],
$$

omdat RR nul is als de juiste identiteit ontbreekt. De kandidaatgenerator bepaalt mede de eerste factor; de rangschikker beïnvloedt vooral de tweede. Een nieuwe encoder kan geen antwoord bovenaan zetten dat nooit wordt aangeboden. Omgekeerd helpt een veel grotere kandidaatset alleen als de correcte toevoegingen opwegen tegen extra verwarrende isomeren en extra berekening.

Een uitsluitend rekenkundig voorbeeld: een systeem met kandidaatdekking 0,80 en conditionele MRR 0,50 heeft totale MRR 0,40. Een uitbreiding naar dekking 0,90 met verslechterde conditionele MRR 0,43 levert 0,387. Meer chemische kandidaten kunnen dus een lager eindresultaat geven. Dit is een illustratie, geen eigen meetresultaat. Het motiveert een gezamenlijke ablatie van generator, prefilter en rangschikker.

## Aanvullende representaties als mogelijke informatiebron

Een bibliotheekscore meet overeenkomst met eerder gemeten fragmentatie. Een fingerprintencoder voorspelt structurele eigenschappen vanuit een spectrum. Een voorwaarts model vraagt of een aangeboden structuur de waargenomen fragmenten kan verklaren. Een prior beschrijft beschikbaarheid of voorkomen in de gekozen chemische populatie. Deze signalen beantwoorden verschillende vragen en kunnen elkaar onder gecontroleerde voorwaarden aanvullen.

Met Y als juiste identiteit, X als reeds gebruikte informatie en Z als extra modelsignaal is een noodzakelijke inhoudelijke motivatie dat Z aanvullende voorspellende informatie kan dragen. De conditionele wederzijdse informatie wordt geschreven als

$$
I(Y;Z\mid X)=\mathbb E\left[\log\frac{p(Y\mid X,Z)}{p(Y\mid X)}\right].
$$

Dit is een theoretisch informatiebegrip; de formule stelt niet dat wij het al betrouwbaar hebben geschat op de kleine evaluatieset. Als Z volledig deterministisch uit X volgt, voegt Z in de ideale informatietheoretische zin geen nieuwe informatie toe. Een betere representatie kan een eindig, beperkt learner alsnog helpen de al aanwezige informatie toegankelijk te maken. Voor een effectclaim moeten we het voorspellingsverschil meten.

In gewone woorden kan een model dezelfde meetgegevens op een nuttiger manier samenvatten zonder nieuwe chemische feiten te verkrijgen. Een tweede model verdient vooral aandacht als het de verwarring van het eerste daadwerkelijk vermindert, niet als zijn scores alleen anders geschaald zijn.

## Wat covariantie verklaart en wat zij niet bewijst

Voor twee voorspellers van dezelfde numerieke grootheid, met fouten e1 en e2, heeft een gewogen combinatie fout

$$
e_w=w e_1+(1-w)e_2.
$$

De variantie daarvan is

$$
\operatorname{Var}(e_w)=w^2\sigma_1^2+(1-w)^2\sigma_2^2+2w(1-w)\sigma_{12}.
$$

Bij verwaarloosbare bias en vaste geschatte covariantie kan een niet-perfect gecorreleerde tweede voorspeller de kwadratische fout verminderen. De onbegrensde variantie-minimaliserende weging is

$$
w^{\ast}=\frac{\sigma_2^2-\sigma_{12}}{\sigma_1^2+\sigma_2^2-2\sigma_{12}},
$$

mits de noemer positief is. Voor convexe gewichten wordt een oplossing buiten nul tot één op die grens beperkt. Bij verschillende biases moet de volledige tweede-momentmatrix of expliciete biasbijdrage worden gebruikt. Een lage covariantie alleen garandeert dus geen lagere totale MSE.

Deze afleiding geldt voor numerieke fouten op een gemeenschappelijk doel en dezelfde schaal. Zij bewijst geen MRR-winst van het middelen van rankerscores. MRR verandert discontinu wanneer kandidaten van plaats wisselen. Onze eerder afgewezen LambdaRank/XE-NDCG-menging laat precies zien waarom een theoretische diversiteitsverwachting geen adoptiebesluit mag vervangen.

Voor rangschikkers gebruiken we daarom daarnaast gepaarde identiteitsbijdragen

$$
d_i=RR_i^{nieuw}-RR_i^{basis}.
$$

We meten gemiddelde d, onzekerheid, top-1-winst en -verlies en de verdeling over bronnen en scaffolds. De foutcovariantie tussen methoden is diagnostiek voor een nieuwe hypothese. Een in dezelfde dataset gekozen weging en gerapporteerde score is geen onafhankelijke effectmeting.

## Conditionele specialisatie en het probleem van kleine groepen

Eenzelfde model kan sterk zijn bij bekende bibliotheektreffers en zwak bij nauwelijks gefragmenteerde onbekende verbindingen. Daarom is een conditionele foutstructuur plausibel. Met vooraf beschikbare querycontext x kunnen we een matrix van tweede foutmomenten beschrijven als

$$
M(x)=\mathbb E[e e^{\mathsf T}\mid x].
$$

Een theoretisch contextafhankelijk gewicht zou dan het gewogen tweede moment minimaliseren onder som- en kostenbeperkingen. In praktijk zijn er weinig onafhankelijke vragen per context. Een flexibele covariantiematrix kan dan voornamelijk ruis leren. Een mogelijke bescherming is shrinkage naar een globale matrix:

$$
\widehat M_{reg}(x)=(1-\alpha)\widehat M(x)+\alpha\widehat M_{global},\qquad 0\leq\alpha\leq1.
$$

De schattingsmethode, regularisatie en eventuele groepsindeling moeten op trainings- en kalibratiedata worden gekozen. Er worden geen fine-grained specialistgroepen uit competitietestantwoorden afgeleid. Een Dynamic Conditional Correlation-model vereist daarnaast een werkelijk geordend proces; de willekeurige lijst van verschillende moleculen is geen geldige tijdreeks. Het vernieuwingsvoorstel is daarom conditionele foutmodellering met een expliciete meetcontext, niet het hernoemen van een correlatietabel tot dynamica.

## Distillatie als compressie van een beslisfunctie

De klassieke distillatieliteratuur laat zien dat een student kan worden getraind op de uitkomsten van een omvangrijker model of ensemble. Hinton, Vinyals en Dean bespreken dit als overdracht van een voorspelfunctie naar een eenvoudiger uitvoerbaar model. Dit is bestaand onderzoek, niet onze uitvinding. Bron: *Distilling the Knowledge in a Neural Network* (2015), https://arxiv.org/abs/1503.02531.

Een mogelijke rangspecifieke uitbreiding gebruikt teacher-scores binnen één kandidaatset als zachte doelverdeling. Met temperatuur T definiëren we

$$
p_T(j\mid x)=\frac{\exp(s_T(x,j)/T)}{\sum_k\exp(s_T(x,k)/T)}.
$$

Een student kan vervolgens worden geleerd met een combinatie van zachte teacher-informatie en echte, toegestane referentielabels:

$$
\mathcal L=\lambda T^2 D_{KL}(p_T\Vert p_S)+(1-\lambda)\mathcal L_{label}.
$$

Deze KL-variant is een voorstel voor vervolgonderzoek; de reeds ingediende kleine MLP-proef gebruikt score-MSE plus kandidaatlabelverlies en implementeert deze vergelijking niet. Een dergelijke expliciete implementatiegrens voorkomt dat de paper een complexer getraind systeem suggereert dan er werkelijk bestaat.

Teacher-targets voor een trainingsvraag mogen niet stilzwijgend de in-sample prestaties van dezelfde teacher zijn. We maken de targets met modellen die de betreffende identiteit niet tijdens training zagen. Ook de fingerprintencoder, kandidaatcatalogusmetadata en eventuele keuze van de teacher kunnen blootstelling dragen. Crossfitting van de laatste rangschikker repareert geen lek in een eerder model.

Een student kan zijn teacher op een nieuwe populatie soms overtreffen door regularisatie, betere representatie of aanvullende correcte labels. Pure imitatie zonder extra informatie geeft daarvoor geen algemene garantie. Teacherfouten kunnen eveneens worden overgenomen. Daarom worden student-only, teacher-only en een vooraf gekozen combinatie apart beoordeeld.

## Wanneer scorebenadering de rangorde behoudt

Stel dat voor alle kandidaten in een query een uniforme benaderingsgrens geldt:

$$
\left|s_S(j)-s_T(j)\right|\leq\varepsilon.
$$

Als de teachermarge tussen kandidaat a en b groter is dan 2 epsilon, dan kan de student hun volgorde niet omkeren. Dat volgt doordat elk van beide scores maximaal epsilon in tegengestelde richting kan afwijken. Voor behoud van top-1 of van een top-25-set zijn respectievelijk de relevante winnaarmarges en grensmarges nodig. Het behoud van de volledige geordende top 25 stelt sterkere eisen dan behoud van alleen de winnaar.

Een gemiddelde RMSE levert geen uniforme grens per kandidaat. Een kleine gemiddelde fout kan één chemisch belangrijke kandidaat ernstig beschadigen. De theorie motiveert daarom margegestratificeerde foutmetingen, expliciete top-25-pariteit en een terugvalroute. Een schijnbaar zelfverzekerd studentantwoord is geen wiskundig certificaat dat alle andere kandidaten zijn uitgesloten.

## De rekentoewijzing als beslissing over verwachte meerwaarde

Laat de goedkope route kosten Cf hebben, een router Cr kosten en een aanvullende specialist Cs kosten. Wanneer een fractie q van de queries de specialist gebruikt, zijn de gemiddelde kosten onder deze vereenvoudiging

$$
C_{adaptief}=C_f+C_r+q C_s.
$$

De volledige route kost Cf plus Cs. Er is pas besparing als

$$
C_r<(1-q)C_s.
$$

De echte meting omvat ook datatransport, batching, GPU-opstart, kandidaatgeneratie en fallback. Een korte matrixvermenigvuldiging kan goedkoop zijn, terwijl een kleine GPU-batch door overdracht en wachttijd duurder uitvalt dan een volledige vectoriële boomvoorspelling op CPU.

Een inhoudelijk besliscriterium vergelijkt de conditionele verwachte rangverbetering van extra berekening met de kosten:

$$
\mathbb E[\Delta RR\mid x,a]>\eta\,\Delta C(x,a).
$$

Dit verschilt van uitsluitend een hoge confidence controleren. Een model kan zeker fout zijn; een onzekere vraag kan bovendien onoplosbaar blijven, ook met de specialist. Een goed beleid leert wanneer extra informatie werkelijk helpt. Learning to defer formaliseert het afwegen van een basismodel en een andere beslisser; zie Madras, Pitassi en Zemel, https://arxiv.org/abs/1711.06664. Conditionele expertactivering is eveneens bestaande methodiek; zie Shazeer en collega's, https://arxiv.org/abs/1701.06538. Hun resultaten vormen motivatie en geen gemeten CASMI-effect van ons systeem.

## De mogelijke rol van een LLM

Een LLM kan kandidaatgebonden chemische hypotheses organiseren, onverenigbare formules of fragmentinterpretaties aanwijzen en een toolroute voorstellen. De uiteindelijke massabalans, valentie, elementconservering en metric-identiteit moeten echter door reproduceerbare code worden gecontroleerd. Een overtuigende uitleg wordt geen extra spectrale piek en telt niet als analytisch bewijs.

De combinatie kan alleen winnen als de LLM aanvullende bruikbare representatie of foutcorrectie biedt. Het model moet dan meer eerder fout gerangschikte juiste structuren bevorderen dan eerder juiste antwoorden beschadigen. Een LLM dat slechts bestaande scorers navertelt, voegt kosten toe zonder noodzakelijk nieuwe discriminatie. Bij bekende historische moleculen kan schijnbare winst ook door geheugen aan gepubliceerde antwoorden ontstaan.

De sterke vergelijking is daarom dezelfde kandidaatset met en zonder de bevroren LLM-bijdrage. Voorbeeldnamen, uitdaging-ID's en bekende oplossingen worden geweerd uit de prompt; onbekende pretrainingblootstelling blijft expliciet. Een aparte arm kan bepalen of het voordeel uit een regelcontrole, een geselecteerde tool of werkelijk uit de LLM-rangschikking komt. Zo wordt een causale componenthypothese toetsbaar.

## Waar de mogelijke vernieuwing zit

De afzonderlijke bouwstenen zijn grotendeels bekend. Onze mogelijke onderzoekbijdrage ligt in de concrete samenhang tussen chemisch bewijs, foldgescheiden teacher-targets, contextgebonden foutcomplementariteit en beperkte offline berekening. Voor een wetenschappelijke nieuwheidsclaim is nog een systematische vergelijking met de nabije literatuur nodig. Een octrooirechtelijke nieuwheidsclaim wordt hier niet gedaan.

| Voorgestelde bijdrage | Waarom inhoudelijk interessant | Vereist bewijs |
|---|---|---|
| Chemisch beperkte teacher-studentoverdracht | Leert welke isomeeronderscheiden structureel relevant zijn binnen dezelfde massapoort | Zelfde kandidaatsets, OOF-teachers, encoderuitsluiting en onafhankelijke MRR/top-1 |
| Contextgebonden complementariteit | Richt specialisten op de vragen waarop zij basisfouten herstellen | Vooraf gekozen strata, discordante fouten en nieuwe bevestiging |
| Kostenbewuste rangwinst als routebeloning | Verbindt identificatiekwaliteit met werkelijk gebruikte berekening | End-to-end tijd en geheugen, kwaliteitsgrens en vaste kostenweging |
| Lineage op scorecomponent en route | Verbindt een beslissing met bron, checkpoint, transform en effectrecord | Herbouwbare voorspellingen en complete uitvoerregistratie |
| Gecontroleerde historische LLM-toets | Scheidt een systeemwinst van antwoordgeheugen en gewijzigde noemers | Historische scorerpariteit, bron-/blootstellingsaudit en bevroren prompts |

In gewone woorden is de kans op vernieuwing niet dat we bekende namen combineren. Het gaat erom een aantoonbaar betere beslisprocedure te ontwerpen: welke chemische informatie gebruiken we, wanneer rekenen we verder, wat wordt door de student geleerd en welke fout wordt daarmee op een nieuwe molecule opgelost?

## Een toetsbaar superioriteitscriterium

Een nauwkeurigheidsclaim vraagt een vooraf geregistreerde positieve gepaarde MRR- of top-1-bijdrage op een geschikte, nieuwe evaluatieset, met onzekerheid en robuustheidsgrenzen. Een efficiëntieclaim kan een lagere kostenmeting combineren met een vooraf vastgelegde non-inferioriteitsmarge voor kwaliteit. Die marge wordt niet achteraf gekozen om een aantrekkelijke versnelling te rechtvaardigen.

MRR@25, top-1, fingerprint-RMSE, score-distillatie-RMSE en runtime zijn verschillende doelgrootheden. Een lagere score-RMSE kan samengaan met een slechtere rangorde. Een GPU kan minder tijd maar meer resources vragen. Een historisch record kan een bekende benchmark overtreffen zonder ongeziene generalisatie te bewijzen. Alle resultaten krijgen daarom hun eigen effectrecord en beperkingen.

De negatieve vaste LambdaRank/XE-NDCG-proef is verenigbaar met deze theorie: zij toont dat die specifieke representaties, gewichten en panelen geen automatische verbetering leveren. De volgende stap is niet de formulering van superioriteit versterken, maar de relevante voorwaarde beter toetsen. Pas als aanvullende informatie, rangbehoud en kostenvoordeel in onafhankelijke uitvoer samenkomen, is de hypothese van een superieure hybride identificatiemethode empirisch ondersteund.
