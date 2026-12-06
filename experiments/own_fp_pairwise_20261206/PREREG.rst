Eigen FP pairwise-hard-negative finetuning, Kaggle GPU
=====================================================

Vooraf vastgelegd op 6 december 2026 vóór nieuwe kwaliteitsmetingen.
Eigenaar: benut vooral Kaggle GPUs. #78/#56. Dit is een nieuwe objectief-
variant, geen herhaling van de afgeronde BCE-only single/merged-campagne.
Zelfde backbone/bitmask/rolverdeling, warm start uitsluitend eigen gehashte
singleb584d4a5 en merged3861cc0c. Geen extern checkpoint of publieke code.

Hypothese: een vaste pairwise-loss tegen nabije massakandidaten uit uitsluitend
TRAIN helpt de FP-voorspeller structureel verwante kandidaten onderscheiden.
Deze hypothese is geen toezegging van MRR-winst. Twee fasen in één Kaggle-
GPU-kernel; geen Colab/node2 replay. Node2 A6000 blijft van UltraMS.

Vaste loss: BCE + 0.25 * cross-entropy over zachte Tanimoto van voorspelde
FP-probabilities naar de eigen ware fingerprint en maximaal8 TRAIN-negatives,
temperatuur0.10. Negatives: andere canonieke TRAIN-identiteiten met spectra,
binnen max(10ppm,0.003Da) van de structuurmassa; uit maximaal16 dichtstbijzijnde
selecteer de structureel meest gelijkende met bit-Tanimoto. Geen claim dat
alle zulke kandidaten exact dezelfde formule hebben. Helft van de batch
wordt uit identiteiten met hard negatives gesampled, rest random TRAIN.
Geen dev/holdout-negatives en geen labelinjectie in evaluatiepools.

AdamW lr0.00001, weight_decay0.01, gradientclip1, fp32 voor stabiele loss,
batch64, maximaal12000 stappen/2700s per fase, totaaldeadline6000s incl.
voorbereiding en valideren. Kaggle session7200s; resterende quota minimaal4h
na reserveren. Beoogde venue één P100 (fallback beschikbare Kaggle GPU alleen
bij niet-toegewezen aanvraag, nooit dubbele actieve run). Vaste seed61206.

DEV: vaste512 queryrows, alle groepen binnen rol2, singlemerge0/merged0.6.
BCE en hard-negative softTanimoto-RR op een vaste massapool van DEV-identiteiten;
de pool wordt vóór enige nieuwe uitkomst vastgelegd. Alleen informatieve
pools tellen mee voor deze diagnostische conditional-RR; noemer/dekking apart.
De oorspronkelijke baseline wordt op exact dezelfde query/pool/context gescoord.
Selectie uitsluitend op vooraf vaste samengestelde DEV-loss; geen extra grid.
Baseline en tussentijdse metingen ondersteunen training, geen onafhankelijke
bevestiging. Holdout/rankerrol blijven voor modelselectie gesloten.

Publiceer beide fasecheckpoints met arch/bitmask/parentsha/source/step/devloss,
checkpointbestanden en resume-state, eindrapport met baselineverschil,
optimizerstappen/overflows, GPU, tijd, hashbinding en limitations. Geen automatische
promotie of competitieinzending. Nieuwe echte ranking/OOF-proef en onafhankelijke
review blijven nodig. CPU-contracten en bronfreeze vóór deze ene GPU-run.

Venue/budgetverduidelijking vóór uitvoering: de geïnstalleerde Kaggle API
meldt P100 als retired en vervangt die door T4x2. Daarom twee afzonderlijke
processen, single op GPU0 en merged op GPU1, gelijktijdig; zelfde vaste loss
en faseseeds. Elk2700s training, kinddeadline3000s incl.prep, gezamenlijke
watchdog3300s, session3600s. Conservatief maximaal2GPU-uur voor beide kaarten
samen. Geen tweede venue of opvolgende poging. Nieuwe invoer/bibliotheek-
fout vóór enige training is een aparte technische correctie, geen leerscore.
