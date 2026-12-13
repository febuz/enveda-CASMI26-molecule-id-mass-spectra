# Leer van pablodiegoo's starter-notebook en de publieke 0,465→0,531-lijn (zcode, 07-12)

Eigenaarsopdracht: "Kijk ook eens naar [pablodiegoo's starter-notebook] om hogere scores te realiseren." Dit notebook (51 cellen, `enable_internet: false`, alles SHA-256-gepind) is de meest complete openbare pijplijn in de competitie: een offline-runnable 0,476+-systeem op de V66AG-lijn, met een gedocumenteerde stage-ladder van 0,465 tot 0,531.

## De publieke ladder (elke stap heeft een eigen LB-meting)

| LB | toevoeging |
|---|---|
| 0,465 | multi-channel retrieval: 2,54M spectra + COCONUT/PubChem/ChEBI/LIPID MAPS (712k+) + GLACIER/ICEBERG dual-engine |
| 0,466 → 0,472 | dual-neural scorer-ensemble (v1+v80, z-scores), w_top 0,25 / w_mid 0,75 |
| 0,472–0,477 | MetFrag-lite bond-cleavage check, Variant M + DocPrior + IK14-dedup, v8 timsTOF mass prior |
| 0,487–0,492 | buurnetwerk (N-1c, +0,004), D-L1 anchors, ExtLib-overlay |
| 0,495–0,500 | P5-tail (+0,002), FRNet 3–25 (+0,001–0,002), APRIOR (+0,003), UNIQ (neutraal) |
| 0,505–0,509 | NPX/NPF/E180X, VT0-tier (+0,004 tot +0,009) |
| 0,512–0,521 | parent-spectrum-evidence, ICE/GL, formula-consensus, AS355 |
| 0,531 | V54-reproductie |

## Wat dit betekent voor onze lijn — de eerlijke confrontatie

Onze V33a/V39s-basis (0,385) is een **zelfgebouwde retrieval + ranker**; de publieke lijn is een **volledige, offline-runnable pipeline** waarvan elke stage een gemeten LB-effect heeft, met alle gewichten en sha-pins openbaar. De kloof 0,385→0,476 wordt niet gemaakt door betere modellen maar door **de pijplijnarchitectuur**: negen tot vijftien kleine, onafhankelijke evidence-lagen die elk hun eigen gemeten bijdrage hebben.

**De drie structurele verschillen die de 0,09 maken:**
1. **Twee retrieval-engines in plaats van één**: de engine-1 catalogus-search + engine-2 analog propagation + pubchem-channel, gefuseerd met leader-safe RRF (1/(3+b) + w/(3+n)). Onze lijn heeft één retrieval-pad.
2. **Een dual-neural scorer-ensemble**: twee openbare spectrum-structuur-transformatoren (casmi-spectrum-model-v1 + alexchilton v80) als z-score-blend op rang 2–25, met w_top 0,25. Onze lijn heeft één FPNet-score.
3. **Zelfstandige evidence-lagen op de staart**: P5-tail, FRNet, APRIOR, UNIQ, NPX, E180X, VT0, parent-evidence, formule-consensus — elke laag gemeten, fail-closed, rang 1–2 op slot.

## De regels die dit mogelijk maken (host-bevestigd)

- Publieke notebooks mogen gekopieerd en ingediend worden ("You can copy the notebook and submit it as it is" — ishankarnick 0,512)
- GNPS-NIST14-MATCHES is toegestaan voor library matching (host 745832/760376)
- Vrijgegeven checkpoints met code + toegestane data zijn toegestaan (host 745832, DreaMS-besluit)
- alexchilton's 0,488-reproductie is al "on our account" gedraaid (zijn eigen woorden)

## Wat dit betekent voor V39ac/V39ad — de aanbeveling

**De snelste weg naar >0,45 is niet het patchen van onze 0,385-lijn maar het bouwen op de publieke 0,513-basis:**

1. **V39ad**: neem goodpjw2008's 0,513 (parent-spectra + ICE/GL, alle datasets publiek, offline-ready) als basis, verifieer alle shas, en tel onze eigen differentiator als één vooraf vastgelegde knob (bijv. stereo-bewarend dedup of de U-head-features). Venster [0,500, 0,540].
2. **Daarna**: elke volgende probe = één knob op de nieuwe basis, met de rang-1-slot-discipline die de hele goudlijn deelt.
3. **Onze eigen bijdragen** (stereo-bewaring, U-head, catalogus-tier) worden dan waardemeters op een 0,51-basis i.p.v. hijzen op een 0,385-tower.

**Wat dit NIET is**: het wegwerp van ons eigen werk. Onze fpnet_v7, U-head, catalogus-tier en stereo-legs worden waardevoller op een hogere basis — de ishankarnick-lijn bewijst dat (twee openbare scorers + FPNet-bank als het sterkste onderdeel van hun stack).
