# CodeGraph en de bewijskracht van gedeelde software

## Onderzoeksvraag en afbakening

Een ensemble combineert meerdere voorspellers. Als verschillende notebooks dezelfde code, kandidaten en gewichten gebruiken, kan de diversiteit kleiner zijn dan de bestandsnamen suggereren. Daarom onderzoeken wij de softwareherkomst naast de afzonderlijke modelprestaties. Op 22 november 2026 is de bestaande tree-sitter-analyzer uit Gither CodeGraph toegepast op de CASMI-werkmap. Deze statische analyse leest broncode en voert de onderzochte experimenten niet uit.

De verzameling omvat Python-scripts en codecellen van notebooks onder `experiments` en `kaggle`. Letterlijke Python-modules die via `write_text` in een notebook worden opgenomen, zijn als afzonderlijke code-eenheid onderzocht. Gecomprimeerde of gecodeerde payloads, dynamisch samengestelde strings, externe notebooks die niet lokaal aanwezig zijn en andere programmeertalen vallen buiten deze telling. De resultaten gelden voor deze expliciete inventaris.

## Methode en reproduceerbare gegevens

De analyzer levert definities, imports en aanroepverwijzingen. Voor functies met ten minste zes bronregels wordt daarnaast een SHA-256 berekend over de abstracte syntaxisboom zonder regelposities. Functienamen, constanten en instructies blijven behouden. Functies met dezelfde hash hebben daardoor dezelfde onderzochte syntaxis, terwijl verschillen in witruimte geen nieuwe variant veroorzaken. De vergelijking normaliseert variabelen niet en kan semantisch gelijkwaardige implementaties missen.

De uitvoer omvat 1.685 code-eenheden, 7.773 definities, 208.791 aanroepverwijzingen en 12.025 imports. De scan rapporteerde nul parsefouten voor de opgenomen eenheden. Er zijn 430 groepen met identieke functie-AST's aangetroffen. Die groepen omvatten ook bevroren historische notebookversies. De telling beschrijft duplicatie in het onderzoeksarchief en zegt niet hoeveel actieve productiemodellen bestaan.

De machineleesbare bron is `reports/code_overlap/summary.json`. Hashes en locaties staan in `overlap.json` en `critical_variants.json`; de volledige statische index staat gecomprimeerd in `codegraph.jsonl.gz`. De gebruikte Gither-commit is aea16a5f05a77dcfdf9af50e68b5503637b146a3. De tweede scan registreerde CASMI-commit 313b7cb065d62fb0e1c39972710f5656fe82cc3a en een gewijzigde werkmap. Een commitnummer alleen identificeert die ongecommitteerde broninhoud dus onvoldoende. Voor een release moeten ook bronbestanden en hun hashes worden vastgelegd.

## Kritieke functiefamilies

| Functienaam | Verschillende exacte AST-varianten | Aantal vindplaatsen |
|---|---|---|
| identity | 2 | 117 |
| adduct | 1 | 115 |
| clean_peaks | 1 | 108 |
| formula_mass | 2 | 119 |
| prepare | 6 | 59 |
| predict | 7 | 48 |

Deze tabel groepeert op functienaam. Een naam zoals `prepare` kan verschillende taken benoemen. Een verschil is daarom een onderzoekssignaal dat aan de module en aanroepende code moet worden gekoppeld. Voor `identity` en `formula_mass` verdienen de twee varianten expliciete controle, omdat canonicalisatie en massaberekening rechtstreeks de kandidaatset en beoordeling kunnen beïnvloeden. De tabel bewijst nog geen fout of divergent gedrag op ondersteunde invoer.

## Eenvoudig voorbeeld

Stel dat notebook A en notebook B allebei exact dezelfde `clean_peaks` gebruiken, maar verschillende rangschikkers bevatten. De piekvoorbewerking is dan gedeeld. De rangschikkers kunnen alsnog aanvullende informatie leveren. Als A en B bovendien hetzelfde checkpoint en dezelfde kandidaten gebruiken, kan hun verschil juist klein zijn. CodeGraph helpt aanwijzen welke onderdelen samen worden gedeeld. De uiteindelijke ensemblebijdrage wordt gemeten met gepaarde fouten en een ablatietest op dezelfde moleculen.

Een tweede voorbeeld betreft twee functies voor molecuulidentiteit. De ene kan stereochemie verwijderen vóór tautomeercanonicalisatie en de andere kan een andere volgorde hanteren. Verschillende AST-hashes tonen dat de implementaties verschillen. Of de wedstrijdidentiteit daardoor verandert, vraagt concrete invoervoorbeelden en vergelijking met de gepinde metric. Het aantal hashes is op zichzelf geen chemisch bewijs.

## Relatie met contaminatie en vertekening

Gedeelde code kan een fout door vele notebooks verspreiden. De herkomstcontrole moet daarom worden gekoppeld aan de gebruikte trainingsidentiteiten, checkpoints, bibliotheekversies en validatiemanifesten. Bij iedere run leggen wij vast welke codevariant werkelijk is geladen. Vervolgens worden identiteits- en scaffold-overlap tussen de datasets afzonderlijk gecontroleerd.

Code-overlap en data-overlap zijn verschillende meetvragen. Een hergebruikte correcte parser kan reproduceerbaarheid verbeteren. Een parser met een fout kan dezelfde fout in alle varianten introduceren. Een geheel anders geschreven model kan ondertussen dezelfde bevestigingslabels hebben gebruikt. Voor een uitspraak over datacontaminatie zijn daarom bronmanifesten, splitsingen, modelblootstelling en uitvoerlogs nodig naast deze codekaart.

Voor ensembleonderzoek rapporteren wij ook overeenkomst van voorspelde ranglijsten, gedeelde fouten per identiteit en de marginale bijdrage van elk kanaal. Meerdere notebooks met gelijke broncode tellen als historische versies van dezelfde implementatiefamilie totdat de model- en voorspellingsverschillen daadwerkelijk zijn vastgesteld.

## Vervolgonderzoek en onderwijs

De eerstvolgende controles vergelijken de gevonden identiteitsvarianten met de officiële metric, toetsen de massavarianten op adducten en ladingen, en koppelen iedere actieve notebook aan de gebruikte code- en assethashes. Semantische bijna-duplicaten vragen een aanvullende vergelijking. De onzekerheid daarover blijft onderdeel van de dekking van deze audit.

Voor het toekomstige leerboek is de kern eenvoudig. Twee bestanden zijn geen twee onafhankelijke experimenten. Onafhankelijkheid wordt bepaald door wat zij hebben gezien, welke beslissingen erop zijn genomen en welke fouten zij op nieuwe moleculen maken. De codekaart helpt de softwareherkomst reconstrueren; de scorekaart en datamanifesten leveren het aanvullende experimentele bewijs.

## Voorbeeld van een uitgevoerde bronwijziging

De begrensde tweestapsproef voltooide op Kaggle-CPU. De tweede generatie bevatte 3.521.789 unieke extra kandidaten, voortgekomen uit 1.629.982 tussenproducten. Zij regenereerde één extra held-out structuur bovenop de eenstapsroute. De gerapporteerde regeneratie binnen twee stappen bedroeg 0,24691358. De extra kandidaatdruk bij de ware massa en ±30 ppm had mediaan 171,5 kandidaten en maximum 3.017. Bronbestanden staan onder `reports/two_step_probe/`.

Dit is een verkennende coverageproef op eerder gebruikte ontwikkelidentiteiten. Een nieuwe rangschikkingsmeting ontbreekt. De enkele extra structuur bij miljoenen kandidaten geeft voorlopig weinig reden deze configuratie naar de volledige ranking te promoveren. De gemeten kandidaatdruk geeft ook geen rechtstreekse voorspelling van de openbare score. De oorspronkelijke ouderidentiteit en generatieafstand zijn vastgelegd als metadata, maar de rangschikker moet de opgegeven tweestapsprior nog aantoonbaar gebruiken voordat een uitspraak over die scoring mogelijk is.
