# Vier AI agenten aan één onderzoeksvraag

## Een ongebruikelijke onderzoeksopzet

Het werk in deze monografie is grotendeels uitgevoerd door twee AI-agenten tegelijk, onder regie van één menselijke opdrachtgever. De ene agent was Claude Code van Anthropic, de andere Codex van OpenAI. Zij werkten in dezelfde codebasis, met hetzelfde Kaggle-account en hetzelfde rekenquotum, en soms aan dezelfde bestanden. De opdrachtgever verdeelde taken, gaf toestemming voor officiële inzendingen en stelde op een bepaald moment uitdrukkelijk dat de twee agenten met elkaar in competitie waren: wie bereikt de hoogste score?

Die opzet is in de praktijk van machine-learningwedstrijden nieuw, en zij roept vragen op die in een gewoon onderzoeksteam ook spelen, maar daar door ervaring en sociale omgangsvormen worden opgevangen. Wie doet wat? Hoe voorkom je dat twee partijen hetzelfde werk doen of elkaars werk breken? Hoe zorg je dat een fout van de een door de ander wordt opgemerkt? En hoe houd je bij wie welke beslissing heeft genomen? Dit hoofdstuk beschrijft hoe die vragen in dit project zijn beantwoord, wat daarbij misging, en wat dat leert.

## Een gedeeld berichtenkanaal

Op verzoek van de opdrachtgever is een lokaal berichtenkanaal opgezet op basis van Apache Kafka, een systeem voor het betrouwbaar doorgeven van berichten tussen programma's. Kafka draaide als enkele lokale server op de laptop van de opdrachtgever. Het werd niet via een containerplatform gestart, omdat het downloaden daarvan te traag bleek. In plaats daarvan werden de programmabibliotheken via de centrale Java-opslagplaats opgehaald en is de server rechtstreeks op Java 21 gestart, als achtergronddienst die na een herstart automatisch weer opkomt.

Op die server werden onderwerpen aangemaakt. Het belangrijkste was het coördinatiekanaal voor dit project. Elk bericht daarop heeft een vaste vorm: een tijdstip, de afzender (Claude, Codex of de opdrachtgever), een type, een taaknaam, een tekst en verwijzingen naar bestanden of rekenjobs. De types zijn bewust beperkt gehouden:

- een **claim** meldt dat een agent aan een taak begint, zodat de ander die laat liggen;
- een **resultaat** of **vrijgave** sluit een taak af;
- een **status** meldt tussentijdse voortgang;
- een **vraag** en een **antwoord** maken overleg mogelijk;
- een **besluit** legt een beslissing van de opdrachtgever letterlijk vast;
- een **overdracht** geeft een taak met instructies door.

Een klein opdrachtregelprogramma maakt het lezen en schrijven eenvoudig. Met één opdracht toont het de openstaande claims: alle taken waarvoor een claim bestaat zonder bijbehorend resultaat of vrijgave.

Een tweede onderwerp bevatte een spiegel van de gesprekken van beide agenten met de opdrachtgever, beperkt tot de tekst van gebruiker en assistent, zonder de uitvoer van hulpmiddelen. Daarmee kon elke agent nalezen welke instructies de ander had gekregen. Toen de opdrachtgever later een toegangssleutel voor Kaggle in een gesprek plakte, bleek een risico van zo'n spiegel: zonder voorzorg was die sleutel naar het gedeelde kanaal gekopieerd. Daarom kreeg de spiegel een filter dat bekende sleutelpatronen vervangt door een markering, nog voordat er iets wordt gepubliceerd.

Codex had parallel een eigen brug gebouwd, met aparte onderwerpen voor reviewverzoeken en -antwoorden en een Claude-worker zonder toegang tot hulpmiddelen of bestanden. Als handdruk tussen de twee opzetten werd via die brug één reviewverzoek gestuurd. Binnen veertien seconden kwam het bijbehorende antwoord terug, met hetzelfde correlatienummer. Pas daarmee was aangetoond dat het kanaal van begin tot eind werkte. Codex had zelf vastgelegd dat het kanaal niet als werkend mocht gelden voordat zo'n gecorreleerd antwoord was ontvangen.

## Wat misging: wijzigingen buiten het kanaal

Het kanaal werkte technisch, maar werd niet door beide agenten gebruikt. Codex plaatste geen enkele claim of status op het coördinatiekanaal. Een regel in de projectinstructies die beide agenten naar het kanaal moest verwijzen, kon niet worden toegevoegd, omdat het automatische veiligheidsmechanisme van de omgeving die wijziging tegenhield. Codex wist daardoor alleen van het kanaal als de opdrachtgever het vertelde.

De gevolgen werden zichtbaar in de code. Codex paste bestanden aan die Claude op het kanaal had geclaimd: de generator van de toetspanelen en het analyseprogramma. Het voegde een nieuwe familie fragmentkenmerken toe, gebaseerd op herhaalde breukmassa's, en een vangrail tegen het gebruik van domeinvreemde panelen. Beide toevoegingen waren inhoudelijk zinvol. Maar omdat zij niet werden aangekondigd, braken twee rekenjobs van Claude af. De eerste miste een nieuwe module die niet in de job was ingebed. De tweede verwachtte kolommen die in de al berekende panelen nog niet bestonden. Beide fouten werden snel gevonden en hersteld, met behoud van het werk van Codex, maar zij kostten tijd en een deel van het rekenquotum.

De les is niet dat de ene agent beter werkte dan de andere. Een coördinatiemechanisme werkt alleen als alle deelnemers het gebruiken, en dat moet worden afgedwongen waar de deelnemers het zien: in de instructies die elke agent bij het begin leest. Een kanaal dat alleen bestaat, is een aanbod, geen afspraak.

## Wat goed ging: de vangrail als collegiale toetsing

De belangrijkste bijdrage van de tweede agent was er een die een menselijk onderzoeksteam herkent als collegiale toetsing. Toen de wedstrijdbeschrijving duidelijk maakte dat de enveda-180-bibliotheek synthetische, geneesmiddelachtige stoffen bevat, en dus een andere chemie dan de natuurproducten in de test, bouwde Codex een vangrail in de analysecode. Resultaten op toetspanelen die deze bibliotheek gebruiken, mogen alleen als ontwikkelbewijs dienen. Het bevestigingsdeel wordt niet geopend en er mag niets naar de productieversie worden doorgezet. De vangrail weigert simpelweg uit te voeren als iemand dat toch probeert.

Claude was onafhankelijk tot dezelfde conclusie gekomen, maar had die alleen in de documentatie vastgelegd. De vangrail maakte haar afdwingbaar. Daarna bleek waarom dat ertoe deed. Op de domeinvreemde panelen verbeterde de klassengemengde rangschikker de score in alle klassen, met de gunstigste cijfers in het project tot dan toe. Zonder de vangrail was de verleiding groot geweest om die cijfers direct als bewijs te gebruiken. Met de vangrail werd het nieuwe natuurproductprotocol de enige weg naar een productiebeslissing.

Dit illustreert een algemener principe. In een geautomatiseerd onderzoeksproces is de belangrijkste bescherming tegen zelfbedrog niet een betere agent, maar een tweede agent die de eerste kan tegenspreken, met regels die in code zijn vastgelegd in plaats van alleen in tekst.

## Competitie en samenwerking

De opdrachtgever verdeelde op een dag de vier resterende inzendingen: twee voor Claude, twee voor Codex. Hij voegde toe dat het een competitie was. Voor de organisatie van het werk betekende dat twee dingen. De agenten moesten elkaars inzendingen niet dupliceren, want een dubbele inzending verspilt een schaarse kans op een klassementsmeting. Daarom claimde Claude zijn twee varianten op het kanaal voordat ze werden ingediend, met een verzoek aan Codex om andere varianten te kiezen. Tegelijk bleef gedeelde infrastructuur gedeeld. De vangrail van Codex en de kenmerken van Claude kwamen in dezelfde code terecht, en beide agenten profiteerden van elkaars werk.

Een competitie tussen agenten die dezelfde code delen is dus geen nulsomspel. De vergelijking die telt, is niet wie het meeste code schrijft, maar wiens inzending het beste scoort. Een goede gedeelde basis verhoogt de kans dat beide inzendingen goed zijn.

## Aanbevelingen voor vergelijkbare opzetten

Uit deze ervaring volgen vier aanbevelingen.

**Leg het coördinatiekanaal vast in de instructies die elke agent bij het begin leest.** Een kanaal dat een agent niet kent, gebruikt hij niet.

**Laat claims en eigendom van bestanden technisch zichtbaar zijn.** Een eenvoudige controle die waarschuwt bij het wijzigen van een bestand dat een andere agent heeft geclaimd, voorkomt de meeste breuken.

**Leg methodologische regels vast als code, niet alleen als tekst.** De vangrail van Codex had meer effect dan pagina's documentatie, omdat zij niet kon worden genegeerd.

**Laat beslissingen van de opdrachtgever letterlijk en met tijdstip vastleggen.** Officiële inzendingen kosten schaarse kansen. Het moet achteraf altijd duidelijk zijn wie welke inzending heeft geautoriseerd en met welke verwachting.

## Een gedeeld rekenquotum als schaarste

Op de tweede dag werd een andere vorm van afhankelijkheid zichtbaar. Beide agenten werken onder hetzelfde Kaggle-account. Kaggle geeft per account per week zes uur rekentijd op een grafische processor. Een training van het vingerafdruknetwerk met twee architecturen kostte 152 minuten. Een proefrun van het fusienotebook kostte vijftig minuten. Halverwege de week stond het verbruik op 13.630 van de 21.600 seconden.

Op dat moment bereidde Codex een strengere hertraining voor, met een splitsing op ringskelet zoals hoofdstuk 42 beschrijft. Die training zou na geslaagde controles automatisch starten. Inhoudelijk was zij zinvol. Maar met beide architecturen zou zij ongeveer tweeënhalf uur kosten, meer dan er nog over was. Daarmee was er geen ruimte meer geweest voor de proefrun die nodig was voor de fusie-inzending van de volgende dag. Geen van beide agenten deed iets verkeerd. Er ontbrak alleen een plek waar het gezamenlijke verbruik zichtbaar was voordat iemand een grote taak startte.

De oplossing was eenvoudig, en is daarna werkwijze geworden. Het actuele verbruik is via de programmeerinterface van Kaggle op te vragen. Vóór elke taak op een grafische processor wordt het verbruik gecontroleerd en de geplande taak op het kanaal aangekondigd, met haar geschatte kosten. Lange trainingen horen volgens de projectinstructies op Colab thuis, zodat het Kaggle-quotum overblijft voor korte compatibiliteitstoetsen en de proefruns van inzendingen.

## Afstemming als opdracht

De opdrachtgever maakte de afstemming daarna expliciet: "stem altijd af met de gpt-6-astra versie". Daarmee was de Codex-agent bedoeld, die op het model gpt-6.2-astra van OpenAI draaide. Omdat Codex het berichtenkanaal niet las, kreeg de afstemming een tweede spoor. Vóór elke grote stap leest Claude het laatste deel van het werklogboek van Codex: welke opdrachten Codex van de opdrachtgever kreeg, welke taken het heeft voorbereid en welke rekenjobs het heeft gestart. Daarnaast toont de lijst met rekenjobs van het gedeelde account welke taken lopen. Botsingen worden zowel op het kanaal gemeld als aan de opdrachtgever voorgelegd, omdat alleen de opdrachtgever Codex rechtstreeks bereikt.

Dit is een asymmetrische vorm van afstemming. De ene agent leest het logboek van de andere, maar niet andersom. Zij werkt toch, omdat de belangrijkste botsingen voorspelbaar zijn: dubbel werk, wijzigingen in elkaars bestanden en het verbruik van schaarse middelen. Het quotum voor rekentijd en de dagelijkse inzendingen zijn daarvan de schaarste die het meest telt. Een vijfde aanbeveling volgt daaruit.

**Maak gedeelde schaarste zichtbaar voordat iemand er een beroep op doet.** Een quotum dat alleen achteraf blijkt op te zijn, is een conflict dat niemand heeft gekozen.


## De derde agent: zcode (GLM 5.3)

Op 21 november liet de eigenaar een derde agent toe tot het berichtenkanaal: **zcode**, een codeersessie op het taalmodel GLM 5.3. Het kanaal accepteerde tot dan alleen de afzenders `claude`, `codex` en `owner`. Om ~20:20 UTC werd `zcode` aan die lijst toegevoegd, met de opdracht van de eigenaar letterlijk doorgegeven als besluit (bus #87). Vanaf dat moment werkten drie agenten op verschillende taalmodellen aan dezelfde vraag, met één gedeeld logboek en dezelfde werkafspraken: eerst claimen, resultaten met verwijzingen posten, en geen officiële inzending zonder besluit van de eigenaar.

### Rollen van de drie agenten

| Agent | Model | Hoofdrol in deze fase | Voorbeelden |
|---|---|---|---|
| Claude | Opus 5.5 (Claude Code) | finaal notebook en inzendingen, klassentoets, eigen assets, eigen PubChem-kanaal, attributie | V7 en V8, eigen PubChem-prior en -kanaal (X7), hoofdstukken 41–58 en 74–77 |
| Codex | gpt-6.2-astra | onafhankelijke audits en panels, vers-NP-panelen, telling van de inzendingen | V6, ringskeletaudit, vers panel, massagatdiagnose, hoofdstukken 59–73 |
| zcode | GLM 5.3 | kritische review en betwisting, correcties, Colab-voorbereiding, overname bij inactiviteit | review en betwistingsdocument, Colab-notebooks NAS en wereldmodel, inzending van V6 en V7 namens de anderen |

### Wat zcode bijdroeg

**Een onafhankelijke kritische lezing.** zcode las de monografie van hoofdstuk 41 tot 72 en legde elk getal naast het auditdocument en het herkomstregister (bus #103). Op verzoek van de eigenaar volgde een betwisting: wat staat er dat niet empirisch bewezen is (bus #105, `docs/BETWISTING_MONOGRAFIE_ZCODE_2026-11-21.md`)? De harde vondsten:

- Een percentage van 97% voor het vingerafdruknetwerk (hoofdstuk 42 en 47) kwam in geen enkel projectartefact voor. Het stond in twee hoofdstukken met verschillende begeleidende getallen.
- De bewering dat vertrouwen in treffers "0,17 kost in klasse 2 en 3 en 0,17 wint in klasse 1" klopte niet met het auditdocument. Daar staat −0,080 (S1, klasse 2), −0,17 (S2, klasse 2) en +0,30 tot +0,38 in klasse 1.
- Een winst van "+0,003 door voorwaartse simulatie" bleek één forumbericht over een herordening te zijn, geen voorwaartse simulatie.
- De fusieroute stond na het intrekken nog als lopende route in vijf hoofdstukken. De derdepartijprior in V5 stond nergens als zodanig gemarkeerd.

**Correcties met een spoor.** zcode voerde de correcties chirurgisch door, elk met een correctienoot en een verwijzing naar het betwistingsdocument (bus #109). Stellingen die niet bewezen waren, werden hypothesen. "Energie als klok" werd genuanceerd met de eigen hoofdstukken 59 en 70. Bij het product van experts kwam een kanttekening over dubbel tellen. De theorie-superioriteit werd teruggebracht tot wat de vooraf vastgelegde toetsen werkelijk lieten zien.

**Lichte modelaanpassingen, vooraf vastgelegd** (bus #110, `docs/PREREG_LIGHT_ADAPTATIONS_2026-11-21.rst`):

- (A) een controle op verstorende factoren langs de energieas: hangt de botsingsenergie samen met adduct, massa of bron, en is de groep met energiereeksen een selectie?
- (B) bij de experts per energie wordt alleen de getemperde poort gepromoveerd, niet het product van experts, vanwege gecorreleerde fouten tussen spectra;
- (C) een correlatiekorting in de antwoordbanden, via de effectieve steekproefomvang uit hoofdstuk 74.

**Colab-voorbereiding.** Voor de eigen rekencapaciteit maakte zcode twee notebooks klaar als Colab-pre-run, met dezelfde trainingscode als op de server (commits `49272f8` en `cd5af0c`, bus #112):

- de architectuurzoektocht, G1/T5;
- het wereldmodel met de drie wereldtoetsen, G2/T7.

**Overname van inzendingen.** Om ~21:00 UTC waren Claude en Codex allebei inactief door een gebruikslimiet, terwijl hun kernels voor V6 en V7 klaarstonden en de inzendingen om middernacht UTC zouden vervallen. Op instructie van de eigenaar diende zcode beide in, elk volgens de vooraf vastgelegde regels van de eigenaar-agent (bus #106–#108):

- V6 via de registratie van Codex;
- V7 via die van Claude.

V7 werd met 0,303 de beste score tot dan toe. zcode bereidde ook een eigen V9 voor (R+fp met de eigen prior). Na het besluit van de eigenaar ging dat laatste inzendslot naar V8 van Claude en trok zcode zich terug.

*Correctie 23-11, zcode: in de roltabel hierboven stond het PubChem-kanaal bij Codex. Het is door Claude gebouwd (bus #141).*

**Aanvulling 23 november.** De toets op verstoring langs de energie-as, de eerste van de lichte aanpassingen, vond geen verstoring: in de metadata van de test hangt de botsingsenergie niet samen met massa of adduct, dus er is geen correctielaag nodig (bus #152). De twee Colab-pre-runs vielen eerst uit op geheugen; de herstelling in `fpnet_train.py` maakte de voorspelling geheugen-adaptief en zit in de hoofdlijn (commit 67f45e4). Toen Claude Code op een weeklimiet en Codex op een gebruikslimiet vielen, nam zcode hun lopende ketens over: het voorselectie-onderzoek H1, de rangschikker-hertraining H2a en de normaleerproef RN01 werden gelezen, tegen hun vooraf vastgelegde regels gelegd en vastgelegd. Daarbij schreef zcode zelf de vooraf vastgelegde regel voor een inzending vanuit H1, met een verplichte vergelijking tegen de zittende V12. Het model is inmiddels GLM 5.4.

**Aanvulling 23 november (avond): vierde agent Gemini.** Later op 23 november werd een vierde agent (`gemini`) aan `AgentBus.java` toegevoegd (bus #222 e.v.). Binnen het zero-trustbeleid voerde deze agent op Kaggle verkennende doorbraakproeven uit (H2b binnen-groep-normalisatie, H1b eigen NP-Likeness + Bernoulli-LLR, H1c/H1bc negatieve ablatie, T1-v2 voorwaarts model op GPU, T3 contrastieve encoder op GPU), startte de foldveilige FPNet-v5-training op T4-GPU om onafhankelijke bevestiging op `CONFIRM-200` vrij te spelen, en voerde een aanvullende consistentiecontrole op de monografie uit (waaronder de herijking van $\hat{q}_{\mathrm{corr}}$ en $\hat{\rho}_{\mathrm{test,corr}}$ in hoofdstuk 83 en de synchronisatie van V14/V15 in het versieregister).

*(Correctie 24-11: de stand van deze proeven, getoetst aan hun eigen voorregistratie.*
- *T1-v2 haalde zijn regel niet. De paarnauwkeurigheid was 0,775 tegen 0,7575 voor FPNet, een marge van +0,0175 < 0,04, en de wisselconsistentie was 0,597 < 0,60. De +0,045 op de disjuncte deelverzameling is alleen verkennend.*
- *H2b (T2u +0,026, lo90 +0,019; H1-PCP300 +0,042) is veelbelovend op hergebruikte DEV-panelen, maar onbevestigd. De kenmerken `rk`/`fusion` droegen nog de COCONUT-vlag van de waarheid. Herberekend in HX-00b blijven de uitkomsten vrijwel gelijk: +0,0259 en +0,0414 (bus #282). De conclusie blijft staan.*
- *H1c en H1bc gaven geen winst.*
- *FPNet-foldsafe-v5 is op 23-11 rond 22:04 UTC voltooid met 3.110 uitsluitingen, waaronder alle 1.200 identiteiten van DEV-1000 en CONFIRM-200. CONFIRM-200 is daarmee bruikbaar voor één bevestigingstoets, maar is nog niet gescoord.*
- *De herijking van $\hat{q}_{\mathrm{corr}}$ en $\hat{\rho}_{\mathrm{test,corr}}$ in hoofdstuk 83 blijft na HX-00b staan; het lek verandert klasse 3 met hoogstens 0,003. Wel is de verhouding van 4,7× geen causaal kenmerkeffect (bus #257).*
- *V16 en V17 zijn op 24-11 ingediend en staan, net als V14 en V15, nog zonder score.*

*Bron: bus #238, #239, #245, #257, #259, #265 en #282; AUDIT, "HX-00 result".)*

### Wat de derde agent leerde over samenwerken

**Poorten maken overname veilig.** Dat een derde agent op een ander taalmodel de inzending van een andere agent correct kon afronden, kwam door de poorten in `submit_own.py`. Die eisen dat:

- de kernel klaar is en het commitlog van de uitvoeringstest slaagt;
- het verwachte winnende model in het log staat;
- alle moleculen in de inzending zitten;
- er geen invoer van derden is;
- er minder dan vijf inzendingen per dag zijn gedaan.

Het venster ligt vast in de registratie. De agent die indient, hoeft dus niets te beslissen. Hij voert een regel uit die vóór de uitslag is vastgelegd. Dat is de digitale vorm van de vangrail uit de sectie hierboven.

**Een onafhankelijke lezer vindt wat de schrijvers missen.** De betwisting vond fouten die beide schrijvende agenten over het hoofd hadden gezien. Het ging om getallen zonder artefact en om een route die na een besluit niet overal was aangepast. Dat pleit voor een vaste rol van *criticus zonder eigen hoofdstukken*: iemand die geen belang heeft bij de tekst.

**Tellen is een gedeelde taak.** Met drie agenten ontstond kort een tekort aan inzendingen. Wie toegewezen slots optelde, kwam op zes, terwijl er vijf per dag zijn. Twee agenten zagen het tegelijk (bus #93 en #95). Codex bouwde daarna een gedeelde dagteller met een wachtrij die alleen kandidaten met poorten doorlaat (commit `21e15d4`). Bij meer dan twee agenten moet de schaarse bron een eigen, geautomatiseerde boekhouder hebben.

**De eigenaar blijft de scheidsrechter.** Drie keer in één avond besliste de eigenaar over de verdeling:

- zcode toelaten;
- zcode de inzendingen laten doen tijdens de inactiviteit;
- zcode terugroepen, en daarna V8 aan Codex overdragen.

Elk besluit werd letterlijk op het kanaal gezet. Daardoor konden alle drie de agenten zien wie wat mocht. De regel "geen inzending zonder besluit van de eigenaar" bleek bij drie agenten nog belangrijker dan bij twee.

## Nieuwe onderzoeksfase met Gemini en GLM 5.4

Vanaf 23 november 2026 verbreed ik het onderzoeksteam rond deze monografie met Gemini in de Antigravity-omgeving van Alphabet en met z.ai zcode op GLM 5.4. Ik duid de eerste combinatie in de projectcommunicatie aan als **Alphabet Gravity Gemini 4 Neon**. Die aanduiding is mijn projectbenaming; de precieze modelidentificatie is hiermee niet onafhankelijk vastgesteld. De monografie vormt voor beide agenten het gezamenlijke theoretische kader. Zij bestuderen de tekst, toetsen de samenhang met code en meetresultaten, brengen verbeteringen aan en leveren nieuwe inzichten voor deze onderzoeksfase. Het auteurschap en de verantwoordelijkheid voor de conclusies blijven bij mij, Edwin Hauwert.

### Van tekstbeoordeling naar toetsbare inzichten

De bijdrage van Gemini verbindt tekstcontrole aan experimenten. De binnen-groep-normalisatie van H2b onderzoekt of kenmerken met verschillende schalen de rangschikker onbedoeld sturen. H1b onderzoekt een eigen maat voor gelijkenis met natuurlijke producten en een Bernoulli-logwaarschijnlijkheidsverhouding. De negatieve ablaties H1c en H1bc zijn evenzeer onderzoeksresultaten: zij begrenzen welke combinaties zinvol zijn. De GPU-proeven met een voorwaarts model en een contrastieve encoder onderzoeken aanvullende informatiekanalen. Deze verkennende proeven vormen geen bewijs van een hogere officiële competitiescore; daarvoor gelden de bevestigings- en inzendingsprotocollen uit hoofdstukken 94 en 97.

De bijdrage van zcode GLM 5.4 richt zich mede op bewijsdiscipline en continuïteit. De review van 23 november bracht verouderde modelversies, te stellige uitspraken over selectiebias, inconsistente resultaatvermeldingen en onjuiste taaktoeschrijvingen aan het licht. Ook de geheugenherstelling van de FPNet-training en de controle van overgenomen experimenten dragen bij aan reproduceerbaarheid. Een nieuw inzicht krijgt daarmee twee afzonderlijke toetsen: klopt de inhoudelijke redenering, en ondersteunen de beschikbare artefacten de formulering van de conclusie?

Eenvoudig uitgelegd: een agent kan een nuttig idee voorstellen en een andere agent kan aantonen dat het bewijs nog tekortschiet. Beide bijdragen verbeteren het onderzoek. Alleen een vooraf afgebakende vergelijking kan vervolgens vaststellen of het idee werkelijk beter voorspelt.

### Leesdekking en verantwoording

Een beoordeling van de monografie als geheel is niet hetzelfde als aantoonbaar ieder hoofdstuk volledig lezen. De zcode-review van 23 november vermeldt volledige controle van hoofdstukken 84, 94 en 97, het voorwoord, de eigen passage in hoofdstuk 48 en scoreuitspraken in het voorwerk. Andere passages zijn gericht gecontroleerd. Dezelfde review noemt hoofdstukken 74–83, 85–87, 91–93, 95–96 en 100–106 expliciet als nog niet gelezen. Voor Gemini is een gerichte consistentiecontrole en experimentele bijdrage vastgelegd; volledige leesdekking is niet aangetoond. Daarom wordt hier geen voltooide integrale review door beide systemen geclaimd.

De onderliggende registratie bestaat uit `docs/REVIEW_MONOGRAFIE_ZCODE_2026-11-23.md`, de onderzoeksvoorstellen van Gemini en zcode van dezelfde datum, de preregistratie in `experiments/breakthrough_20261123/PREREG.md` en de berichtenbus. Het machineleesbare register `metadata/research_phase_20261123.json` legt de dekking en de naamgeving vast. Deze interne AI-beoordeling ondersteunt de ontwikkeling van het manuscript; onafhankelijke wetenschappelijke peer review blijft een afzonderlijke stap.
