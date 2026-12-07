Engine-2 CPU-ranker: onafhankelijke broncontrole en exacte invoer
================================================================

Codex controleerde Claude's ranker.py op querymass uit precursor/adduct,
identiteitsgescheiden rollen, zes vaste features, kandidaatrecallnoemers,
controles en rankerfreeze vóór één holdoutmeting. De bronbestanden zijn
bytegelijk aan de geauthenticeerd opgehaalde COMPLETE Kaggle-testnotebook;
zie verified_test_sources.json. Dit is geen onafhankelijke competitie-GO.

De echte eigen single- en mergedmodellen zijn beide getraind; hun hashes
staan in launch_binding.json en worden vóór data-evaluatie geweigerd bij
afwijking. De afgeronde producer draaide 11409 respectievelijk 11272 stappen
binnen het tijdsbudget. De eind-dev-BCE is 0.138018 respectievelijk 0.148945.
De gerapporteerde train/dev-gap hoort bij stap 10000 en is niet de eindgap.
Zie fp_training_report.json. De campagne is niet tot alle geplande stappen
uitgelopen. BCE is geen MRR en geen officiële score.

De notebook gebruikt CPU, geen pandas en exact dezelfde geteste rankercode.
Alleen dependency-link optree en fail-closed hash/CPU-controles zijn toegevoegd.
De voorbereidingsreceipt is eveneens gepind. De datasetbronverwijzingen van
Kaggle zijn onversioneerd; de hashcontrole voorkomt stilzwijgende opvolgers.
Geen automatische herstart nadat holdouttoegang mogelijk is geweest.

De kandidaatwereld van deze proef bestaat uit de voorbereide eigen
trainingsidentiteiten, maximaal 128 massakandidaten per query. Dit is geen
volledige PubChem-kandidaatset en niet de productie V39s-ranking. Ook singleton-
pools en informatieve niet-singletonpools worden apart gerapporteerd.
Pas na alle vooraf vastgelegde controles volgt eventueel echte inference en
een onafhankelijke review voor een aparte wedstrijdproef. Deze launch dient
zelf niets in bij de competitie.
