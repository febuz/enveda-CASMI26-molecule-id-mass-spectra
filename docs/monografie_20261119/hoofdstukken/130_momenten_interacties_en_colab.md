# Hogere momenten en interactie-effecten voor kandidaatidentificatie

Dit hoofdstuk werkt het verzoek uit om Colab GPU-credits te benutten en meer informatie uit bestaande spectra en kandidaatscores te halen. Het vormt onderzoeksmodule M7, naast de eerder heropende biologische lagen. Het uitgangspunt is dat twee spectra met dezelfde gemiddelde fragmentmassa, vergelijkbare bibliotheekovereenkomst of gelijke totale intensiteit toch verschillende chemische informatie kunnen bevatten. Een scheve verdeling, een zware staart of een verband tussen fragmentmassa en intensiteit kan de betrouwbaarheid van een kandidaat veranderen. Dit is een toetsbare hypothese; extra features bewijzen op zichzelf geen hogere identificatiekwaliteit.

## Gewogen momenten en hun betekenis

Voor piekmassa’s x_i en niet-negatieve intensiteiten I_i definiëren we w_i = I_i / som_j I_j. Het gewogen gemiddelde is mu = som_i w_i x_i en het centrale moment van orde k is m_k = som_i w_i (x_i - mu)^k. De standaardafwijking is sqrt(m_2). Gestandaardiseerde momenten gebruiken g_k = m_k / m_2^(k/2), mits de variantie positief is. Orde drie beschrijft scheefheid. Fisher excess-kurtosis is g_4 - 3. Orde vijf en zes kunnen aanvullende staartvorm beschrijven, maar zijn nog gevoeliger voor kleine pieken, ruis en extreme waarden.

Onze implementatie beschrijft een gemeten discrete verdeling; zij is geen onbevooroordeelde schatter van een onbekende populatie volgens de gebruikelijke steekproefformules. De gestandaardiseerde afwijking wordt begrensd op absolute waarde acht, met een afzonderlijke telling van begrensde pieken. De gerapporteerde vormmaten zijn daardoor expliciet begrensde descriptors. Een lege of constante piekverdeling krijgt eindige waarden en een degeneratievlag, geen verzonnen hoge kurtosis. Het effectieve aantal pieken, 1 / som_i w_i^2, maakt zichtbaar of enkele pieken de verdeling domineren.

We berekenen de momenten voor relatieve fragmentmassa m/z gedeeld door de gemeten precursormassa, voor het bijbehorende relatieve neutrale verlies en voor de massadefectcoördinaat m/z - round(m/z). De gemeten precursor is toegestaan; de exacte massa van een verborgen antwoord is geen invoer. Relatief neutraal verlies is hier precies één minus relatieve fragmentmassa. De momenten daarvan zijn dus wiskundig redundant: de spreiding blijft gelijk en oneven centrale momenten wisselen van teken. Het opnemen van beide representaties is een controle van de verwerkingsketen, geen claim van twee onafhankelijke informatiebronnen.

De fractiecoördinaat van het massadefect heeft een sprong bij afrondingsgrenzen. Als vervolg kan een cirkelrepresentatie met sinus en cosinus worden getest, met apart gekozen nominale-massadefectconventie. Ook dat is een ontwerpkeuze die niet automatisch specifieke elementen of een molecuulformule identificeert.

## Gemengde momenten en echte interacties

Een gemengd centraal moment kan de gezamenlijke vorm van twee variabelen samenvatten. Voor relatieve piekmassa a en log(1 + intensiteit) b gebruiken we gestandaardiseerde, begrensde centrale coördinaten z_a en z_b. Dan beschrijft M_pq = som_i u_i z_ai^p z_bi^q hun samenhang, met gelijke gewichten u_i voor geldige pieken. De eerste implementatie berekent (p,q) = (1,1), (2,1), (1,2), (2,2), (3,1) en (1,3). Zo kan zij onderscheiden of intense pieken vooral links, rechts of in de staarten van het spectrum liggen.

Een querykenmerk dat voor alle kandidaten hetzelfde is, verandert een lineaire rangschikking niet. Daarom koppelen we context expliciet aan kandidaatsteun. Een product tussen kandidaat-CAS9-score en spectrale scheefheid kan bijvoorbeeld leren dat die score bij een bepaald type spectrum minder betrouwbaar is. Een product tussen CAS9, bibliotheeksteun en een gemeten fragmentdescriptor kan een voorwaardelijk verband modelleren. Het product zelf bewijst niet dat de kanalen onafhankelijk zijn of dat er een biochemische oorzaak is.

De eerste featuregenerator bouwt binnen iedere query gestandaardiseerde CAS9-bi-, CAS9-JEPA- en bibliotheekscores, met beschikbaarheidsmaskers. Daarboven staan kwadratische en kubische Hermite-achtige termen, paarsgewijze producten, een gericht drievoudig product en interacties met de vorm van de scoreverdeling. Zulke polynomen zijn niet automatisch orthogonaal bij onze empirische scoreverdelingen. De generator voert geen willekeurige volledige uitbreiding van alle mogelijke producten uit.

## Chemische en biologische vervolgblokken

Het bredere ontwerp bevat vijf blokken die afzonderlijk moeten worden gemeten. Het eerste blok is de spectrale verdeling: momenten, entropie, effectieve piekaantallen en piekdichtheid. Het tweede blok verbindt fragmenten met kandidaatchemie: heteroatoomtellingen, bindingsmotieven, onverzadigingsgraad, neutrale verliezen en overeenkomstige substructuren. Het derde blok gebruikt meetcontext: adduct, polariteit, instrument en collision energy, inclusief eventuele reproduceerbare veranderingen over meerdere energies of replicaten.

Het vierde blok beschrijft voorwaardelijke steun uit verschillende modellen. Kandidaten met dezelfde formule of sterke isomerie vragen bijvoorbeeld om een andere betrouwbaarheid van een bibliotheekscore dan brede massa-compatibele kandidaten. Chemische klasse, scoremarge en piekdichtheid kunnen samen zo’n router sturen. Het vijfde blok is biologisch: alleen toegestane, onderbouwde pathway-, enzym-, taxonomie- en eiwitstructuurrelaties, voorzien van onzekerheid en beschikbaarheidsmaskers.

Voor lipiden zijn ketenlengte, onverzadiging, kopgroep en verwachte fragmentverliezen geschikte gerichte interacties. Voor koolhydraten zijn suikermotieven, glycosideverliezen en ambiguïteit van isomeren relevant. Voor de AlphaFold-brug is een mogelijke drieweginteractie: spectrale steun maal gecureerde enzymreactiesteun maal betrouwbare structurele of pocketcontext. Die keten vereist concrete koppelingen via accessies en chemische identiteiten. Een eiwitfold of een hoog pLDDT wordt geen directe massaspectrumvoorspelling.

Deze vervolgblokken zijn nog geen uitgevoerde experimenten. Ontbrekende organismemetadata worden niet ingevuld als bewezen taxonomie. Ook een onvolledig bronarchief mag niet als biologische afwezigheid worden gecodeerd. De bus meldt een afzonderlijke M6-lijn via MetaNetX; die blijft onderscheiden van SRI-MetaCyc-broninhoud en van de spectrale M7-proef.

## Variabelenselectie en hogere cumulanten

Een volledige polynomiale uitbreiding groeit snel: bij d basisfeatures ontstaan d(d-1)/2 paarproducten en nog veel meer derde-orde termen. Dat vraagt om vooraf geselecteerde chemische families, blokgewijze ablaties en sterke regularisatie. Selectie moet binnen trainingsfolds plaatsvinden. Een compacte interactie is alleen zinvol als zij extra voorspellende waarde heeft boven bestaande rankers, die al niet-lineaire verbanden kunnen leren.

Momenten en cumulanten zijn verschillende grootheden. Bij een gecentreerde verdeling is de vierde cumulant kappa_4 = m_4 - 3m_2^2; de vijfde is kappa_5 = m_5 - 10m_3m_2; de zesde is kappa_6 = m_6 - 15m_4m_2 - 10m_3^2 + 30m_2^3. Zulke combinaties kunnen bepaalde lagere-orde bijdragen isoleren, maar hoeven geen stabieler chemisch signaal te geven. De huidige proef implementeert momenten; deze cumulantfeatures en cross-cumulanten zijn vervolgvoorstellen en worden niet als reeds geteste code beschreven.

## Eerste begrensde Colab-proef

De geauthenticeerde CLI liet voor aanvang 128,12 compute-units en nul actieve assignments zien. We gebruiken één eigen L4-sessie, met maximaal dertig minuten doorlooptijd en een stop in de afronding. De voorbereiding op node2 selecteert met een vaste identiteitshash 180 R3TRAIN-identiteiten en 60 reeds gebruikte R3DEV-identiteiten. Het resultaat omvat 607 querygroepen. R3HOLD blijft gesloten. Dit is een snelheidsscreen op bestaande gereconstrueerde C1/E5-panelen, geen nieuwe onafhankelijke validatieset en geen bewezen numerieke kopie van productie-V26e.

De kandidaatselectie gebruikt alleen de hoogste 128 basisscores, zonder het antwoord toe te voegen. Per query wordt één vast bronreplicaat en maximaal 128 intense pieken gebruikt. De input wordt beveiligd van node2 naar Colab gestreamd; er wordt geen dataset op de laptop opgeslagen en er worden geen Kaggle-credentials gekopieerd. De identiteitshash bepaalt drie folds, zodat queryvarianten van één identiteit samenblijven.

De armen zijn vooraf vastgelegd: lineaire kanaalbasis, hogere-orde score-interacties en spectraal geconditioneerde interacties. Een verwisselde controle verbreekt de relatie tussen kandidaat en complete featurevector binnen de query en wordt opnieuw met dezelfde folds getraind. De correctie is begrensd op 0,1 maal de basisspreiding en beschermt een bestaande sterke bibliotheekwinnaar. Instellingen worden niet gekozen op R3DEV.

Voor de getallen moeten we query-MRR en identity-macrodelta apart rapporteren. Het bootstrapinterval wordt per identiteit berekend. Een positieve ontwikkeluitkomst kan een vervolgproef rechtvaardigen, maar levert geen officiële Kaggle-score en geen bewezen 2%-dagwinst. De gebruikte query-, kandidaat- en pieklimieten begrenzen iedere conclusie over dekking of volledige doorvoer. Een GPU-receipt bewijst Colab-uitvoering; Kaggle-compatibiliteit vereist een eigen test.

## Uitgevoerde resultaten en besluit

De tweede Colab-sessie voerde de proef werkelijk uit op NVIDIA L4, met 180 trainingsidentiteiten in 464 querygroepen en 60 hergebruikte DEV-identiteiten in 143 groepen. De eerste sessie strandde op de notebookverbinding en is als fout bewaard en afgesloten. De werkende uitvoering gebruikte de beveiligde Colab-SSH-route. Er is geen nieuwe identiteit, checkpointbron of MetaCyc-inhoud aan deze proef toegevoegd.

| Arm | Kandidaatfeatures | TRAIN querydelta MRR@25 | Hergebruikte DEV querydelta MRR@25 |
|---|---:|---:|---:|
| linear_channels | 6 | -0.003147 | -0.006412 |
| higher_score_interactions | 22 | -0.000452 | -0.013217 |
| spectrum_conditioned | 40 | -0.000639 | -0.009816 |

De bevroren basis gaf in deze specifieke panelscreen een TRAIN query-MRR@25 van 0.601688. Deze conditionele panelscore is niet de officiële Kaggle-score van 0,381. De verwisselde controle gaf een TRAIN querydelta van -0.001260. Geen arm behaalde de vooraf vereiste +0,004, en de spectrumvariant had bovendien een negatieve hergebruikte DEV-uitkomst. De extra interacties zijn daarom niet gepromoveerd en geven geen aanleiding voor een officiële inzending vanuit deze proef.

De featuregenerator leverde 37 contextvelden en 40 kandidaatfeatures. CPU/CUDA-vergelijking van die features gaf een maximale absolute afwijking van 0.000003815; de controles op piekvolgorde, gewogen intensiteitsschaling, lege en constante spectra slaagden. De GPU-worker duurde 11.277 seconden en gebruikte maximaal 56.3 MiB toegewezen Torch-GPU-geheugen. Dit is de kleine proef, inclusief fitting en controles; het is geen productiebenchmark voor alle CASMI-spectra. Allocatie, overdracht en afsluiten worden afzonderlijk geregistreerd.

De uitkomst verwerpt deze concrete combinatie van kanaalscores, momentconditionering en begrensde correctie op deze screen. Zij verwerpt niet alle spectrale momenten of alle biologische interacties. Een logisch vervolg is kandidaatgebonden fragmentfout- en verliesmomenten, omdat algemene querymomenten alleen via hun interactie met kandidaatscores kunnen discrimineren. Zo’n vervolg vereist nieuwe vooraf vastgelegde groepsvalidatie; dezelfde DEV-set wordt niet onbeperkt opnieuw gebruikt om alsnog winst te vinden.

Een aparte private Kaggle CPU-notebook is daadwerkelijk COMPLETE en haar uitvoerbestand meldt zeven geslaagde numerieke contractcontroles. De SHA-256 van de featurebron komt overeen tussen de Kaggle-uitvoer, de Colab-uitvoer en de lokale bron. Daarmee zijn de primitieve berekeningen op beide platforms gecontroleerd; de volledige ranker is alleen in de Colab-proef uitgevoerd. Er wordt dus geen dubbele platformvalidatie van de chemische nauwkeurigheid geclaimd. Beide eigen Colab-sessies zijn afgesloten; de laatste API-readback toont nul actieve assignments. De weergegeven compute-unitbalans kan vertraagd worden bijgewerkt en is geen exacte kostentoerekening per script.

De machineleesbare featurecatalogus beschrijft daarnaast zestien afzonderlijke vervolgfeatures met formule, benodigde gegevens en negatieve controle. Deze voorstellen zijn niet als reeds uitgevoerde resultaten meegeteld. De bron, numerieke bewijzen, ongunstige rangresultaten en platformstatus zijn geregistreerd met tracking.py. De dagelijkse papercyclus kan dit hoofdstuk als 130 samenvoegen, met behoud van de door andere auteurs gereserveerde hoofdstukken 127, 128 en 129.

## Bronnen en reproduceerbaarheid

- SciPy, definitie van scheefheid: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.skew.html.
- SciPy, Fisher/Pearson-kurtosis en steekproefcorrecties: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.kurtosis.html. Onze gewogen en begrensde descriptors gebruiken een eigen contract.
- Google Colab, compute-units en acceleratorbeschikbaarheid: https://research.google.com/colaboratory/faq.html.
- Eigen preregistratie en code: `experiments/moments_interactions_20261201/PROTOCOL.md`, `features.py`, `stage.py`, `gpu_screen.py` en `run_colab.py`.
- Busafstemming: claims en resultaten bij issue 19, inclusief 1146, 1150 en 1151. V33/V34 en de M4-rechten/split-audit blijven afzonderlijke werkzaamheden.
