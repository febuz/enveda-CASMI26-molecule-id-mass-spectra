# Theorie van de nieuwe methodieken: energieas, zuivering, experts per energie, zoom en wereldmodel

## Waarom eerst de theorie

De vorige hoofdstukken beschrijven wat is gemeten. Dit hoofdstuk legt eerst uit waarom een reeks nieuwe methoden zou moeten werken, en welke voorspellingen daaruit volgen. Pas daarna worden ze getoetst. Een methode met een theoretische verwachting kan worden weerlegd. Een methode zonder theorie kan alleen worden afgesteld, en afstellen op een ontwikkelpaneel is precies de valkuil die hoofdstuk 44 beschrijft.

De methoden hangen samen. Een spectrum is de uitkomst van een fysisch proces, een fragmentatie onder een bepaalde energie. Het wordt meerdere keren gemeten, en elke meting bevat ruis. Daaruit volgen vijf vragen:

- Wat zegt de energie over de fragmentatie?
- Hoe zuiver je de herhaalde metingen?
- Hoe combineer je de voorspellingen per meting?
- Op welke resolutie moet je kijken?
- Hoe leer je het proces zelf?

## 1. De energieas als tijdsdimensie van de fragmentatie

**Het fysische proces.** Bij botsingsgeïnduceerde dissociatie (CID) krijgt een ion door botsingen met een gas interne energie *E*. Boven een drempel *E₀* kan een binding breken. De snelheid waarmee dat gebeurt, volgt in de klassieke RRK-benadering

  k(E) ≈ ν · (1 − E₀/E)^(s−1),

met ν een trillingsfrequentie en *s* het aantal effectieve vrijheidsgraden van het ion. De nauwkeuriger RRKM-theorie verfijnt dit met de toestandsdichtheden van het ion en de overgangstoestand, maar de kwalitatieve les is dezelfde. Het instrument kijkt binnen een vast tijdvenster. Een hogere botsingsenergie geeft een hogere interne energie, dus snellere en meer opeenvolgende breuken binnen dat venster.

Een reeks spectra bij 20, 40 en 60 eV is daarom een momentopname van dezelfde reactie op drie "tijdstippen" van de fragmentatie. In een analogie speelt de energie de rol van tijd: zij markeert drie momentopnamen, maar is zelf geen klok. *(Nuance 21-11: dit is een bruikbare analogie, geen fysische gelijkstelling — de scherpste formulering is die van hoofdstuk 59 ("energie is een interventie, geen klok") en hoofdstuk 70: de laboratoriumenergie is niet de interne energie, en in beam-CID verandert zij de verdeling P(E) terwijl het observatievenster vast blijft. Zie ook docs/BETWISTING_MONOGRAFIE_ZCODE_2026-11-21.md, punt B1 en D2.)*

**Breakdown-curves.** Uit die reeks volgen voorspelbare patronen:

- **De precursor** neemt af met de energie.
- **Primaire fragmenten**, uit één breuk, nemen eerst toe en daarna af, omdat ze zelf verder breken.
- **Secundaire fragmenten**, uit opeenvolgende breuken, verschijnen pas bij hogere energie.
- **Ringopeningen en breuken met een hoge drempel** verschijnen later dan het afsplitsen van labiele groepen, zoals water of een suiker.

**Drie toepassingen.**

1. *Foute pieken herkennen.* Een echte fragmentpiek volgt een glad, meestal eenpiekig profiel over de energie. Een piek die maar in één spectrum voorkomt, of die bij alle energieën even sterk is, past niet bij een fragmentatieproces. Hij is waarschijnlijk ruis, een contaminant of een achtergrondion.
2. *De diepte van een fragment schatten.* De laagste energie waarbij een piek verschijnt (de verschijningsenergie) zegt iets over het aantal breuken dat nodig is. Dat geeft een nieuwe theoretische toets voor een kandidaatstructuur. Verklaart haar fragmentatieboom de vroege pieken met enkele breuken en de late pieken met dubbele breuken of ringopeningen? Een kandidaat die het omgekeerde vraagt, is minder waarschijnlijk.
3. *Conditie voor modellen.* Het vingerafdruknetwerk en het wereldmodel krijgen de energie per spectrum mee. Het wereldmodel kan daardoor leren hoe het spectrum met de energie verandert, en dat is te toetsen (zie paragraaf 5).

**Hoeveel data heeft deze as?** In de zichtbare testset hebben 279 van de 400 moleculen (70 procent) een reeks van ten minste twee losse energieën voor hetzelfde adduct. Daarnaast zijn er 298 samengevoegde spectra over 20, 40 en 60 eV. Het huidige systeem voegt de spectra van een molecuul samen en gooit de ordening over de energie weg.

![Figuur 58.1. Energiereeks van één molecuul uit de wedstrijdtraining. Hogere botsingsenergie breekt de precursor af; precursoroverleving en spectrale entropie per energie staan rechts in elk paneel.](figuren/spec02_energiereeks.png)

![Figuur 58.2. Een testmolecuul zoals het model het ziet: drie spectra bij 20, 40 en 60 eV, zonder structuur. Zo ziet 70% van de test eruit.](figuren/spec10_testmolecuul.png)

## 2. Zuivering als foutcorrectie

**Het beeld.** In quantumfoutcorrectie wordt één logische qubit gecodeerd in meerdere fysieke qubits. Syndroommetingen sporen fouten op zonder de informatie zelf te verstoren, en een decoder kiest de meest waarschijnlijke correctie. De spectra van één molecuul en adduct zijn op dezelfde manier redundante metingen van dezelfde set fragmenten. Een echt fragment is een "logische bit" die in meerdere spectra moet terugkomen. Een ruispiek is een fout in één fysieke meting.

**De herhalingscode (QEC-1).** Het eenvoudigste schema telt voor elke piek de steun: in hoeveel spectra van hetzelfde adduct ligt een piek binnen de massatolerantie? Een piek met steun van minstens 2 blijft staan. Een zwakke enkeling verdwijnt. Een sterke enkeling (minstens 10 procent van de basispiek) blijft staan, omdat energiespecifieke echte fragmenten bestaan.

**Een eenvoudig foutmodel.** Stel dat een spectrum per echte piek met kans *q* uitvalt, en dat er per spectrum onafhankelijk *r* ruispieken uniform over een bereik *L* bij komen. Met drie spectra en tolerantie *δ* geldt dan:

- Een *ruispiek* overleeft alleen als er toevallig een andere piek binnen *δ* in een tweede spectrum ligt. De kans daarop is ongeveer *r · 2δ / L*. Bij *r* = 10, *δ* = 0,005 Da en *L* = 500 Da is dat 0,0002. Zwakke ruispieken verdwijnen dus vrijwel allemaal.
- Een *echte piek* gaat verloren als zij in hoogstens één spectrum voorkomt en zwak is. Die kans is *q³ + 3q²(1−q)*. Bij *q* = 0,2 is dat 0,104. Daarom is de uitzondering voor sterke enkelingen nodig: zij beperkt het verlies tot zwakke, toch al weinig informatieve pieken.

**De grens van het schema: gecorreleerde fouten.** Een contaminant of achtergrondion dat in alle spectra van een molecuul voorkomt, is voor een herhalingscode niet te onderscheiden van een echt fragment. Het is een "logische fout", net als gecorreleerde ruis in quantumhardware. Daarvoor zijn andere syndromen nodig:

- **Een kruissyndroom over moleculen.** Een piek op exact dezelfde m/z die in veel ongerelateerde moleculen voorkomt, is waarschijnlijk een achtergrondion (QEC-2).
- **Stabilizer-checks uit de natuurkunde.** Een fragment kan niet zwaarder zijn dan de precursor (E1). Isotooppatronen hebben voorspelbare verhoudingen. Een neutraal verlies moet bij de massa van de precursor passen.
- **Het energieprofiel (paragraaf 1).** Een piek die over de energie constant blijft, is verdacht.

**Volgorde.** Zuivering hoort vóór elk model. Modellen leren van wat ze zien. Een ruispiek die in de training zit, wordt een patroon dat het model probeert te verklaren. Dat geldt voor de rangschikker, het vingerafdruknetwerk en het wereldmodel.

![Figuur 58.3. QEC-1 op twee spectra van één molecuul. Blauw: steun in het andere spectrum; groen: sterke enkeling (blijft); rood: zwakke enkeling (wordt verwijderd). Met twee kopieën verdwijnen ook echte fragmenten.](figuren/spec07_qec1.png)

## 3. Experts per energie en een poort die weegt

**Het probleem.** Een molecuul heeft gemiddeld drie spectra. Het huidige vingerafdruknetwerk voorspelt per spectrum bitkansen en middelt die. Middelen is optimaal als alle spectra even informatief zijn. Dat zijn ze niet. Bij 20 eV kan de precursor domineren en zijn er weinig fragmenten. Bij 60 eV kan het spectrum uit kleine, weinig specifieke fragmenten bestaan. Een spectrum kan ook zwak of ruisig zijn.

**Drie manieren om te combineren.**

1. *Gemiddelde van de kansen* (huidig). Robuust, maar een slecht spectrum trekt het geheel naar zich toe.
2. *Product van experts.* Als de spectra onafhankelijke bewijzen zijn, is de juiste combinatie in Bayesiaanse zin het product van de afzonderlijke waarschijnlijkheden, dus de som van hun logaritmen. Dat is scherper, maar gevoelig voor één overtuigd verkeerd spectrum. *(Caveat 21-11: de onafhankelijkheid is hier een zwakke aanname — spectra van hetzelfde molecuul en adduct delen het fragmentatieproces en instrument, dus hun fouten zijn positief gecorreleerd en een product telt bewijs dubbel; zie hoofdstuk 62 en docs/BETWISTING_MONOGRAFIE_ZCODE_2026-11-21.md, punten B3 en D3. De getemperde poortvariant is daarom de primaire kandidaat.)*
3. *Gewogen experts met een poort.* Een classifier schat per spectrum de kans dat zijn voorspelling juist is. Daarvoor gebruikt hij de energie, het aantal pieken na zuivering, de zekerheid van de bitkansen (entropie) en de marge tussen de twee beste kandidaten. De combinatie wordt dan een gewogen som van logaritmen, met gewichten die uit die kansen volgen: een getemperd product van experts.

Dit is hetzelfde patroon als de cascade uit hoofdstuk 52, maar op het niveau van spectra in plaats van moleculen. Er geldt dezelfde les. Een harde keuze voor één spectrum is kwetsbaar voor fouten van de poort. Zachte gewichten zijn veiliger.

**Wat te verwachten.** Een orakel dat telkens het beste spectrum kiest, geeft de bovengrens. Het gemiddelde is de ondergrens die nu wordt gehaald. De poort is nuttig als zij een substantieel deel van die afstand overbrugt, op ongeziene identiteiten, zonder het gemiddelde in een groep te verslechteren.

## 4. Zoom: resolutie, bemonstering en convolutie

**Bemonstering op de m/z-as.** Een timsTOF meet massa met een nauwkeurigheid van enkele ppm. Bij 500 dalton is dat 0,0025 tot 0,005 dalton. Een binbreedte bepaalt wat het model kan onderscheiden.

- Bins die veel smaller zijn dan de nauwkeurigheid, verdelen één ion over meerdere bins. Dezelfde piek valt dan in verschillende metingen in verschillende bins, een vorm van aliasing.
- Bins die breder zijn dan de afstand tussen chemisch verschillende ionen, voegen die samen. C₂H₄ en CO verschillen 0,036 dalton. Een bin van 0,1 dalton ziet dat verschil nog net. Een bin van 1 dalton ziet het niet.

Er is dus geen enkele juiste zoom. Een uitgezoomde weergave (1 Da) vangt patronen in nominale massa's. Een ingezoomde weergave (0,01 Da) vangt het massadefect, en daarmee de elementsamenstelling. Een representatie over meerdere schalen combineert beide. De Fourier-codering van de transformer is zo'n representatie, met lage frequenties als uitgezoomd en hoge als ingezoomd.

**Convolutie.** Een convolutioneel netwerk is translatie-equivariant: het herkent een patroon waar het ook staat. Op de as van absolute m/z is dat maar ten dele zinvol, want een fragment op 91 betekent iets anders dan op 191. Op de as van neutrale verliezen (precursor min fragment) en op afstanden tussen pieken is het wel zinvol. Een verlies van 18,011 (water) of 162,053 (hexose) betekent overal hetzelfde, en een isotoopafstand van 1,00335 ook. Daarom krijgt het CNN twee kanalen: fragmenten en verliezen. Verwijde convoluties geven het netwerk receptieve velden over meerdere schalen, een tweede vorm van multi-zoom.

**Voorspelling.** Voor de herkende groep, waar bibliotheekovereenkomst telt, is een fijne zoom van 0,01 tot 0,1 dalton waarschijnlijk het beste. Voor de onbekende groep hangt het af van welke informatie het netwerk kan benutten. Het massadefect vraagt een fijne zoom, het patroon van verliezen een grovere. Dat is een vraag voor de architectuurzoektocht, niet voor intuïtie.

![Figuur 58.4. De zoom: dezelfde ±3 Da rond de basispiek, gebind met 0,01, 0,1, 0,5 en 1 Da.](figuren/spec08_zoom.png)

## 5. Een wereldmodel in plaats van een generatief model

**Het principe.** LeCun stelt dat autoregressieve modellen, die elk detail voorspellen, ongeschikt zijn om de fysieke wereld te modelleren. Een joint-embedding predictive architecture (JEPA) voorspelt in een ingebedde ruimte, en dus alleen wat voorspelbaar is. Voor spectra betekent dat het volgende. Een generatief model moet ook ruispieken en precieze intensiteiten voorspellen. Een JEPA-model voorspelt de inbedding van het spectrum uit de structuur en de meetomstandigheden, en kan het onvoorspelbare negeren.

Er is een directe band met paragraaf 2. Zuivering verwijdert wat niet bij het proces hoort, en het wereldmodel leert wat wel bij het proces hoort. Het eerste maakt het tweede makkelijker.

**Toetsen voor begrip.** Een wereldmodel is pas een wereldmodel als het de *werking* van het proces vat, niet alleen een correlatie. Drie toetsen meten dat. Elke toets vergelijkt een voorspelde verschuiving in de inbedding met een gemeten verschuiving:

- **Adductverschuiving:** dezelfde stof als [M+H]⁺ en als [M+Na]⁺.
- **Energieverschuiving:** dezelfde stof bij 20 en bij 60 eV.
- **Biochemische stap:** een ouderstof en haar product na één methylering, hydroxylering, glucosylering of acetylering, op producten die het model nooit heeft gezien.

Een model dat alleen herkent, haalt hier niets. Een model dat begrijpt, voorspelt de richting van de verandering.

### 5b. JEPA als snelle voorselectie: meer snelheid, minder rekenwerk

Op 22 november vroeg de eigenaar of de JEPA-aanpak ook snelheid en rekenwerk kan besparen. Het antwoord is ja, en wel op de plek waar de pijplijn het duurst is. Deze paragraaf legt het idee vast als ontwerp met een vooraf vastgelegde beslisregel. Het staat in de serverbacklog als item G7.

**Waar de rekentijd nu zit.** In de uitvoeringstest kostte een volledig gescoord molecuul ongeveer 5,4 seconden op een CPU. Het grootste deel daarvan zijn de RDKit-fragmentkenmerken: voor elke kandidaat in het massavenster worden breukhypothesen opgebouwd en tegen het spectrum gelegd. De kosten groeien lineair met het aantal kandidaten $N$. In de eigen catalogus is $N$ enkele honderden. In de PubChem-vensters (hoofdstuk 55) is de mediaan ongeveer $10^4$. Het eigen PubChem-kanaal (T10) past daardoor niet binnen de looptijd van het notebook, tenzij het aantal kandidaten vóór de dure stap omlaag gaat.

**Het idee.** LeCuns *joint-embedding predictive architecture* voorspelt niet het volledige signaal, maar een samenvatting ervan in een geleerde inbeddingsruimte [LeCun 2022; Assran e.a. 2023]. Ons wereldmodel (paragraaf 5, hoofdstuk 74) heeft twee delen:

- een encoder $g$ die van het gemeten spectrum een inbedding $\mathbf{z} = g(\mathbf{x})$ maakt;
- een voorspeller $h$ die uit de vingerafdruk $\mathbf{f}_i$ van kandidaat $i$ en de meetomstandigheden $\mathbf{c}$ (adduct, botsingsenergie) voorspelt welke inbedding die kandidaat zou geven.

De voorspelde inbeddingen van alle kandidaten staan genormaliseerd als rijen in $\hat{\mathbf{H}}$. De score van alle kandidaten is dan één matrix-vectorproduct:

$$
\mathbf{s}^{\mathrm{JEPA}} = \hat{\mathbf{H}}\,\hat{\mathbf{z}}, \qquad \hat{\mathbf{H}}_{i\cdot} = \frac{h(\mathbf{f}_i,\mathbf{c})^\top}{\lVert h(\mathbf{f}_i,\mathbf{c})\rVert_2}, \qquad \hat{\mathbf{z}} = \frac{g(\mathbf{x})}{\lVert g(\mathbf{x})\rVert_2}
$$

Alleen de $K$ kandidaten met de hoogste $s^{\mathrm{JEPA}}$ gaan door naar de dure fragmentkenmerken en de rangschikker. Dit is een cascade van twee niveaus, zoals de eigenaar eerder vroeg: een goedkoop, breed model filtert, en een duur, precies model beslist.

**Het rekenkostenmodel.** Noem $c_{\mathrm{emb}}$ de kosten per kandidaat voor vingerafdruk en voorspeller, en $c_{\mathrm{frag}}$ de kosten van de fragmentkenmerken. De versnelling van de fragmentstap is

$$
S(K) = \frac{N\,c_{\mathrm{frag}}}{N\,c_{\mathrm{emb}} + K\,c_{\mathrm{frag}}} \;\xrightarrow{\;c_{\mathrm{emb}}\ll c_{\mathrm{frag}}\;}\; \frac{N}{K}
$$

Met $N = 10^4$, $K = 200$, $c_{\mathrm{frag}}\approx 10$ ms en $c_{\mathrm{emb}}\approx 0{,}1$ ms is dat $S = 100\,\mathrm{s}/(1\,\mathrm{s} + 2\,\mathrm{s})\approx 33$. Op de GPU zakt $c_{\mathrm{emb}}$ nog een orde, en dan nadert $S$ de grens $N/K = 50$. Voor de eigen catalogus, met $N$ rond 500, levert het minder op: $S\approx 2{,}4$. Daar is het vooral een veiligheidsmarge voor de looptijd bij een grotere verborgen test.

**Wat het kost aan nauwkeurigheid.** Een voorselectie kan alleen schaden als de juiste structuur buiten de top-$K$ valt. Noem $\rho_K = P(r^{\mathrm{JEPA}}\le K)$ de **terugvinding** bij $K$. De verwachte MRR na de cascade is dan begrensd door

$$
\mathrm{MRR}_{\mathrm{cascade}} \;\ge\; \mathrm{MRR}_{\mathrm{vol}} - (1-\rho_K)\,\mathbb{E}\!\left[\frac{1}{r^{\mathrm{vol}}}\,\middle|\,r^{\mathrm{JEPA}} > K\right] \;\ge\; \mathrm{MRR}_{\mathrm{vol}} - (1-\rho_K)
$$

De slechtste geval-grens is dus het missercijfer zelf. Bij $\rho_K = 0{,}99$ kost de voorselectie hoogstens 0,01 MRR, en in de praktijk veel minder. Kandidaten die het wereldmodel slecht vindt, staan zelden bovenaan bij het volledige model.

**Waarom JEPA en geen generatief model.** Een generatief model voorspelt het volledige spectrum, piek voor piek, inclusief ruis, contaminanten en intensiteitsschommelingen die niet uit de structuur volgen. Dat is duur om te trainen en om te evalueren. Het is ook gevoelig voor precies de verstoringen uit hoofdstuk 74. JEPA voorspelt in een ruimte waarin de encoder heeft geleerd die onvoorspelbare details weg te laten. Daarin zit een tweede les van 21 november. De filters E1a, E1b en QEC-1 probeerden ruis *vóór* het model met vaste regels weg te halen, en verloren echte informatie. Een JEPA-encoder *leert* welke variatie structuur is en welke ruis, zonder vaste drempel.

**Beslisregel, vooraf vastgelegd.** Eerst op het NP-ontwikkeldeel en daarna op het verse panel:

1. terugvinding $\rho_{200}\ge 0{,}99$ voor klasse 1 en 2;
2. MRR van de cascade niet-inferieur aan het volledige model ($\ge -0{,}005$);
3. een fragmentstap die minstens vijf keer sneller is.

Alleen als alle drie de voorwaarden gelden, komt de voorselectie in het notebook. Ze is dan ook de sleutel om het eigen PubChem-kanaal binnen de looptijd te krijgen.

**Afhankelijkheden en wat het níet is.** De voorselectie hangt af van een getraind wereldmodel (G2). Het Colab-notebook daarvoor staat klaar. Ze is uitdrukkelijk iets anders dan JAX, de compiler van Google. JAX versnelt numerieke code, maar het knelpunt hier is RDKit op de CPU, en de bibliotheekzoektocht draait al als GPU-matrixproduct.

*Bronnen:* LeCun, Y. (2022). A path towards autonomous machine intelligence. *OpenReview*, versie 0.9.2. · Assran, M. et al. (2023). Self-supervised learning from images with a joint-embedding predictive architecture. *Proceedings of CVPR 2023*, 15619–15629. · Bardes, A., Ponce, J. & LeCun, Y. (2022). VICReg: variance-invariance-covariance regularization for self-supervised learning. *ICLR 2022*.

## 6. Theorie boven bibliotheek, en waarom dat over rekenkracht gaat

Bibliotheekherkenning is zoeken: de kosten groeien met de omvang van de bibliotheek, en de opbrengst stopt bij stoffen die er niet in staan. Theoretische herkenning is generaliseren. Fragmentverklaring, voorspelde vingerafdrukken, het massadefect en straks het wereldmodel werken ook voor een stof die nooit is gemeten. *(Nuance 21-11: "één goed model vervangt de bibliotheek" is hier een beginsel en een richting, geen bewezen stelling — de sterkste systemen in het veld (MS2Query, DreaMS) zijn juist hybriden van bibliotheek en geleerd model, en de eigen metingen hieronder steunen vervanging vandaag niet; zie docs/BETWISTING_MONOGRAFIE_ZCODE_2026-11-21.md, punten B2 en D3.)*

De metingen in dit project laten zien waar de grens nu ligt. De huidige rangschikker leunt voor 41 procent op bibliotheekkenmerken. Een rangschikker die tijdens de training bibliotheekkenmerken in de helft van de groepen niet ziet (variant D), leunt er voor 6 procent op en verliest 0,010 — en mist daarmee de vooraf gestelde non-inferioriteitsdrempel (−0,005); de theory-only variant T verliest 0,052. Geen van de theorievarianten (T/D/B) is volgens de vooraf vastgelegde regels gepromoveerd. Elke verbetering van de theoretische kenmerken (zuivering, energieprofielen, fijnere zoom, het wereldmodel) kan het mogelijk maken om minder op de bibliotheek te leunen, maar tot die toetsen slagen, is de bibliotheek een dragende component. *(Correctie 21-11: de eerdere formulering "verliest maar 0,010 ... De richting is duidelijk" gaf de prereg-beslissing onjuist weer; zie docs/BETWISTING_MONOGRAFIE_ZCODE_2026-11-21.md, punt B2.)*

## 7. De volgorde waarin de methoden samenkomen

Uit de theorie volgt een vaste volgorde. Elke stap gebruikt de uitvoer van de vorige.

1. **Zuivering (foutcorrectie):**
   - herhalingscode over de spectra van een molecuul;
   - stabilizer-checks uit de natuurkunde (geen piek boven de precursor, isotopen, energieprofiel);
   - kruissyndroom over moleculen voor contaminanten.
2. **Energiekenmerken:** precursoroverleving, verschijningsenergieën en de energieconsistentie van fragmenthypothesen.
3. **Representatie:** multi-zoom, met een Fourier-transformer of een CNN op fragment- en verlieskanaal, gekozen door de architectuurzoektocht op de onbekende groep.
4. **Experts per energie met een poort:** gewogen combinatie van de voorspellingen per spectrum.
5. **Wereldmodel:** latente voorwaartse score als extra signaal, met wereldtoetsen als kwaliteitsbewijs.
6. **Rangschikker:** klassengemengd, met documentatieprior, minder leunend op de bibliotheek naarmate de theorie sterker wordt.
7. **Kandidaatlagen:** PubChem en de biochemische uitbreiding, met de rangschikker als filter.
8. **Fusie** met de openbare pijplijn, eventueel met gewichten per molecuul uit gekalibreerde banden. *(Status 21-11: teruggetrokken door eigenaarsbesluit — zero-trust; de fusiekernel is verwijderd en deze stap is voor inzendingen gesloten. Opvolger: fusie van eigen motoren, na de fresh-panel-toets. Status 23-11: buiten beschouwing tot de laatste dag (14-12), alleen als GPU-capaciteit overblijft; de voorbereiding is vastgelegd in het AUDIT-dossier ("Owner decision fusion").)*

## 8. De testreeks

Elke methode krijgt een vooraf vastgelegde toets met een beslisregel, een panel en een rekenplaats. De volgorde volgt paragraaf 7. Een toets die faalt, houdt de volgende niet tegen als die er niet van afhangt.

| # | Toets | Panel | Beslisregel (vooraf) | Rekenplaats | Eigenaar | Status |
|---|---|---|---|---|---|---|
| T1 | Zuivering QEC-1, herhalingscode | NP-ontwikkeldeel + S1 (timsTOF, energiereeksen) | NP niet-inferieur (≥ −0,005); S1 klasse 2/3 ≥ +0,011, schoon of verstoord | Kaggle-CPU | Claude | **niet aangenomen** (21-11 20:20 UTC: R+fp+pop clean −0,0061 < −0,005-drempel; consequentie: zuivering via redundantie vergt ≥ 3 onafhankelijke kopieën, zie paragraaf 2 en de QEC-les) |
| T2 | Ruiscorrectie E1a/E1b: niet boven de precursor, isotopen, top-k per venster | NP-ontwikkeldeel | ≥ +0,011, verstoord ≥ 0, geen klasse < −0,01 | Kaggle-CPU | Claude | **niet aangenomen** (21-11: schoon +0,001/+0,002, verstoord −0,005/−0,004) |
| T3 | Experts per energie: gemiddelde, product, orakel, poort | Validatie-identiteiten met meerdere spectra, per groep | Poort overbrugt ≥ 30% van de afstand tussen gemiddelde en orakel, zonder verlies per groep | eigen server | Claude | backlog G3 |
| T4 | Energiekenmerken: overleving, verschijningsenergie, energieconsistentie | S1 + Enveda-trainingsdata (enveda-180 alleen ontwikkeling) | Rangschikker met energiekenmerken ≥ +0,011 op S1 | Kaggle-CPU | Claude | te bouwen |
| T5 | Zoom en CNN in de architectuurzoektocht | Onbekende groep, ongeziene helft | Beste familie en zoom per groep, uitgelezen in het register | eigen server | eigenaar, Claude | klaar voor 22-11 |
| T6 | Zoom van de bibliotheekzoektocht (0,02 / 0,5 tegen 0,1 Da) | NP-ontwikkeldeel | Als T2 | Kaggle-CPU | Claude | voorbereid |
| T7 | Wereldmodel en drie wereldtoetsen | Validatie, per groep | Elke wereldtoets ≥ 0,2 boven het nulmodel, ≥ 60% in de goede richting | eigen server | Claude | klaar voor 22-11 |
| T8 | Kruissyndroom voor contaminanten (QEC-2) | S1 + test, zonder labels | Aandeel verwijderde terugkerende pieken; effect als T1 | Kaggle-CPU | Claude | na T1 |
| T9 | Biochemische uitbreiding: terugvinden en rang van nieuwe stoffen | Vers panel (waarheid uit de catalogus) | Gewonnen juiste eerste antwoorden > verloren | Kaggle-CPU | Claude | na het verse panel |
| T10 | PubChem-kanaal met formulegrens en voorselectie | Vers panel | Als T9 | Kaggle-CPU | Claude | ingediend als V12: publiek +0,007 tegen V10, adoptieregel (≥ +0,020) niet gehaald; dekking 98,1% (M1); voorselectie onderzocht in H1 *(correctie 23-11, zcode: hier stond "Codex, loopt (dekking)")* |
| T11 | Opnieuw: rangschikker met bibliotheek-dropout, na T3–T7 | Vers panel | Niet-inferieur en ≥ 30% minder bibliotheekafhankelijk | Kaggle-CPU | Claude | na T3–T7 |
| T12 | Zekere routering (≥ 0,9 / ≤ 0,1) naar specialisten | Vers panel | ≥ +0,011, geen groep slechter | Kaggle-CPU | Claude | na het verse panel |

**Bevestiging.** De winnaars van T1–T12 gaan samen naar het verse bevestigingspaneel van Codex: 1.000 ontwikkel- en 200 afgesloten controle-identiteiten, met ringskeletten die disjunct zijn van de training. Pas na die ene bevestiging komen ze in het inzendnotebook, met een vooraf vastgelegd venster op het klassement. *(Correctie 24-11: in de praktijk is van deze volgorde afgeweken. V14 en V15 (23-11) en V16 en V17 (24-11) zijn op besluit van de eigenaar als verkennende externe toetsen ingediend, zonder deze bevestiging. Bij V14 en V15 was de kalibratiepoort niet gehaald. Alle vier staan nog op PENDING. CONFIRM-200 is pas sinds de voltooiing van FPNet-foldsafe-v5 (23-11, rond 22:04 UTC) bruikbaar en is nog niet gescoord. Bron: AUDIT, "Z1 outcome"; bus #259, #264 en #265.)*
