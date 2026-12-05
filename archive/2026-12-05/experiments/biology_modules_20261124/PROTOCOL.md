# V18 vijf biologische modules boven een vaste V17 referentie

Auteur Edwin Hauwert. Uitwerking en implementatie Codex,24 november2026.
Status: onderzoeksprotocol en uitvoerbaar attributiecontract; nog geen gemeten
verbetering door deze vijf modules.

## Referentie en twee afzonderlijke onderzoeksvragen

V17 blijft ongewijzigd: bron, checkpointversies, kandidaten, scores, rangorde,
normalisatie, documentatieprior en RDKit2026.03.3-identiteit worden vastgezet.
De bevroren productieversie is `develuse/casmi26-v17-h2b-h1b-llr-nplike` v1,
submission-ref58801152, commit-uitvoer-SHA
494d12a5789fea135fe158156a6c35d3c3f556666806381916448e67855aca4a.
De commit-uitvoer had24 volledige routes en376 fallbackroutes. Dat is geen
bewijs van volledige inference over400 moleculen binnen hetzelfde tijdsbudget.

V17 gebruikt de productie-MLP en -transformer, zonder de1200 verse identiteiten
op de vereiste uitsluitingslijst. Daarom is er een apart validatiespoor V17-FS:
dezelfde chemische receptuur en architecturen, met alle geleerde componenten
getraind zonder de evaluatie-identiteiten. Een v5-MLP-only referentie heet
V17-FS-MLP en mag niet als numeriek identiek aan productie-V17 worden beschreven.
Per experiment gebruiken alle armen exact dezelfde referentievoorspellingen.
De officiële score vergelijkt uiteindelijk de werkelijk ingediende modellen.

Spoor R meet herordening op een identieke kandidaatruimte. Spoor G meet later
kandidaatgeneratie, met apart gerapporteerde coverage en rangschikking. M4 mag
in spoor R alleen relaties tussen reeds aanwezige kandidaten gebruiken. Geen
kandidaat toevoegen en de uitkomst vervolgens aan alleen ranking toeschrijven.

## M1 Taxonomic Intelligence

Hypothese: een uit het spectrum voorspelde taxonomische verdeling verbetert de
compatibiliteit met chemische kandidaten. Startpunt: bestaande CatNet en
LOTUS/NPAtlas-koppelingen. De ware soort/het ware rijk van een evaluatiemolecule
is geen queryfeature. Querymetadata zijn alleen bruikbaar wanneer de werkelijke
competitie ze bij inference beschikbaar stelt. Anders is de context OOF of door
een volledig uitgesloten model voorspeld. Ontbrekende kandidaatannotatie blijft
onbekend, niet biologisch onmogelijk. Meet transfer naar ongeziene families en
bronnen. CatNet-AUC of classificatieaccuracy is niet de moleculaire MRR-winst.

## M2 Enzyme and Orthology Intelligence

Hypothese: ondersteunde enzymreacties en orthologe families leveren een bruikbare
kandidaatcompatibiliteit. Relaties zijn gericht: substraat, product, enzym, familie,
organisme en bewijsniveau. Orthologie alleen bewijst geen identieke substraat-
specificiteit. UniProt-evidencecodes, Rhea-reacties en versioneerde OrthoDB/eggNOG-
relaties worden afzonderlijk bewaard; licenties moeten per release zijn bevestigd.
Zonder enzym-/eiwitcontext uit toegestane queryinvoer wordt alleen een algemene
structurele/biochemische prior getest. Geen verborgen, achteraf bekende enzymen.

## M3 AlphaFold Structural Intelligence

Hypothese: echte structurele kenmerken voegen informatie toe boven sequentie- en
annotatiekennis. Vereist: eiwit/structuur-ID, structuurversie, lokale betrouwbaarheid,
pocket/domainfeatures en herleidbare kandidaatkoppeling. Vergelijk met dezelfde
proteïnen met structuurfeatures uitgeschakeld om annotatie-effect te scheiden.
Een PDB-CCD-vermelding of Rhea-lidmaatschap is geen AlphaFold-structuurfeature.
pLDDT is geen bindingsaffiniteit of bewijs van enzymfunctie. M3 ontvangt de
algemene structuur/eiwit-relatielaag rechtstreeks en kan draaien met M2 uit.
Ontbrekende structuur is een expliciete onbekende waarde, geen negatief label.

## M4 Metabolic Network Intelligence

Hypothese: massabalans-consistente reactie- en biosyntheserelaties ondersteunen
ranking. Gebruik gerichte reacties, reaction provenance, compartiment waar
beschikbaar en gecontroleerde verbindingen tussen metabolieten. Cofactor- of
hubgraad moet apart worden gecontroleerd om universele metabolieten niet
vanzelf bovenaan te zetten. Eén- versus tweestapsverbindingen en de bijdrage van
reactieannotaties krijgen eigen ablaties. Kandidaatuitbreiding blijft spoor G.

## M5 Cross Scale Molecular Intelligence

Hypothese: expliciete mappings tussen chemische motieven, eiwitdomeinen,
cofactoren, glycaan-/lipidemotieven en MS-fragmenten voegen informatie toe die
M1–M4 niet al leveren. Iedere mapping heeft typen, richting, onderbouwing en
negatieve controles. Het principe As Above, So Below is een onderzoeksmetafoor,
geen bewezen natuurwet of scorefunctie. M5 moet zelfstandig werken via eigen
structurele/motiefkenmerken; M2 mag uitstaan. Vergelijk met chemisch gematchte,
verstoorde mappings om een effect van eenvoudige grootte of documentatie te
onderscheiden van een werkelijke cross-scale relatie.

## Implementatiecontract en gedeeld bewijs

De reranker ontvangt uitsluitend `query_id`, `candidate_key`, `v17_score` en
`v17_rank` uit de vaste baseline. Biologische workers leveren lange records met
`module_id`, `relation_id`, `family_id`, `source_id`, `raw_score` in[-1,1] en
`confidence` in[0,1], gekoppeld aan hetzelfde query/kandidaatpaar. Antwoordlabels
zijn uitsluitend in de afgescheiden evaluator beschikbaar.

Iedere module is onafhankelijk activeerbaar. M3/M5 hebben geen runtime-afhankelijkheid
van M2; een gedeelde versioneerde relatielaag is wel toegestaan. Ontbrekende
moduleartefacten blokkeren die arm. Nul evidencecoverage wordt als zodanig
vermeld en telt niet als een ontwikkeld of positief gevalideerd biologisch model.

Iedere relatie-ID heeft één evidencefamilie en bron. Eenzelfde oorspronkelijk
feit dat in twee modules wordt hergebruikt blijft dezelfde familie houden.
Binnen een module/familie worden bijdragen gemiddeld; tussen actieve modules
wordt per familie opnieuw gemiddeld, vóór de families worden opgeteld. Daardoor
wordt dezelfde bronrelatie niet ongemerkt twee keer opgeteld. Deze conservatieve
aggregatie is zelf een vooraf vastgelegd ontwerp, geen bewijs van statistische
onafhankelijkheid. Familieoverlap en empirische foutcorrelatie worden gerapporteerd.

Normalisatie en vijf modulegewichten worden uitsluitend op TRAIN-OOF gekozen en
voor alle ablaties vastgezet. De software levert geen fictief optimaal gewicht.
De voorbeeldgewichten in functionele fixtures zijn alleen testwaarden.

## Datagovernance en uitsluiting

Het bronregister bevat bron-URL, versie, licentie, bestandshash, relatie-ID,
evidencefamilie, bewijssoort, confidence en betrokken biologische identifiers.
Trainings-, calibratie- en evaluatie-identiteiten worden canoniek gegroepeerd;
alle spectra en aliassen van een molecule blijven bijeen. Voor het strenge
novelty-spoor worden de held-out molecuulknopen en hun directe relaties uit de
trainingskennisbasis verwijderd, ook wanneer de ruwe databank publiek is.
Een afzonderlijk herkenningsspoor mag toegestane openbare structuuroverlap
bevatten, maar wordt nooit als volledig nieuwe molecuulgeneralisatie beschreven.

Verwijdering van held-out knopen moet vóór training en featurebouw plaatsvinden.
Querytaxonomie, enzymen of structuurannotaties van het ware antwoord worden niet
achteraf opgezocht als querycontext. Cohortlabels en antwoorden mogen de
featureworkers niet bereiken. Alle upstream modellen krijgen een eigen audit;
de checkpointguard voor FPNet is noodzakelijk maar niet voldoende.

## Experimentele reeks

Eerst: baseline00000, vijf singles10000/01000/00100/00010/00001 en all-on11111.
Daarna: alle overige paren, drietallen en viertallen. Samen zijn dit32 vaste
maskers, berekend uit eenmaal vastgezette kenmerken. De maskerbits zijn M1 t/m M5.
Alle armen behouden dezelfde vragen, kandidaten, tie-break en bronversies.

Primaire maat: MRR@25, inclusief ontbrekende antwoorden als nul. Secundair:
top-1, recall@25, kandidaatretrieval, runtime, geheugen en evidencecoverage.
Vingerafdruk-RMSE verandert niet door een zuivere biologische herordening van
ongewijzigde FPNet-uitvoer. Die maat blijft apart staan en wordt niet vervangen
door een ongekalibreerde softmax-RMSE. Een nieuw kansmodel vereist een eigen
Brier/log-loss/kalibratieproef. De functionele notebook claimt geen MRR/RMSE-winst.

Voor twee modules: interactie Iij=MRRij-MRRi-MRRj+MRR0. Rapporteer tevens de
leave-one-out-bijdrage vanuit11111. Omdat alle32 configuraties beschikbaar zijn,
kunnen exacte Shapley-bijdragen worden berekend; dit beschrijft attributie binnen
dit gekozen systeem, niet de biologische causaliteit van een mechanisme.

DEV dient voor ontwerp en selectie. Eén finalist wordt vóór het openen van
CONFIRM bevroren; maximaal drie finalisten vereist vooraf geregistreerde
meervoudigheidscorrectie. Resampling gebeurt per molecule, niet per spectrum.
Robuustheid omvat piek-/intensiteitsverstoring, polariteit, adduct, massa, bron,
scaffoldafstand, ongeziene taxonomische families en evidencecoverage. Geen tuning
op CONFIRM of herhaalde leaderboardfeedback als schijnbaar onafhankelijk bewijs.

## Huidige bouwstatus

M1: bestaande CatNet/taxonomiedata zijn aanknopingspunten, nog geen gecontroleerde
M1-versus-V17-metingen in dit protocol. M2: Rhea-aanknopingspunt, echte orthologie-
en enzymcontext nog te bouwen. M3: geen zelfstandige structurele module aangetoond.
M4: bestaande reactie-/expansiesporen, nog geen gescheiden vaste-pool modulemeting.
M5: nieuwe hypothese, expliciete mappings en controles nog te bouwen.

Het uitvoerbare contract en de32-arm planning zijn implementatie; de biologische
workers en werkelijke winst blijven afzonderlijk te bewijzen. Er wordt voor deze
infrastructuur geen officieel inzendslot of bevestigingsantwoord gebruikt.

## Primaire bronnen

UniProt annotation evidence: https://www.uniprot.org/help/uniprotkb

AlphaFold DB confidence and interpretation: https://alphafold.ebi.ac.uk/faq

Rhea reaction downloads: https://www.rhea-db.org/help/download

Rhea primary publication and CC-BY4.0: https://doi.org/10.1093/nar/gkab1016
