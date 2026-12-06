Kaggle GPU-campagne: actieve opvolging
====================================

GPU notebook v1: develuse/casmi26-own-fp-pairwise-20261206/1.
Broncommit2ce034b, pairwise.pye2dfff15, notebook005dd0fc; geen algoritme-
wijziging na launch. Live stream bevestigt PAIR_GPU Tesla T4 2. Het proces
is RUNNING. Dat is nog geen geverifieerde optimizerstap of kwaliteitsresultaat.

De read-only watcher monitor.py bewaart status en haalt uitsluitend kleine
fase-/eindrapporten en logs op na COMPLETE/ERROR. Uitvoer in
/private/tmp/casmi-pairwise-monitor-20261206. Wake lock is aan de actieve
watcher gekoppeld, geen losstaande placeholder. De watcher start nooit een
GPU-run of retry en promoveert niets. Zijn eerste SDK-responseconversie is
gecorrigeerd; huidige statusreadback is geslaagd. Modelrun is niet herstart.

Bij afronden: controleer parent/source hashes, werkelijke optimizerstappen,
selected_step (0 betekent oudermodel behouden), TRAIN/DEV-noemers en loss-
verschillen. Geen proxy-RR naar CASMI MRR vertalen. GPU-eindscore nog null.
Er is geen holdout gebruikt. Nieuwe echte ranking/OOF-proef met afzonderlijk
vastgelegde controles blijft nodig. Laat de lopende run niet op andere
hardware dupliceren. Houd minstens4Kaggle-GPUh reserve en budget conservatief
met beide kaarten. Faulted node2A5000 blijft buiten gebruik; A6000 is UltraMS.
