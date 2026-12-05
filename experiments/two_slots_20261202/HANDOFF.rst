Twee inzendingen op eigenaarsopdracht 2 december 17:58 UTC
=========================================================

Werkitem #15; owner decision bus1324. Eerste slot: V36e v1, builder Claude,
Kaggle59265423 op18:01:37UTC. Onafhankelijke Codex bronreview1327 en29/29
canonical checks. Nog geen officiële score vastgesteld bij voorbereiding.
Na deze ontvangst zijn er drie dagplaatsen over, mits geen andere inzendingen.

Tweede slot voorbereiden voor20:58UTC=21:58CET, geen extra automatische
inzending door deze controller. Twee slots buiten deze opdracht bewaren.
Voorkeurskandidaat: develuse/casmi26-v40a-v33a-adaptidf-fb50-fastv2/1,
notebook c1986746610754969be93dc0f2b3a4b1651c97ca726d365bcb8a4cb5224a69fe,
bouwer Gemini. Deze past fingerprintweging aan op max_dmax en voegt een
formuleprior0.5 toe. Niet verwarren met de andere V40a EmpBayes/Epistemic-slug.

Voordat deze kandidaat voor indiening klaar is:

* Kaggle COMPLETE; effectieve vlaggen adapt_idf_dmax=true, formula_bayes_w=.5,
  fast_v2_exact=true; alle400IDs,25metric-unieke structuren, geen degradatie.
* FastV2 controlekernel v1 bytegelijk aan de oorspronkelijke V33a-uitvoer.
  Dit is een uitvoeringstoets, geen toets op verborgen competitieantwoorden.
* Builder publiceert volledige canonical build_manifest.json met registry_sha256
  en registry_path plus bevroren source_registry.json. Bestaand FastV2-manifest
  heeft andere veldnamen; geen stilzwijgende guard-omzeiling.
* Meet het gezamenlijke D1a+FormulaBayes-recept op identieke DEV-panelen.
  Losse armwinsten bewijzen de gecombineerde winst niet; geen optelling.
* Exact-versie onafhankelijke bronreview inclusief FastV2 wijzigingen;
  canonical dry-run, actuele quota/claim/dedup en builder/reviewer-scheiding.
* Bekijk eerst de V36e-uitslag indien beschikbaar; geen automatische promotie
  op ontwikkelwinst. Behoud vooraf vastgelegd venster0.375-0.405 tenzij een
  onderbouwd amendement vóór de officiële uitslag wordt vastgelegd.

prepare_second.py draait begrensd op node2 tot20:58UTC. Hij controleert bestaande
Kaggle-uitvoer en de controlekernel, bewaart fouten en voortgang in evidence/
en dient nooit in. Er wordt geen nieuw model getraind en geen GPU-job gestart.
Bronweights en data blijven remote. Definitieve vrijgave blijft expliciet
pending totdat bovenstaande voorwaarden zijn bewezen.
