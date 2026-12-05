# 122. Data-architectuur voor CAS9 en de V28-ensemblelijn

## 1. Doel en bewijsgrens

Dit hoofdstuk werkt de bestaande datagovernance uit voor de nieuwste modelonderdelen: de CAS9-spectrumencoder, de kandidaat- en bibliotheekkanalen rond M8 en L350, Pad57, LambdaRank-fusie en de vijf biologische inferentiemodules M1–M5. Het ontwerp maakt het mogelijk deze onderdelen later in één reproduceerbare rangschikkingsketen te vergelijken, zonder hun gegevens, validatieclaims of foutbronnen stilzwijgend samen te voegen. Hoofdstuk 102 blijft het generieke logische datamodel; dit hoofdstuk specificeert de CAS9/V28-uitbreiding.

De vraag veronderstelt dat CAS9 uiteindelijk **meer dan 0,05 absolute MRR@25-punt** toevoegt. Dat is hier uitsluitend een scenario-aanname voor de architectuur. De huidige CAS9-resultaten en hun grenzen staan in hoofdstuk 121. De scenario-aanname is geen trainingresultaat, leaderboardscore, verwachte Kaggle-score of toestemming om een model te promoveren. In alle opgeslagen evaluaties blijven gemeten velden leeg totdat een bijbehorende run ze werkelijk vastlegt.

## 2. Architectuurlagen

De datastroom heeft vijf lagen. Een asset in een hogere laag verwijst naar de exacte inputassets, transformcode, parameters en run van de voorgaande laag.

1. **Bron- en assetlaag.** Onveranderlijke releases van spectra, structuren, pathway- en taxonomiegegevens, kandidaatbibliotheken, checkpoints en querybestanden. Elk bestand krijgt `asset_id`, SHA-256, bronrelease, licentiestatus, opslaglocatie en toegangsclassificatie. NIST-afgeleide of onopgeloste NIST-assets blijven door de bestaande uitsluitingsregels geblokkeerd.
2. **Chemische canonieke laag.** Ruwe spectrumrecords, piekarrays, acquisitiecondities, structuurrepresentaties en de versiegebonden CASMI-identiteit. Ruwe waarden worden nooit overschreven door normalisatie of reparatie. Een afgeleide waarde verwijst naar de gebruikte transformatie.
3. **Kenmerk- en kandidatenlaag.** Kandidatensets, retrieval-herkomst en losse scorekanalen. Hier komen de kandidaatgebonden CAS9-score, bibliotheek- en M8-scores, L350-reachability, Pad57-scores en de M1–M5-bewijsrelaties bijeen. De lange vorm is canoniek; een brede LambdaRank-matrix is een reproduceerbare afleiding.
4. **Rangschikkings- en beslislaag.** De LambdaRank-/LightGBM-fusie leert uit uitsluitend fold-veilige out-of-fold kenmerken. De modelversie legt featurevolgorde, ontbrekende-waardecodes, normalisatie, fitgroepen, parameters, seed en checkpoint vast. Het rangschikkingsmodel ontvangt geen evaluatielabels.
5. **Uitvoer- en bewijslaag.** Een bevroren prediction run schrijft maximaal 25 unieke wedstrijdidentiteiten per query. Evaluatie, betrouwbaarheid, runtime en resourcegebruik worden apart opgeslagen. Een Kaggle-receipt en platformscore zijn een afzonderlijk object; interne MRR wordt nooit als officiële score getoond.

```mermaid
flowchart LR
  SRC[Bronreleases en assets<br/>hash · licentie · toegangsstatus] --> CAN[Canonieke spectra en chemische identiteit<br/>RDKit metricversie]
  CAN --> Q[Query en vastgezette kandidaatset]
  CAN --> CAS9[CAS9 spectrum-molecule score<br/>checkpoint + embeddings]
  Q --> M8[M8 bibliotheek-/spectrale evidentie]
  Q --> L350[L350 retrieval en reachability]
  Q --> P57[Pad57 transfer score]
  Q --> BIO[M1-M5 biologische relaties<br/>bron- en evidencefamilies]
  Q --> PEER[V27c peer-spectra<br/>inference-only, aparte scope]
  CAS9 --> FEAT[PairFeatureStore<br/>query × kandidaat × kanaal]
  M8 --> FEAT
  L350 --> FEAT
  P57 --> FEAT
  BIO --> FEAT
  PEER --> FEAT
  FEAT --> LTR[Fold-safe LambdaRank fusie]
  LTR --> PRED[Bevroren top-25 voorspellingen]
  PRED --> EVAL[Gepaard DEV / CONFIRM / LB bewijs]
  EVAL --> CLAIM[Claims, attributie en scenario's]
  SRC -. lineage .-> FEAT
  FEAT -. lineage .-> LTR
  LTR -. lineage .-> PRED
```

De pijlen naar `PairFeatureStore` zijn kandidaatgebonden evidentie. De peer-spectra-route is nadrukkelijk gemarkeerd: V27c gebruikt relaties tussen spectra binnen de inference-set en is geen trainingsdata voor CAS9. Zij krijgt een eigen `evidence_scope=within_test_transductive`; een vergelijking zonder deze route kan daardoor exact worden gemaakt.

## 3. Canonieke tabellen en granulariteit

De bronbestanden blijven in Parquet/Arrow en JSONL. Polars voert batchtransformaties uit; PySpark is geschikt voor grote joins en aggregaties. De twee mogen dezelfde schema's schrijven, maar een omzetting tussen engines is een expliciete `TransformRun` met input- en outputhash. De architectuur vereist geen centrale SQL-database om bruikbaar te zijn.

| Object | Granulariteit en sleutel | Kernvelden |
|---|---|---|
| `Asset` / `SourceRelease` | één bestand / één bronversie | `asset_id`, hash, URL of catalogus-ID, licentie, release, toegang, NIST-status |
| `Spectrum` | één gemeten acquisitie | `spectrum_id`, `identity_id` nullable, precursor, adduct, polariteit, CE-lijst, instrument, peak-array asset |
| `MoleculeIdentity` | één wedstrijdconnectiviteit onder één metricversie | `identity_id`, InChIKey14, canonicalizer- en RDKit-versie |
| `Query` / `CandidateSet` | één identificatievraag / één generatorversie | `query_id`, spectra, kandidaatgenerator, poolhash, kandidaat-ID en alle origin-relaties |
| `TransformRun` / `LineageEdge` | één uitvoering / één gerichte afhankelijkheid | codehash, parameters, input- en outputasset, platform, begintijd, exitstatus |
| `ModelArtifact` | één exacte predictorconfiguratie | modelsoort, code- en checkpointhash, trainingsmanifest, split, seed, feature-schema, licentie |
| `PairFeature` | één query × kandidaat × kanaal × run | `query_id`, `candidate_id`, kanaal, ruwe score, genormaliseerde score, ontbreekreden, model/bronreferenties |
| `EvidenceRelation` | één biologisch relatiefeit | module M1–M5, subject/objecttypen, bron, relatie-ID, evidencefamilie, confidence en richting |
| `PredictionRun` / `Prediction` | één bevroren scorerun / één gerangschikte kandidaat | runconfig, rank, metric identity, SMILES-output, fallbackreden, uiteindelijke score |
| `EvaluationRun` / `MetricValue` | één protocol × populatie × metriek | panelmanifest, labeltoegang, MRR@25, top-1, recall@25, RMSE/Brier waar toepasselijk, interval, runtime en geheugen |
| `Claim` / `ScenarioAssumption` | één bewering / één hypothetische conditie | bereik, bewijsstatus, maat, eenheid, drempel, bron en reviewerstatus |

`PairFeature` wordt canoniek lang opgeslagen. De rij-sleutel is `(query_id, candidate_id, channel_id, feature_schema_version, feature_run_id)`. De LambdaRank-invoer is een wide view met één rij per query-kandidaat en één `group_id=query_id`; herordening van rijen mag nooit de querygroepen veranderen. Iedere feature blijft terug te voeren op haar bronrelaties. Een ontbrekende feature gebruikt een null plus `missing_reason` zoals `unsupported_adduct`, `no_library_match`, `module_unavailable` of `not_applicable`; nul is alleen een echte numerieke nul.

## 4. Kanaalcontracten voor de nieuwste onderdelen

| Kanaal | Wat wordt opgeslagen | Belangrijkste scheiding |
|---|---|---|
| **CAS9** | spectrum- en molecuulembeddingversie, cosine/logit per query-kandidaat, encoderhash, trainingsmanifest en encodercondities | Interne formule/isomeerpanelen zijn niet de officiële rankingmaat. Een CAS9-score blijft een scorekanaal tot de complete kandidaatketen is gevalideerd. |
| **M8 / bibliotheek** | matchscore, bibliotheekrelease, spectrumbron, energie/polariteit/adductcompatibiliteit en exacte matchstatus | Directe bibliotheekmatch en modelvoorspelling zijn verschillende bewijsklassen; overlap wordt niet als generalisatie geteld. |
| **L350** | kandidaatbron, retrievalstap, massa-afstand, generatie-/reachabilitypad, prefilter-rang en fingerprintinformatie | Kandidaatdekking wordt apart van kandidaat-rangschikking gemeten. Een gegenereerde kandidaat krijgt volledige ouder-/reactielineage. |
| **Pad57** | score, transfercheckpoint, freezeconditie, instrumentaugmentatie en kandidaatdekking | Transferresultaat krijgt eigen checkpoint en domeinlabel; het mag niet als onafhankelijk bewijs gelden wanneer het evaluatiepaneel modelselectie stuurde. |
| **LambdaRank** | OOF-score, querygroep, fit-fold, targetdefinitie, truncatie, feature-normalisatie en modelhash | Geen training op eigen in-sample kanaalscores. De uiteindelijke ranker ziet alleen kenmerken die voor die query buiten de fit-fold zijn gemaakt. |
| **M1–M5** | getypeerde relatie plus bewijsfamilie, confidence en herleidbare bron | M1 taxonomie; M2 enzym/orthologie; M3 eiwitstructuur; M4 metabole netwerken; M5 cross-scale. Elke module is los schakelbaar; ontbrekende of niet-geïmplementeerde module is niet hetzelfde als negatieve evidentie. |
| **V27c peers** | query-paar, gelijkenisregel, gedeelde pieken, peer-sethash en rerankdelta | Alleen inference-time, transductieve scope. Niet opnemen in CAS9-training, publieke trainingsset of een claim over inductieve generalisatie. |

Voor M1–M5 wordt de gedeelde regel uit het bestaande attributieprotocol behouden: hetzelfde bronfeit behoudt dezelfde `evidence_family_id`, ook als het door meerdere modules wordt hergebruikt. Binnen een familie wordt bewijs conservatief geaggregeerd. Een module-effect vereist een eigen gepaarde ablatie; een gezamenlijke BIO5-uitkomst wordt niet achteraf over modules verdeeld. De actuele bouw- en validatiestatus blijft de status uit de module-registry en het MLflow-overzicht, niet een veronderstelde “all-on” toestand.

## 5. Lineage, splits en datacontaminatie

De lineage-graaf loopt van bronrelease naar ruwe asset, transformatie, datasetmanifest, features, modelartifact, voorspelling en claim. Een checkpoint verwijst minimaal naar de identiteitshash van de trainingsmanifesten, splitcodehash, alle gebruikte labels en de selectie-DEV. Voor biologische bronnen geldt daarnaast een relatie-ID en bronpassage. Voor catalogusretrieval geldt licentie en release.

Identiteitssplitsing gebeurt vóór featurebouw. Alle spectra, SMILES-aliassen en identieke InChIKey14's blijven bij dezelfde molecule. Voor CAS9-noveltymetingen worden ook de vooraf gekozen scaffoldfamilies gegroepeerd volgens het V2-protocol. Training, DEV-selectie en CONFIRM krijgen aparte manifesten en exposure events. Het CASMI-testlabel blijft buiten featurebouw, fitten, normalisatie, kalibratie, checkpointkeuze en modulegewichten. Het competitievoorbeeldbestand is alleen voor functionele uitvoeringstests.

De architectuur bewaart drie soorten kennis als aparte lineage-takken: **inductieve training** (model geleerd op trainingsdata), **openbare referentie-evidentie** (toegestane kandidaat-/spectraallibrary) en **transductieve peers** (andere queries uit dezelfde inference-set). Deze kunnen in een systeem samen rangschikken, maar het resultaat rapporteert hun scopes afzonderlijk. Zo kan een score niet ongemerkt het ene type bewijs als het andere presenteren.

## 6. Scenario: CAS9 levert meer dan vijf absolute MRR-punten

Scenario-ID `CAS9_SUCCESS_GT_005PP_V0` legt de ontwerpaanname vast:

```json
{
  "scenario_id": "CAS9_SUCCESS_GT_005PP_V0",
  "evidence_status": "scenario_assumption",
  "metric": "official_public_mrr25_delta",
  "scale": "absolute_points",
  "acceptance": "delta > 0.05",
  "baseline_mrr25": null,
  "observed_delta": null,
  "evidence_run_id": null
}
```

“Meer dan 0,05 punt” is een absolute MRR-toename. Dat verschilt van vijf procent relatieve groei: bij baseline $B$ is dat respectievelijk $B+0{,}05$ en $1{,}05B$. Geen scenario-veld wordt gekopieerd naar een gemeten `MetricValue`. De officiële vergelijking vereist dezelfde competitiedata, uitvoerlimiet, canonicalisatie en volledige pipeline, met gedocumenteerde Kaggle-referenties.

Als de hypothese later bevestigd wordt, wordt eerst de **CAS9-bijdrage** geïsoleerd door de vooraf bevroren systeemketens te vergelijken: bestaande rangschikker zonder CAS9 en dezelfde rangschikker met CAS9-score, bij identieke queries, kandidaten, features en tie-break. Daarna volgt de **integrale versie** met eventuele LambdaRank-fusie. Het gecombineerde verschil is niet automatisch de CAS9-attributie, omdat rankerhertraining interacties met M8, L350, Pad57 en biologische signalen kan leren. Die interactie vereist OOF-ablaties en, voor een interactieschatting, een vooraf vastgelegd factoriëel ontwerp.

Primaire prestatiemaat is officiële MRR@25. Top-1, top-5, recall@25 en kandidaatdekking beschrijven waar de rangwinst vandaan komt. Robuustheid wordt uitgesplitst naar polariteit, adduct, instrument, massa, bron, scaffoldafstand, library-overlap en isomeerdruk, mits de onderliggende metadata werkelijk beschikbaar zijn. Runtime, piekgeheugen, foutpercentage en fallbackaandeel vormen de tijdigheids-/uitvoerbaarheidspoort. Fingerprint-RMSE blijft een aparte taakmaat en kan niet verbeteren door alleen LambdaRank te hertrainen; classificatiekalibratie vraagt Brier/log-loss en calibration error. Een hoge MRR alleen bewijst geen betere RMSE, calibratie of robuustheid.

**Gemeten stand (30-11), naast het scenario.** Het scenario blijft een aanname. De eerste meetwaarden die eraan getoetst kunnen worden, zijn **poolresultaten, geen officiële MRR**:
- z(RAW) + z(CAS9) geeft op FRESHDEV +0,020 en op NP-DEV +0,020;
- op BLIND-timsTOF is dat +0,074.

Met de ketenfactor $t$ = 0,4–0,6 is de verwachte officiële Δ +0,008 tot +0,012, ruim onder de 0,05 van het scenario. Die schatting is bovendien onzeker, omdat de ontwikkelsets geen timsTOF bevatten (hoofdstuk 123, §6.2). Volgens het contract hierboven blijven `observed_delta` en `evidence_run_id` leeg tot er een gelabelde LB-probe is.

## 7. Release- en attributiecontract

Elke release krijgt een model/data-versie, immutable inputmanifest, bron- en licentieregister, feature-schemahash, code- en checkpointhash, vooraf geregistreerde vergelijking, platformstatus en resultaatstatus. De statuswaarden onderscheiden ten minste `design`, `functional_check`, `internal_dev`, `confirm_locked`, `official_submitted`, `official_scored` en `rejected`. Alleen `official_scored` draagt een officiële leaderboardwaarde. Een lokale numerieke pariteitstest, geslaagde notebook-run of interne ablatiewinst kan een volgende ontwikkelpoort openen, maar verandert deze bewijsstatus niet.

De implementatievolgorde is daarom: (i) standaardschema en manifests, (ii) CAS9-scoreadapter, (iii) OOF-kandidaatfeature-join, (iv) LambdaRank fit/inference-pariteit, (v) M1–M5-featureadapter, (vi) frozen replay plus score-/lineage-audit, (vii) pas daarna een releasebesluit. Deze architectuur kan de veronderstelde CAS9-winst verwerken; zij garandeert die winst niet.

## 8. Relatie met bestaande hoofdstukken en implementaties

- Hoofdstuk 102 beschrijft het generieke datamodel en de governance; dit hoofdstuk specificeert de uitbreidingen voor de huidige ensemblelijn.
- Hoofdstuk 103 bevat de glossary. Termen als kandidaatdekking, blootstelling, MRR@25 en causale attributie behouden hun bestaande definities.
- Hoofdstuk 112 bepaalt het panelcontract en de blootstellingsregels.
- Hoofdstuk 120 beschrijft M8, L350 en de afzonderlijke V27-/Pad57-lijnen.
- Hoofdstuk 121 beschrijft CAS9-schaalproeven en het verschil tussen interne paneluitkomsten en Kaggle.
- `experiments/biology_modules_20261124/PROTOCOL.md` blijft de bron voor M1–M5-attributie; `docs/MLFLOW_M1M5_DATALAAG_2026-11-28.md` beschrijft de bestaande registry-status.

De logische architectuur is uitgewerkt, maar is niet hetzelfde als een geïmplementeerde centrale feature store. Per release moet de implementatiestatus worden afgevinkt aan de feitelijk aanwezige files, schema's en runs.
