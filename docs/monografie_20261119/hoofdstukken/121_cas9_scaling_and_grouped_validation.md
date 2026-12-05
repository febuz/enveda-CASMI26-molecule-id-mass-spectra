# 121. CAS9: van een nieuwe spectra-encoder naar een geldige schaaltoets

## 1. Waar CAS9 van de bestaande wedstrijdversie verschilt

V27c is een inference-reranker. Het neemt de bestaande kandidaten en hun scores, gebruikt relaties tussen spectra binnen de wedstrijdset, en herschikt kandidaten 2–25. Kandidaat 1 blijft staan. De V27c-proef verandert dus geen modelgewichten en leert geen nieuwe chemie uit trainingsspectra.

CAS9 is een afzonderlijke, vanaf nul getrainde dual-encoder. Een spectrumencoder zet pieken en meetcondities om in een vector; een molecuulencoder zet structuurkenmerken om in een vector. De overeenkomst tussen die vectoren rangschikt molecuulkandidaten. CAS9 kan later als onafhankelijke scorebron worden onderzocht, maar er zit geen V27c-component in de CAS9-training en V27c-resultaten zijn geen CAS9-trainingsdata.

De V1-architectuur combineert vier concrete keuzes:

1. **Massaposities als continue signalen.** Fourier-features van fragment-m/z en precursor-minus-fragment-neutraalverlies behouden fijne massa-informatie die verdwijnt als alle pieken direct in brede gehele bins vallen.
2. **Relaties tussen pieken.** Een attention-bias wordt berekend uit de absolute massaverschillen tussen elk paar fragmenten en aangeboden per attention-head. Dat geeft het netwerk expliciete informatie over terugkerende fragmentverschillen.
3. **Moeilijke kandidaten.** Een deel van de batches bevat moleculen met dezelfde brutoformule. Het model moet dan onderscheid maken tussen isomeren, waar globale massa en formule niet genoeg zijn.
4. **Meerdere trainingsdoelen.** Spectrum-naar-molecuulcontrast wordt gecombineerd met een JEPA-voorspelling van de spectraattributie en een fingerprint-hulpverlies. Bruker-augmentatie en extra gewicht voor timsTOF-spectra proberen variatie tussen instrumentcondities te beheersen.

Vereenvoudigd:

```mermaid
flowchart LR
  S[MS/MS pieken + meetcondities] --> SE[Fourier- en neutral-loss encoder]
  P[Paargewijze massaverschillen] --> SE
  M[Molecuulstructuur + fingerprints] --> ME[Molecuulencoder]
  SE --> C[Contrastieve rangschikking]
  ME --> C
  C --> H[Harde zelfde-formule-isomeren]
  SE --> J[JEPA hulpdoel]
  ME --> F[Fingerprint-hulpdoel]
```

De vernieuwing zit in de toetsbare combinatie, niet in een claim dat Fourier-embeddings, contrastive learning of pairwise attention als afzonderlijke technieken nieuw zijn.

## 2. Wat de eerste meting wel en niet liet zien

De 30M-parameterproef telde 46,75 miljoen parameters in totaal, waarvan 35,01 miljoen in de spectrumtoren. Na drie epochs bedroeg de runtijd 7.085,8 seconden. Op 4.947 intern vastgehouden identiteiten, gerangschikt tegen structuren met dezelfde brutoformule, steeg de interne MRR@25 van 0,807671 voor het bestaande TriModal-systeem naar 0,812591 toen CAS9 de BiEnc-component verving. De gepaarde verbetering was +0,004920; het 90%-bootstrapinterval was [+0,001352, +0,008506].

De vooraf vastgelegde poort vereiste tegelijk een puntwinst van minimaal +0,005 en een interval dat nul uitsluit. De intervalvoorwaarde is gehaald, maar de puntschatting bleef 0,000080 onder de grens. Volgens de eigen beslisregel is dit dus **geen promotie**. De uitkomst is wel een bruikbaar signaal voor vervolgonderzoek: CAS9 solo lag +0,021251 boven de solo-BiEnc, maar een componentverbetering garandeert geen verbetering van de volledige combinatie.

De timsTOF-subgroep had een verbetering van +0,003677 met een interval dat nul kruist. De post-hoc ring-scaffold-subgroep had n=1.723 en +0,004934, eveneens met een interval dat nul kruist. Bovendien was V1 identity-disjoint maar niet scaffold-disjoint. Nabije scaffoldfamilies konden dus in training én test voorkomen. De post-hoc uitsplitsing bewijst geen generalisatie naar ongeziene chemische families.

Een interne score van 0,8126 is geen Kaggle-score. De evaluatie gebruikt een interne verzameling kandidaten met dezelfde brutoformule en een queryselectie van maximaal drie spectra per identiteit. Zij test geen volledige competitiepijplijn met dezelfde kandidaatgeneratie, onzekere adducten en officiële leaderboardverdeling. De officiële publieke baseline van 0,381 kan daarom niet worden opgeteld bij of vervangen door deze interne MRR.

## 3. V2: gerichte verbetering met een eerlijke splitsing

De volgende codeversie is een gescheiden V2-worker. Zij laat het V1-bestand en de al draaiende V1-processen intact. V2 verandert één leerdoel en verstevigt tegelijk de validatiesplitsing.

In V1 berekent de code spectrum-naar-molecuul cross-entropy. Hoewel een commentaarregel een symmetrische term noemt, wordt de omgekeerde molecuul-naar-spectrumrichting niet berekend. V2 voegt die term als afzonderlijk instelbare factor toe. Als één molecuul meerdere gemeten spectra heeft, gelden die spectra in de omgekeerde richting allemaal als positieve voorbeelden. De loss middelt de positieve logits per unieke molecule, zodat een molecuul met veel meetherhalingen niet automatisch zwaarder telt.

Een eenvoudige intuïtie: spectrum→molecuul vraagt “welke structuur past bij dit spectrum?”; molecuul→spectrum vraagt “welke spectra horen bij deze structuur?”. De tweede vraag kan helpen de representatie stabiel te houden onder variatie in collision energy en instrument. Dat is een hypothese; alleen een gepaarde ablatietest kan bevestigen of dit de juiste rangorde verbetert.

| V2-arm | Spectrum→molecuul | Molecuul→spectrum | Overige gewichten |
|---|---:|---:|---|
| Controle | 1,00 | 0,00 | JEPA 0,30; fingerprint 0,50 |
| Behandeling | 1,00 | 0,25 | JEPA 0,30; fingerprint 0,50 |

De nieuwe splitsing groepeert alle moleculen met dezelfde Bemis–Murcko-ringstructuur bij elkaar. Acyclische structuren krijgen een generieke connectiviteitssleutel waarbij elementen, bindingsorde en stereochemie worden verwijderd. Dezelfde familiesleutel bepaalt met een vaste hash of een familie in training, dev-selectie of bevestiging valt. Zo kunnen directe structuurfamilie-tweelingen niet over de drie delen verspreid raken.

De twee V2-armen gebruiken dezelfde seed, familiesplitsing, minibatches en augmentaties. Modelkeuze en epochselectie worden alleen met dev-data gedaan. De bevestigingsfamilies worden één keer gebruikt voor de vooraf geregistreerde vergelijking en daarna niet meer voor het kiezen van gewichten of modelgroottes. Ring- en acyclische families worden apart gerapporteerd, naast MRR@25, Top-1, Top-5, recall@25, calibratie, runtime en geheugengebruik.

## 4. Relatie met het 1B-model en besluitregels

CAS9-1B is op dit moment een schaaldoel, geen aangetoond resultaat. Het ontwerp telt naar raming 1,263 miljard parameters totaal, waaronder circa 1,033 miljard in de spectrumtoren. Het 30M-model bewijst dat de code een betekenisvol intern signaal kan leren; het bewijst niet dat prestaties door schaal blijven stijgen. Een grotere transformer kan langer trainen, meer geheugen vragen en overfitten zonder dat de eindrangorde verbetert.

Een eerste geheugenschatting helpt bepalen welke technische proef nodig is vóór 1B. Bij FP32-parameters, FP32-gradiënten en twee FP32 AdamW-momenten vraagt alleen de optimizerstaat ongeveer $1{,}263\times10^9\times16$ bytes = **20,2 GB decimaal** (circa 18,8 GiB). Bij batch 192, 66 tokens, breedte 1.536, 24 heads en 36 lagen zijn de tokenactivaties grofweg 1,4 GB; Q/K/V-projecties ongeveer 4,2 GB; viermaal-brede MLP-intermediates ongeveer 5,6 GB; en opgeslagen attention matrices ongeveer 1,45 GB, afhankelijk van wat PyTorch bewaart of recomputeert. De expliciete FP32 attention-bias/mask voor één batch is circa $192\times24\times66^2\times4$ bytes = **0,8 GB**. Deze grove boekhouding komt uit op circa 33,7 GB vóór extra werkbuffers en tijdelijke kopieën. Dat is niet hetzelfde als een gemeten VRAM-piek; implementatie, autocast en autograd bepalen de echte waarde. De A6000-48GB lijkt daarom een plausibele maar krappe testdoelkaart. Meet eerst piek allocated/reserved geheugen met een echte forward/backward op het exacte model. Als de batch van 192 niet past, verlaag de fysieke batch en gebruik gradient accumulation; verander de effectieve batch niet ongemerkt.

De huidige schaalpoort blijft gelden: 1B wordt pas overwogen als de 100M→300M solo-toename minimaal +0,01 is én de 300M-ensemblepoort wordt gehaald. De 30M-poort is net niet gehaald. De 100M- en 300M-jobs waren bij het schrijven nog niet afgerond. Tot hun logs en verdicts zijn geverifieerd, zijn er geen schaalconclusies.

Voor een latere publieke toets moeten de geselecteerde encoder en de bestaande rangschikker eerst samen in een productieachtige replay worden gebruikt: dezelfde querymassa/adductafhandeling, hetzelfde top-2.000-kandidaatvenster, exact dezelfde normalisatie en kandidaatlimiet. Daarna volgt een Kaggle-compatibiliteitsrun en pas bij toestemming een officiële inzending. Alleen de officiële publieke MRR@25 is bewijs voor een leaderboardwinst. De huidige interne resultaten leveren nog geen betrouwbaar numeriek scorevenster voor Kaggle op.

## 5. Status van bewijs

| Bewering | Status |
|---|---|
| CAS9-30M heeft op de interne paired blindset een positieve gemiddelde delta | Gemeten: +0,004920 |
| CAS9-30M voldoet aan de vooraf vastgelegde ensemblepoort | Niet gehaald: +0,000080 onder de puntgrens |
| CAS9 verbetert de publieke Kaggle-score | Niet bekend; er is geen CAS9-inzending |
| CAS9 generaliseert naar ongeziene scaffolds | Niet bewezen door V1; V2 split is ontworpen maar nog niet uitgevoerd |
| CAS9-1B zal de 30M-winst vergroten | Onbekend; afhankelijk van 100M/300M-gates en V2-transfer |
| V27c draagt gewichten of spectra over aan CAS9 | Nee; het is een afzonderlijke inference-reranker |

Bronnen voor de actuele stand: `docs/AUDIT_2026-11-19.rst`, CAS9-sectie; `experiments/cas9/evidence/cas9_30M_verdict_2026-11-28.json`; en `experiments/cas9/CAS9_V2_PREREG.md`.

## 6. Naschrift (30-11): de stand na acht epochs

De tekst hierboven beschrijft de stand na de eerste proef van drie epochs. Daarna is het volgende gemeten. Hoofdstuk 123 geeft de volledige uitwerking.

| Bewering | Status op 30-11 |
|---|---|
| CAS9-30M haalt de ensemblepoort op de blinde isomeerset | **Gehaald na 8 epochs:** +0,0125 (lo90 +0,009); timsTOF +0,0129; nieuwe skeletten +0,0165 |
| Groter is beter | **Niet bij deze training:** 30M > 100M > 300M na 3 epochs, en 100M divergeerde na 6 epochs (TriModal −0,045) |
| De isomeerwinst komt uit het spectrum | **Ja.** Met een verwisseld spectrum −0,0002, beide modellen rond 0,17 |
| CAS9 helpt op de PubChem-pools van FRESHDEV en NP-DEV | **Alleen in een eenvoudige combinatie:** z(RAW) + z(CAS9) geeft +0,020 en +0,020 (lo90 +0,002), spectraal. Rangschikkers van bomen verliezen bij overdracht |
| CAS9 generaliseert naar structuren zonder naaste trainingsbuur | **Op BLIND wel:** CAS9 alleen +0,060 bij een maximale Tanimoto van 0,4–0,6. Nieuwheid verklaart het verschil met de NP-sets **niet** |
| De ontwikkelsets meten het testinstrument | **Nee.** FRESHDEV 0% en NP-DEV 0,3% timsTOF. Op BLIND zit het CAS9-voordeel vooral bij timsTOF (+0,074, in-sample). Dat bewijst geen LB-overdracht: V26f won ook op een set met ongeveer 72% timsTOF, en verloor |
| CAS9 verbetert de publieke Kaggle-score | **Onbekend.** Alleen een gelabelde LB-probe kan dat bevestigen (hoofdstuk 123, §4, trede T6) |

De poort van §4 voor opschalen naar 1B blijft gelden. Na de divergentie van 100M komen er eerst stabiliserende maatregelen (hoofdstuk 123, §7) voordat een grotere configuratie zinvol is.
