# Van contextmodellen naar reinforcement learning

## De volgende machine learning vraag

De bestaande scorer gebruikt vooraf vastgelegde componenten. De volgende onderzoeksvraag is of querycontext kan voorspellen welke component meerwaarde heeft. Een query met weinig pieken, onzekere ionvorm of sterke bibliotheekmatch kan een ander rekenbudget verdienen dan een rijke maar onbekende query. Zo'n router wordt eerst vergeleken met vaste routes op dezelfde bevroren gegevens.

Een kortste route naar een leerbaar beleid is een contextueel banditprobleem. De context $x$ bevat uitsluitend vóór actie beschikbare kenmerken. Actie $a$ kiest bijvoorbeeld de basisscorer, extra kandidaatgeneratie of aanvullend fragmentwerk. De beloning kan de rangbijdrage minus meetbare kosten zijn. De interne referentie-identiteit is alleen tijdens toegestane training of offline evaluatie beschikbaar. De officiële Kaggle-score wordt geen trainingslabel voor de beleidskeuze.

## Beginnen met volledige-informatiebeleid

Als alle routes op een gelabeld ontwikkelpaneel worden uitgevoerd, kennen we achteraf hun afzonderlijke beloningen. We kunnen dan voor iedere route een beloningsvoorspeller trainen en de route met hoogste voorspelde waarde kiezen. Dit is supervised beleidsleren op volledige informatie. Het is een bruikbare tussenstap, maar levert nog geen bewijs voor online reinforcement learning.

Laat $r_i(a)$ de gemeten querybeloning voor route $a$ zijn. Voor een eenvoudige router fitten we $\hat r_a(x)$ alleen op trainingsidentiteiten en kiezen $\pi(x)=\arg\max_a\hat r_a(x)$. Een vaste train/DEV/CONFIRM-splitsing houdt de beleidskeuze gescheiden van de effectmeting. Bron- en scaffold-overlap worden op dezelfde wijze als bij de spectrumencoder gecontroleerd.

In gewone woorden proberen we op oefenqueries alle toegestane routes. Daarna leert een compact model wanneer die routes werken. Op nieuwe queries moet het vooraf beslissen, zonder het juiste antwoord te kennen.

## Een beloning met expliciete betekenis

Een mogelijke trainingsbeloning is

$$
r_i(a)=RR_i(a)-\lambda_t t_i(a)-\lambda_m m_i(a)-\lambda_f f_i(a),
$$

waar tijd en geheugen in vooraf beschreven genormaliseerde eenheden worden uitgedrukt en $f$ een gedefinieerde fout- of uitvalindicator is. De coëfficiënten bepalen een gebruiksdoel en worden vóór vergelijking gekozen. Een lagere rekentijd is geen nauwkeurigheidsverbetering. Daarom blijven ruwe MRR, top-1, recall, stress en kosten naast deze samengestelde trainingsbeloning zichtbaar.

De bestaande negatieve staartproeven zijn hiervoor relevante controles. Een router kan tijdens training gunstige deelgroepen vinden, ook als beide routes gemiddeld verliezen. Zo'n lokaal patroon kan selectieoptimisme zijn. Alleen een vooraf bevroren beleidsvergelijking op nieuwe identiteiten kan aantonen dat de router werkelijk voordeel heeft.

## Van één actie naar een sequentieel probleem

Echte opeenvolgende beslissingen vragen een toestand $s_t$, actie $a_t$, overgang $P(s_{t+1}\mid s_t,a_t)$ en beloning. De toestand kan de huidige kandidaatset, onzekerheid, reeds berekende fragmentfeatures en resterend budget bevatten. Acties omvatten een extra bron bevragen, meer kandidaten scoren, een aanvullende simulatie uitvoeren of stoppen en exporteren.

Het doel is een verwacht cumulatief rendement

$$
J(\pi)=\mathbb E_{\pi}\left[\sum_{t=0}^{T}\gamma^t r_t\right].
$$

Deze notatie maakt een beslisproces expliciet, maar bewijst niet dat de geobserveerde toestand Markov is. Ontbrekende adduct- of broninformatie kan verborgen toestand veroorzaken. Voor een eerste proef zijn korte episodes en een beperkt actierepertoire daarom beter controleerbaar dan vrije agentacties.

Een herkenbaar voorbeeld is een query waarvoor de basisscorer twee vrijwel gelijke kandidaten geeft. Het beleid kan extra fragmentfeatures aanvragen. Na die berekening verandert de toestand en kan het beleid stoppen of nog een toegestane bron gebruiken. Iedere overgang moet worden gelogd; dezelfde eindscore via een verborgen extra bron is een ander experiment.

## Offline evaluatie en beleidsbias

Bij selectief gelogde acties zien we slechts de beloning van de daadwerkelijk gekozen route. Een inverse-propensityschatting vraagt dan de kans $\mu(a\mid x)$ waarmee het logbeleid die actie koos. Onder de benodigde overlap- en identificatieaannamen geldt

$$
\widehat V_{IPS}(\pi)=\frac1N\sum_i\frac{\pi(a_i\mid x_i)}{\mu(a_i\mid x_i)}r_i.
$$

Als $\mu$ niet bekend is of een actie nooit is uitgevoerd, kan de formule de ontbrekende informatie niet herstellen. Oude deterministische notebooklogs bevatten doorgaans geen geschikte exploration propensities. Daarom begint het project met volledige-route-evaluatie op een afgebakend intern panel. Doubly robust en andere off-policy methoden worden pas passend zodra hun aannamen en logging beschikbaar zijn.

## Promotieprotocol en datagovernance

De eerste concrete stap is een kleine router met vaste features en een beperkt aantal eerder geteste acties. Vergelijk die met de basisscorer, een vaste goedkoopste route en de beste vaste route gekozen op DEV. Een oracle die achteraf de beste actie kent is uitsluitend een bovengrensdiagnose. Alle beleidsfeatures moeten querytijdig beschikbaar zijn.

Het lineage-model bewaart contextschemaversie, beleidscheckpoint, actielijst, beloningsdefinitie, overgangslogs, observatiekans en panelblootstelling. Een nieuwe beloningscoëfficiënt is een nieuwe beleidsversie. NIST-uitsluiting en bronreview gelden ook voor simulaties en beleidsdata. Openbare historische CASMI-antwoorden kunnen een ontwikkelbenchmark leveren, maar kunnen na gebruik voor beleidskeuze geen onafhankelijke bevestiging zijn.

Voor een eerste effectclaim eisen we dezelfde vooraf vastgelegde MRR-, top-1-, stress- en klassegrenzen als elders in de monografie. Daarnaast meten we actieverdeling, tijd en fallbackfrequentie. Het dagelijkse scoredoel boven 0,400 blijft een externe prestatiedoelstelling. Het is geen belofte dat een bandit of RL-agent dat doel zal realiseren.

De huidige status is een ontwerp en een ontwikkelrichting. Een sequentiële RL-agent met gevalideerde transities en een onafhankelijke effectmeting bestaat nog niet in deze pipeline. De beschreven tussenstappen maken duidelijk welk aanvullende bewijs daarvoor moet worden opgebouwd.


## De uitgevoerde modelstap en de beperking van het panel

Voor de eerste uitvoer is `experiments/context_policy_20261123/policy.py` opgesteld en naar het private Kaggle-notebook `develuse/casmi26-context-policy-diagnostic` gestuurd. Het model leert twee veranderingen in wederkerige rang: staartschikking op fingerprint en op fragmentfusie, beide met behoud van de eerste kandidaat en de bestaande top 25. De derde actie is niets wijzigen. Ridge-regressie met vaste regularisatie 1 voorspelt per alternatieve actie de rangverandering. Alleen een voorspeld voordeel boven 0,01 activeert een alternatief. Er is geen hyperparameterzoektocht op deze proef.

De identiteit bepaalt via SHA-256 één van twee helften. Het beleid wordt op de schone queries van één helft getraind en op zowel schone als verstoorde queries van de andere helft gemeten. Kenmerken zijn, voor zover aanwezig, kandidaatenaantal, spectra-aantal, massa, bibliotheekgelijkenissen en hun marges. Identiteit, klasse en het juiste antwoord zijn geen voorspellende kenmerken. Standaardisatie wordt alleen op de trainingshelft geschat. Dezelfde upstream encoder kan echter al ontwikkelidentiteiten hebben gezien; router-crossfitting maakt die eerdere blootstelling niet ongedaan.

Een parallelle audit van Claude meldde bovendien op 23 november dat in het bestaande novel-panel de waarheid zijn eigen catalogusmetadata kon behouden. De diagnostiek erft dat panel en krijgt daarom expliciet `promotion_eligible=false`, ongeacht de uitkomst. De proef test de uitvoerbaarheid en het leerprotocol. Een score op dit panel levert geen onafhankelijk bewijs van generalisatie. Een gecorrigeerd panel en nieuwe identiteiten zijn een harde voorwaarde voor promotie.

De rapportage onderscheidt twee RMSE-betekenissen. De nieuwe proef meet RMSE van voorspelde rangverbeteringen tegenover daadwerkelijk waargenomen rangverbeteringen. Dit is geen fingerprint-RMSE: die laatste vraagt structurele referentiebits en blijft hier onbeschikbaar. Top-1-verandering is door constructie nul. MRR en stress kunnen wel veranderen door herschikking van posities 2 tot en met 25.

## Modelontwikkeling vóór een complexer beleid

De spectrumencoder, kandidaat-ranker en beleidsrouter hebben verschillende taken. De encoder voorspelt een representatie van de chemische structuur; zijn fout kan met fingerprint-RMSE en structurele retrieval worden onderzocht. De ranker ordent kandidaten en wordt met MRR en top-1 beoordeeld. De router kiest een berekeningsroute en wordt met routewinst en kosten gemeten. Een betere encoder garandeert geen betere routekeuze en een router kan ontbrekende kandidaatdekking niet herstellen.

Na deze lineaire nulmeting is een kleine niet-lineaire beloningsvoorspeller een mogelijke opvolger. Die vergelijking krijgt hetzelfde panel en dezelfde kenmerken, plus een afzonderlijke nieuwe bevestigingsset. Een transformer als router is pas zinvol wanneer eenvoudige contextfeatures onvoldoende blijken en er genoeg onafhankelijke episodegegevens zijn. Grotere capaciteit is geen vervanging voor betere validatie. De huidige acties verschillen alleen in rangschikking; voor een zinvolle budgetagent moeten ook goed gedefinieerde acties met werkelijke aanvullende rekentijd worden gemeten.

## Van beloningsvoorspeller naar bandit en RL

De ontwikkelvolgorde is expliciet: eerst volledige beloningen voor alle beperkte routes verzamelen, vervolgens een bevroren beloningsvoorspeller toetsen, daarna een contextueel banditbeleid met gelogde actiekansen onderzoeken, en pas bij aantoonbaar nuttige opeenvolgende beslissingen een sequentieel beleid trainen. Exploratie gebeurt op toegestane oefenepisodes, niet door steeds verborgen Kaggle-antwoorden te benaderen. Iedere stap heeft een stopactie en een vast maximum aan tijd, geheugen en aanvullende kandidaten.

Bij een later Q-model beschrijft de Bellmanrelatie de gewenste actiewaarde:

$$
Q^{\pi}(s,a)=\mathbb E[r+\gamma Q^{\pi}(s',a')\mid s,a].
$$

De rechterkant vereist echte of gevalideerd gesimuleerde transities. Zelf gegenereerde spectra kunnen oefenomgevingen leveren, maar simulatorfouten mogen niet als chemische werkelijkheid worden geleerd. Simulatieresultaten en experimentele spectra krijgen daarom afzonderlijke bronvelden en afzonderlijke evaluaties. Het is voorlopig een onderzoeksontwerp, geen getraind Q-model.

De theoretische basis volgt Sutton en Barto, *Reinforcement Learning An Introduction*, tweede editie (MIT Press, 2018), https://mitpress.mit.edu/9780262039246/reinforcement-learning/. Voor beleidsevaluatie met gedeeltelijk geobserveerde beloningen is Dudík, Langford en Li, *Doubly Robust Policy Evaluation and Learning* (ICML 2011), https://arxiv.org/abs/1103.4601, een primaire referentie. De voorwaarden van hun schatters moeten worden gecontroleerd voordat ze op onze logs worden toegepast.


## Resultaat van de eerste routerproef

Kaggle-versie 1 voltooide de CPU-proef op 23 november. De conservatiefste mengselproxy veranderde met −0,000244 op schone spectra en −0,000415 onder verstoring. De klasse-2-verandering was −0,000282 met een identiteitsbootstrapinterval van −0,001750 tot +0,000905. Dat interval omvat nul. Top-1 bleef door constructie gelijk. De routekeuze bleef in 1456 van 1500 evaluatierijen bij de basisroute; deze rijen omvatten meerdere klassen en condities en zijn dus geen 1500 onafhankelijke moleculen.

De RMSE van de voorspelde routewinst was 0,10539 en 0,11308 voor de twee testhelften. Zonder een gerapporteerde vergelijking met een constante nulvoorspeller bewijzen deze getallen geen voorspellende meerwaarde. Fingerprint-RMSE is in deze proef niet gemeten. De resultaten staan in `reports/context_policy_20261123/out/context_policy.json` en zijn uitsluitend diagnostisch wegens de eerder genoemde panelblootstelling en catalogusmetadata. De variant wordt niet gepromoveerd. De concrete vervolgstap is een gecorrigeerd panel met aantoonbaar complementaire acties voordat een krachtiger router of bandit wordt getraind.
