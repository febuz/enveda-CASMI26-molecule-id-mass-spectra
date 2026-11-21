# Twee inferentieroutes: bibliotheekherkenning en nieuwe spectra

## Het doel is niet één soort kennis

Een robuust identificatiesysteem moet twee operationeel verschillende vragen beantwoorden. Ten eerste: staat deze verbinding al in een toegestane spectrabibliotheek, of lijkt het spectrum op een eerder gemeten verbinding? Ten tweede: wat is een plausibele structuur wanneer de juiste structuur niet in de bibliotheek staat? Een brede bibliotheek en bibliotheekgetrainde modellen zijn waardevol voor de eerste vraag. Ze kunnen voor de tweede vraag kandidaten en representaties leveren, maar mogen niet ongemerkt worden voorgesteld als bewijs van generalisatie.

Deze scheiding maakt het systeem bruikbaarder en de evaluatie eerlijker. Een gebruikersinterface kan een exacte identiteitsmatch tonen met de bron en spectra-overeenkomst; een modeluitkomst zonder bekende referentie krijgt een lagere, anders onderbouwde status. De wedstrijdscore blijft intussen de vooraf vastgelegde rangschikkingsmaatstaf over de volledige querypopulatie.

## Route A: herkenning in brede bibliotheken

De herkenningsroute doorzoekt zo breed mogelijke bronnen waarvan gebruik volgens de wedstrijdregels en de afzonderlijke licentievoorwaarden is toegestaan. Voor elke referentie worden bron-URL, record-ID, licentie, instrument, ionisatie, precursor/adduct, collision energy, preprocessing, datum en hash bijgehouden. Exacte duplicaten worden met de wedstrijdidentiteitssleutel samengevoegd; de originele records blijven herleidbaar.

Resultaten worden als afzonderlijke categorieën vastgelegd:

1. **Exacte structuurmatch:** de referentiestructuur heeft dezelfde wedstrijdidentiteit als de voorspelde structuur.
2. **Spectrale buur:** één of meer piek- of embeddingmethoden vinden een verwante referentie, maar de structuuridentiteit is niet gelijk.
3. **Voorgetrainde modeluitkomst:** een model levert een embedding, fingerprint of kandidaatprior zonder controleerbare query-spectrum-hit.

Per antwoord registreren we of de structuur voorkomt in train, ontwikkelfolds, de openbare kandidaatcatalogus of bekende pretrainingbronnen. Bij onbekende blootstelling blijft het label onbekend. Een bibliotheekhit is legitieme herkenning als de bron is toegestaan, maar kan geen onafhankelijke generalisatieclaim dragen als de verbinding al in de trainingsbronnen kan hebben gezeten. Recente evaluaties in moleculaire MS-literatuur tonen waarom deze provenance en target-exclusie nodig zijn: overlap, shortcuts en metriekimplementatie kunnen gerapporteerde benchmarks vertekenen.

Voor CASMI toetsen we de brede zoekroute op een aparte set met queriespectrumduplicaten uit referenties verwijderd. We rapporteren hit@k, recall@25, MRR, top-1 en latency; daarnaast splitsen we exact herkenbare bibliotheekverbindingen uit van identiteit- en scaffold-nieuwe verbindingen. Geen score wordt opgehoogd door de correcte structuur achteraf aan een kandidatenlijst toe te voegen.

## Route B: inferentie voor nieuwe spectra

De nieuwe-spectra-route begint met het bewijs dat het instrument werkelijk heeft gemeten. In positieve of negatieve ionmodus wordt een geladen ion waargenomen; de precursor, charge state en mogelijke adducten begrenzen de neutrale massa en formule. Als een MS1-isotopenpatroon beschikbaar is, levert dit aanvullende beperkingen op voor elementen zoals chloor, broom en zwavel. Zonder MS1 of betrouwbaar isotopenpatroon wordt die informatie expliciet als ontbrekend behandeld, niet door een model verzonnen.

Vervolgens worden formulehypotheses en kandidaatstructuren gegenereerd of opgehaald. Fragmentmassa's en neutrale verliezen worden aan mogelijke atoomformules gekoppeld; een fragmentgraph legt vast welke fragmenten uit grotere ionen kunnen ontstaan. MIST-achtige formule/fingerprintvoorspellingen en DreaMS-achtige spectrumrepresentaties zijn aanvullende rangschikkingssignalen. DreaMS is op tientallen miljoenen openbare tandem-MS-spectra zelf-supervised getraind en heeft voor bibliotheekretrieval en verwante taken sterke benchmarkresultaten laten zien. Die schaal maakt het een waardevolle herkenningscomponent; dezelfde schaal maakt uitgebreide exposure-audits belangrijk.

Een volgende stap is een kandidaat-specifieke voorwaartse toets. Een model zoals GLACIER of ICEBERG voorspelt welke fragmenten een kandidaat zou kunnen leveren; de voorspelling wordt met waargenomen massa's, intensiteitsverhoudingen en, indien gemeten, meerdere botsingsenergieën vergeleken. Dit is geen bewijs dat een voorspelde piek chemisch uniek is. De score moet bijvoorbeeld verschillen tussen structurele isomeren en niet alleen gedeelde formule- of klassefragmenten belonen.

Voor ontbrekende structuurkandidaten kan een GEMS-achtige methode worden onderzocht: start bij een formule-compatibele graaf en pas beperkte binding-edits toe die formule en valentie behouden. De methode is in 2026 als preprint voorgesteld; gerapporteerde benchmarks zijn geen CASMI-resultaat en moeten onafhankelijk op vaste CASMI-ontwikkelsets worden gereproduceerd. Voor deze toets beperken we het aantal edits en inferentietijd vooraf, vergelijken met retrieval-only en V5, en rapporteren geldige structuurfractie, kandidaatrecall, MRR@25, top-1 en runtime. De afgescheiden holdout blijft gesloten.

## Ionisatie, protonatie en energierespons

De experimenteel zinvolle microscopische vragen zijn welke ionsoort gevormd kan zijn, welke adduct en ladingstoestand plausibel zijn, en waar het proton in kandidaat-ionen mogelijk zit. De protonatieplaats is vaak niet direct vast te stellen uit één MS/MS-spectrum. Daarom behandelen we protomeren als alternatieve hypotheses en wegen we hun voorspelde fragmentatie gezamenlijk, in plaats van één exact protonlocatie-label te claimen.

Collision energy is een acquisitie-instelling, geen directe meting van interne energie. Alleen bij werkelijk gemeten, onderling vergelijkbare spectra over meerdere energieën kunnen we energie-afhankelijke fragmentverschijning of relatieve branching curves berekenen. Als alle pieken per spectrum zijn genormaliseerd, zijn absolute ionflux en absolute opbrengst verloren gegaan. We kunnen dan hoogstens relatieve intensiteitsverandering beschrijven. Het woord *decay* duidt hier op gasfase-ionfragmentatie/dissociatie, niet op radioactief verval.

Quantumchemie kan helpen om kandidaat-specifieke protomeren te rangschikken of relatieve fragmentatiebarrières te schatten. Deze berekeningen zijn gevoelig voor conformerkeuze, functionaal, basisset, ladingsmodel en vrije-energiecorrecties. Daarom dienen zij als onzeker, offline tie-break bewijs voor een kleine kandidaatset, niet als universele piekverklaring. Een quantumcomputing- of entanglementclaim vereist een afzonderlijke meetbare hypothese en bewijs dat de beschikbare instrumentdata zulke informatie dragen.

## Wat gewone MS niet meet

Massaspectrometrie meet m/z en, afhankelijk van acquisitie, relatieve ionintensiteiten. Zij meet niet de interne quarkstructuur van de atoomkern. Atomaire kernstructuur en quarkdynamica liggen buiten de chemische resolutie van een tandem-MS-experiment. Ook moleculaire quantumverstrengeling wordt niet uit een standaard LC-MS/MS-spectrum afgelezen. Elektronenconfiguratie, orbitaalbezetting en ladingsverdeling kunnen voor een kandidaat theoretisch worden berekend, maar staan niet als directe meetkanalen in het spectrum. Deze ideeën zijn dus geen invoerfeatures en worden niet als verklaring van een succesvolle identificatie gepresenteerd.

## Een toetsbare innovatiehypothese

De vernieuwende hypothese is een **blootstellingsbewuste tweeroute-inferentie met formule-beperkte isomeerverfijning**: eerst wordt herkenning van eerder gemeten chemie benut en gelabeld; voor kandidaten buiten die route combineert het systeem formulehypotheses, onzekerheid in iontoestanden, energie-geconditioneerd fragmentbewijs en beperkte formule/valentiebehoudende structuur-edits. Het doel is dat de tweede route beter met ongeziene identiteiten en skeletten omgaat zonder dat de eerste route evaluatiescores kunstmatig verhoogt.

De hypothese geldt pas als ondersteund na vooraf vastgelegde, identity-, scaffold- en bron-disjuncte metingen. Meet MRR@25, top-1, recall@25, fingerprint-RMSE waar voorspellingen veranderen, calibratie, stress-MRR, runtime en geheugen. Houd bibliotheekbekende, ongeziene identiteit en ongezien skelet in aparte rapporten. Voor iedere externe modelbron worden licentie, hashes, trainset-overlap en onbekende blootstelling vermeld. Promotie vereist een positieve gepaarde MRR-interval op de gesloten bevestigingsset, zonder overschrijding van de vooraf vastgelegde minima voor top-1 en robuustheid. Zonder die uitkomst blijft de methode een onderzoeksvoorstel.

## Literatuur die de ontwerpkeuzes motiveert

MassSpecGym biedt taken voor retrieval, simulatie en structuurvoorspelling en benadrukt dat deze taken apart geëvalueerd moeten worden. De 2026-studie *MassSpecGym in the Wild* inventariseert leakage, shortcuts en implementatieproblemen in bestaande evaluaties. DreaMS toont de kracht van self-supervised spectrale representaties en brede bibliotheekannotations. GEMS biedt een recente route om kandidaatstructuren als zoekprobleem over isomeergrafen te verfijnen. Samen ondersteunen deze bronnen de architectuur en de noodzaak van strenge validatie; zij bewijzen niet dat de voorgestelde combinatie CASMI-scorewinst oplevert.
