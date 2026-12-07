V39ad: Search Context Guard, voorbereiding
========================================

Eigenaar07-12: 'Werk ook alvast aan de v39ad'. Bouwer Codex; onafhankelijke
review later door een ander. Geen automatische live-inzending. Baseline:
V39s0.385; V39aa/E1S-sciencebeperkingen blijven zichtbaar. Deze variant
verandert de Search-buurselectie, niet het officiële identiteitstarget.

Motivatie vóór nieuwe uitkomsten: s_test.py berekent top256 op de hele
bibliotheek zonder querypolariteits-/adductmasker. Metadata worden bij de
indexbouw wel bewaard, maar de retrieval gebruikt ze niet als contextvoorwaarde.
Dit is een mogelijke bron van onvoldoende specifieke buursteun, geen bewezen
fout of negatieve bijdrage van die rijen. Een cross-mode embedding kan ook
bruikbare informatie bevatten; daarom is een vergelijking nodig.

Eerste fase: CPU-contracten en een vooraf hash-geselecteerde metadataaudit
van32 FRESHDEV-querygroepen met bestaande Search-embeddings. Geen nieuwe
encoder, simulator, training of GPU. Meet fractie buren met afwijkende modus
of adduct, beschikbare buren per policy, tijd/geheugen en deterministische
chunking. Dit is geen kwaliteits- of promotietoets. Gebruik bestaande
FRESHDEV-manifestselectie en geen HOLD/CONFIRM. Houd aliasbeperkingen van de
oude bibliotheekselectie expliciet; ken deze audit geen clean-qualityclaim toe.

Bevroren policies voor latere vergelijking:
B0 bestaande onbegrensde Search-buren (diagnostische basis).
M1 primaire variant: alleen bekende, gelijke ionisatiemodus.
M2 diagnostische variant: modus én exact genormaliseerd adduct gelijk.
Onbekende/tegenstrijdige querycontext -> ontbrekend kanaal + expliciete reden;
de productieranker houdt dan de basisuitvoer. Geen lege context als match.
Buren-k256/temp0.02, dezelfde embeddings, source-hashes en kandidaatpool.
Contextafgeleiden blijven één Search-modelfamilie, geen extra onafhankelijk stemrecht.
Energie/instrument verschillen worden geregistreerd; er wordt nu geen
onbewezen energieconversie of extra filter geïntroduceerd.

Vervolg na de metadataaudit: vooraf vastgelegde, alias-veilige kandidaatproef
met dezelfde labels/pool in alle armen. Vergelijk klasse2 en3 apart met
identity-clusterintervallen; geen verborgen klassenmengsel uit het zichtbare
placeholderbestand. Primaire macrodelta(M1-B0) minimaal0.002,95%-ondergrens>0,
geen klassepuntverlies beneden-0.002. Deze doorgang geeft alleen recht op
aparte productie-integratie/runtimeproef, geen automatische inzending. M2 is
een diagnose; kies niet achteraf de gunstigste policy op hetzelfde panel.
Omdat E1S op de oude featureverdeling leerde moet de contextvariant opnieuw
via TRAIN/OOF worden getraind/beoordeeld vóór gebruik in die meta-ranker.

Voor kwaliteitsclaims is consistente metric-canonicalisatie verplicht voor
truthlabels, splits, uitsluitingen en finale dedup. Bewaar originele SMILES,
volledige sleutels, tautomeer-/stereovarianten en meetprovenance als sidecar;
laat ze niet als dubbele officiële kandidaten slots innemen. Verander
historische rapporten niet en erf hun metingen niet via deze nieuwe versie.
Geen GPUjob buiten Claude's vierdaagse planning; alle lokale handelingen
beperkt tot code/Git/kleine rapporten, echte tests op node2CPU via cap95.sh.
