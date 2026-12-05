CASMI release-review en onafhankelijke uitvoeringscontroles
==========================================================

De live Kaggle-API bevestigde op 1 december 2026 om 22:13 UTC V33a/ref
59219019 als COMPLETE met publieke MRR@25 0,385. Dat is +0,004 (+1,05%)
tegen V26e/0,381. Het dagdoel 0,38862 is daarmee nog niet gehaald. V33a
was al door de bestaande bouwer ingediend; deze reviewer schrijft die
modelbouw of inzending niet aan zichzelf toe. V34a/ref 59218818 was nog
PENDING. Zie official_results_readback.json voor de exacte API-readback.

V35a/4, notebook 8d27ab203bf28ac5861e1976854877969ec06f4daea5a5bc402cf04ab71fb981,
kreeg op AgentBus1238 een conditionele bron-GO voor een diagnostische
inzending. Alle zeven Kaggle-broncellen zijn exact gelijk aan de kandidaat;
de source-sets en de runtime-validatie dekken dezelfde inputs. De eerder
gevonden CSV/detail-fout is in deze versie hersteld. COMPLETE, de volledige
400-ID/25-identiteiten/hash-audit, >=90% gescoorde paren per model, de
canonieke dry-run, quota, claim en deduplicatie blijven releasevoorwaarden.
Een bron-GO is geen uitvoerbewijs, inzendbewijs of bewijs van scorewinst.
De bestaande bouwer Claude behoudt beide beoogde slots en de indienerrol.

De V35-bewijscontrole draait op Kaggle CPU als
develuse/casmi26-v35-production-replay-audit/1 en is COMPLETE. De 600 groepen
vertegenwoordigen 300 identiteiten, met twee samenhangende klasseproeven
per identiteit. De bootstrap trekt daarom identiteiten gezamenlijk over
klassen. De oorspronkelijke no-MSG-of-afwezig-groep van 264 bevat 48 groepen
waarvan de waarheid wel in MSG voorkomt maar uit top60 ontbreekt. De juiste
metadata-stratum truth_in_msg=false omvat 108 identiteiten/216 groepen.
Dit exacte sleutelvlaggetje is geen certificaat voor uitsluiting van alle
tautomere/canonieke aliassen uit de modeltraining.

Vaste bestaande gewichten, productie-replay en 90%-interval over identiteiten:

* ICEBERG: W_COMP-delta +0,006510, interval [-0,002636; +0,015915].
* GLACIER: +0,000485, interval [-0,009563; +0,011190].
* ICEBERG+GLACIER: +0,004244, interval [-0,008092; +0,017029].

Dit is een verkennende lezing van hergebruikt DEV, geen nieuwe bevestiging
of voorspelling van het leaderboard. De volledige groep geeft voor de
combinatie +0,025970, maar de trainingsblootstelling maakt die uitkomst
ongeschikt als onbevooroordeelde generalisatieclaim. De productievariant
van de z-transformatie reproduceert de bestaande punteffecten hier.
Rang-1-winst/verlies wordt rechtstreeks uit oude/nieuwe rang1 geteld;
een overgang rang 2 naar rang 1 telt mee, ook al is de RR-delta precies 0,5.

V28b/1, notebook 81bd41fc, is exact op Kaggle teruggelezen. Het oude
K1-rapport bevatte gate_K1=false en NaN voor Spearman, met een singleton
tussen de eerste 40 queries. De eigen Kaggle CPU v2 vond na correcte
singletonbehandeling mediane Spearman 0,547619 in plaats van de vereiste 0,99.
Dat leidde terecht tot een tijdelijke release-stop op AgentBus1239.

De referentieprovenance is vervolgens onderzocht: de ablatielauncher
overschrijft steeds cas9_pool_feats_FRESHDEV.npz. De laatste A3-run gebruikt
checkpoint a4b9f066, terwijl de kandidaat ep8/7687da0f bevat. De oude
vergelijking bewijst daardoor geen ep8-uitvoeringsfout. Een nieuwe, exact
gehashte ep8-referentie is op Colab L4 berekend voor dezelfde 40 queries en
5688 kandidaten: 41,91 s, torch 2.14.1+cu130, RDKit 2026.03.3, MHA-fastpath uit.
Referentie-SHA256 e8a06f42ef0294ab3b8cde3ccf853d5d53fb4096c9177dd9a38363701a74c1d8.
De modelklassen, peaks_of en feats zijn via AST-hashes gelijk aan de
trainingsbron. Deze statische controle vervangt geen numerieke pariteit.
De CPU-herhaling tegen de juiste GPU-referentie is als v3 COMPLETE en
geslaagd: mediane Spearman 0,999968709 over 39 informatieve groepen,
minimum 0,998632479, globale Pearson 0,999994841 en maximale absolute
afwijking 0,001763821. De singleton wordt afzonderlijk gerapporteerd.
Het oude mislukte rapport blijft bewaard; de drempel is niet verlaagd.
Daarmee is het numerieke bezwaar inhoudelijk opgelost. De bron-GO blijft
conditioneel op de volledige kandidaatuitvoer en inzendcontroles. De bouwer
moet een nieuw reviewverzoek na de eerdere stop plaatsen voordat de
autopilot wordt hervat; de reviewer neemt de indienerrol niet over.
Dit bewijst een numerieke microtoets op twee platforms en geen volledige
Colab-competitierun, onafhankelijke kwaliteitstoets of leaderboardwinst.

Relevantie: deze review breidt de kandidaatcatalogus niet uit en bewijst
geen extra moleculebereik. Accuratie: officiële MRR en verkennende
rangorde-effecten blijven gescheiden. Tijdigheid: 41,91 s is een kleine
referentierun, geen volledige competitie-inferentietijd. Nieuwe tests liepen
uitsluitend op Kaggle CPU en Colab GPU; geen modeldata of modeluitvoering
op de laptop. De tijdelijke Colab-sessie is afgesloten.

Issue 17 blijft open: de canonieke inzendguards op node2 zijn niet gelijk
aan de oudere main-bestanden. Deze review wijzigt of overschrijft ze niet.
De bron-GO eist de bestaande canonieke hashes en een volledig groene
dry-run. Zie release_review.json. Geen officiële inzending is door de
reviewer gedaan. De uiteindelijke uitvoer-, inzend- en scorestatus worden
alleen uit verse API-receipts toegevoegd.

Follow-up 22:28 UTC: de officiële API bevestigt V34a/ref59218818 als
COMPLETE met 0,379, dus -0,006 tegen V33a/0,385. Zie
official_results_followup.json. Een aanvullende bevroren interactieproef
op Kaggle CPU is voltooid; INTERACTION_RESULTAAT.rst beschrijft de uitkomst
en de beperkingen van deze vaste-top60-proxy. Extra effecten van BIO en
forward-modellen zijn hierin niet volledig optelbaar. De incrementele
meerwaarde boven BIO blijft onzeker; geen nieuwe promotie of slotactie.
