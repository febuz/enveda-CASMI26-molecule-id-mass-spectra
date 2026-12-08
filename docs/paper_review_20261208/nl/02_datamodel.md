# 2. Datamodel, herkomst en kennisbronnen

## 2.1 Contract en gerealiseerde migratie

Claim C04. Een Arrow- of Polars-schema bewijst nog niet dat alle producenten ernaar zijn gemigreerd. De eerdere contracttest valideerde een voorbeeldpakket; de volledige migratie en een gezamenlijk productiebewijs blijven afzonderlijke werkzaamheden. Ook het importeren van een ZeroPandas-guard bewijst niet dat alle afhankelijkheden in een schone kernel functioneren. Leg vast wat is ontworpen, wat als broncode bestaat, wat een fixture doorstaat en wat werkelijk in de volledige uitvoering actief is.

Het gewenste model scheidt spectrum_id, molecule_id, structure_id en metric_key. Een spectrum heeft één meetrecord; een molecuul heeft mogelijk meerdere meetrecords; een volledige structuur hoort bij een metrische groep. Een kandidaatrelatie gebruikt molecule_id en structure_id. Een bronrelatie mag meerdere bronnen per structuur bewaren. Daardoor blijven identiteit, meting en herkomst apart controleerbaar.

De bestaande fysieke M1-M6-pakketten mogen niet stilzwijgend worden hernoemd naar de conceptuele onderzoekslagen. In het fysieke datamodel zijn spectra, structuurregister, fingerprints, taxonomie en modelrepresentaties afzonderlijke pakketten. De conceptuele M6-laag voor 3D en thermodynamica is geen bewijs dat een fysiek pakket met dezelfde naam al quantumchemische data bevat.

## 2.2 Bewijs per bestand en voorspelling

Voor ieder werkelijk gebruikt bestand zijn bron-URI, exacte versie, SHA256, bytegrootte, verkrijgingsmoment en transformatiecode nodig. Voor modellen komen checkpoint, featureschema, preprocessing en trainingsuitsluitingen erbij. De uitvoer bewaart per kanaal hoeveel queries en structuren werkelijk zijn gescoord. Een gemounte map of geladen checkpoint is geen actief model.

Claim C05. De profielnamen SAFE_COMPLIANT en RISK_ON_MAX zijn configuratielabels. Zij bewijzen geen toestemming, licentie of reproduceerbaarheid. Een forumverwijzing naar een dataset geldt niet automatisch voor iedere afgeleide tabel of ieder checkpoint. Bewaar per artefact de toepasselijke bronvoorwaarden en de exacte wedstrijdverwijzing. In deze review zijn de eerder genoemde forumuitspraken niet opnieuw integraal geauthenticeerd; daarom wordt de eerdere algemene claim van 100% toegestane bronnen niet overgenomen.

De eerdere aantallen 289.456 spectra en 138.299 identiteiten zijn evenmin een universele bibliotheekdekking. Daarvoor ontbreken in deze review de gebonden bronversies, deduplicatieregels en meetontvangstbewijzen. Zij blijven historische bronclaims. Nieuwe resultaten noemen de unieke identiteiten na dezelfde canonicalisatie en de extra juiste identiteiten op een gelabeld panel.

## 2.3 Biologische kennis als aanvullende prior

GNPS kan experimentele spectra verbinden met structuren. MetaCyc beschrijft reacties en pathways; BRENDA enzymrelaties; LOTUS biologische herkomst; AlphaFold voorspelde eiwitstructuren. Hun relaties hebben verschillende bewijsniveaus. Een eiwitstructuur voorspelt niet rechtstreeks het MS/MS-spectrum van een klein molecuul en bewijst geen metabolietproductie. Bij ontbrekende herkomst mag een kandidaatprior geen organisme als waargenomen feit invoeren.

LightRAG kan dergelijke relaties met bronverwijzingen terugvinden. Het is geen nieuwe experimentele meting. Gekopieerde relaties uit dezelfde oorspronkelijke publicatie tellen niet als onafhankelijke bevestigingen. Een ontbrekend kennisbestand krijgt een beschikbaarheidsstatus; een nulscore mag niet suggereren dat een molecuul biologisch is weerlegd.
