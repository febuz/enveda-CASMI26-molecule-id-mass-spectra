# Hervatting van het oude V30-onderzoek

Werkitem [#117](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/issues/117).
Dit is een onderzoeksnaam, geen nieuwe officiële model-major.

De historische V30-proef op Kaggle v2 is afgerond zonder promotie. FRESHDEV MRR
was 0.326054 voor de basis, 0.310295 voor fragmentparen A, 0.325316 voor
plaatsbepaling B en 0.317857 voor A+B. Deze negatieve uitkomst blijft behouden.
De huidige hervatting onderzoekt eerst gegevensbehoud voordat een andere
rangschikstrategie wordt getraind.

## Wat de nieuwe uitvoer bewaart

- Kandidaatrijen vóór feature-reductie en metric-dedup, inclusief alle beschikbare
  oorspronkelijke kolommen. Het bron-SMILES wordt niet door de metric overschreven.
- Canoniek isomeer-SMILES en een exacte representation key voor structuuronderzoek,
  volledige Standard InChIKey als aparte structuurmetadata, en de officiële
  stereo-vrije, tautomeergecanonicaliseerde InChIKey14 voor score en aliasgroepen.
  Een volledige Standard InChIKey bewaart niet noodzakelijk elke tautomeervariant.
- Alle bevroren spectrum-rij-ID's per query, ruwe pieken, precursor/adduct,
  oorspronkelijke botsingsenergie plus eenheden, genormaliseerde eV-lijsten,
  instrument en ionisatiemodus, voor zover aanwezig in de bron.
- Query-structuurannotaties in een apart labels-bestand. Zij komen niet in de
  acquisition-contexttabel of de expliciete model-contextprojectie.
- Bronbestanden, hashes, ontbrekende metadata en onopgeloste stereocentra.

Een rich sidecar kan alleen behouden wat zijn bron nog bevat. Nul stereotokens
bewijst niet dat deduplicatie de oorzaak is en herstelt geen verdwenen stereochemie.
Nieuwe kandidaatvarianten moeten uit herleidbare bronrecords komen. De complete
bronvariant-unie en de exacte-stereo-doelset moeten dus nog apart worden opgebouwd.
Er wordt geen absolute stereo-identificatie uit uitsluitend MS/MS geclaimd.

## Integratie met Claude's bestaande export

`prepare_e5_full.py --out NIEUWE_MAP --rich-retention` bewaart de kandidaten en
alle bronmetingen voordat de numerieke kenmerken worden berekend. De bestaande
numerieke berekening en finale metric-unieke export blijven gelijk. Zonder de
expliciete optie wordt geen bronbehoud geclaimd. Een bestaande numerieke partitie
zonder bijbehorende sidecar wordt in rich-modus geweigerd. Gebruik een nieuwe
uitvoermap, wijzig de bestaande campagne niet.

`retention_row_id` is lokaal aan een gehasht sidecarbestand. Gebruik altijd
`(sidecar_sha256, retention_row_id)` voor een unieke verwijzing, plus de originele
bron-ID wanneer die beschikbaar is. De module bedenkt geen upstream-record-ID.

## Eerste concrete uitvoering

De CPU-kernel `develuse/casmi26-v30-rich-retention-contract` verifieert enantiomeer-,
E/Z- en tautomeervoorbeelden, atoomvolgorde, onbekende stereo, chirale versus
niet-chirale fingerprints, behoud van meeteenheden, scheiding van labels,
source-row alignment, ongewijzigde numerieke basiswaarden en hash-afwijzingen.
Dit is contract-/chemievalidatie, geen kwaliteitsscore of productiepariteit.

`audit_available_data.py` maakt daarnaast een export van twaalf vooraf bepaalde
R3TRAIN-querygroepen. R3HOLD/CONFIRM blijven gesloten. De run leest kandidaat- en
spectrumgegevens op node2, onder Claude's cap95 en nice19, met vier Polars-threads.
Er wordt geen model getraind en geen GPU gebruikt. Metadata-aantallen zijn geen
bewijs van een betere rangschikking.

## Volgende kwaliteitsproef

Vooraf worden een bevroren kandidatenunie, bronvariant-crosswalk, volledige
uitsluitingen en contextbeschikbaarheid vastgelegd. Vergelijk op dezelfde TRAIN/DEV
identiteiten en dezelfde metrisch unieke kandidaten:

1. de oorspronkelijke numerieke V30-basis;
2. dezelfde basis plus behouden niet-stereo structuur- en acquisitiecontext;
3. dezelfde basis plus stereo-beschikbaarheid en chirale representatiekenmerken;
4. een controle waarin die nieuwe signalen binnen passende meetgroepen worden
   verwisseld, zonder waarheidgestuurde selectie van bronvarianten.

Respecteer catalogusmaskering en alle canonieke evaluatie-uitsluitingen, ook bij bron-pretraining. Gebruik een ongemaskeerde bronkoppeling niet om een gemaskeerde waarheid herkenbaar te maken. Kies of train uitsluitend op TRAIN/DEV-OOF. Gemiddelden en bootstrap gebruiken
canonieke metric-aliasgroepen. Rapporteer class2/class3 recall, top25, top1,
conditionele MRR, ontbrekende bronnen en looptijd apart. Exacte-stereometrieken
gelden alleen op een expliciet gespecificeerde gelabelde deelverzameling. Promotie
vraagt een positieve gepaarde bevestiging en alle normale releasechecks. De
G0a-poort voor de afzonderlijke constructorlijn wordt hiermee niet gesloten.

## Gemeten status op 7 december

Kaggle CPU-kernelversie 3 is COMPLETE, met **42/42 controles** en overeenkomende
bronhashes. De eerdere v1 stopte vóór uitvoering door ontbrekende notebookmetadata.
V2 vond een fout in de E/Z-telling. V3 gebruikt kopieën voor muterende chemische
annotatiefuncties en verwerkt zowel E/Z- als cis/trans-bondstatussen.

De echte TRAIN-export bevat 35.096 kandidaatrijen en 26 spectra uit twaalf groepen.
De oorspronkelijke kandidaat- en query-SMILES van deze steekproef hebben nul
expliciete stereotokens. De bestaande COCONUT-broncatalogus bevat daarentegen
356.794 geannoteerde rijen op 479.689 structuren. Een labelvrije koppeling van de
TRAIN-kandidaten levert 1.061 bronparen, waarvan 707 met stereotokens. De bevroren
controle gebruikt de eerste 64 gesorteerde paren. Alle 64 passen bij dezelfde
opnieuw berekende officiële identiteit, formule en exacte massa. Voor 37 levert
de bron een zuivere stereo-representatiewijziging en gewijzigde chirale kenmerken.

Dit is geen exact-stereo-doelmeting en geen claim dat de bronannotatie bij het
queryspectrum hoort. De broncatalogus kan al één vertegenwoordiger per ruwe sleutel
bevatten. Upstream-record-ID's ontbreken daar; lokale catalogusrij-ID plus volledige
catalogushash blijven wel beschikbaar. De productie-export is niet integraal
opnieuw doorgerekend. De gedeelde staged GitNexus-check geeft HIGH voor acht
samengevoegde onderzoeks-/testpaden; de individuele bestaande export heeft LOW
upstream-impact. Daarom blijft de integratie expliciet en reviewbaar, buiten de
lopende campagne. GPU-, Colab- en kwaliteitsvalidatie zijn niet geclaimd.

De door de eigenaar aangeleverde peerfeedback is verwerkt in
`CLASS23_PROTOCOL.md`: compound-disjuncte splits, Class 1 als bevroren controle,
Class 2 met formuleconstructie/analoge edits/hybride unie en een zelfstandige
Class 3-constructieroute. Kandidaatdekking en rangschikking worden apart vergeleken.
Overeenkomst van precursor/formule alleen geeft geen Class 1-bewijs.
