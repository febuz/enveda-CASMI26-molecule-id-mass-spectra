# Kandidaatvenster — own-FP DEV, 6 december 2026

`develuse/casmi26-reachability-dev-20261206/1` COMPLETE; Kaggle-broncellen zijn
teruggelezen en beide identiek aan de lokaal vastgelegde notebook. Werkercode
`b6e023ae8623ece79cf87ff088f7ba3f0080aadaad6beff4b97f70fbbb88c02f`,
preregistratie en worker commit `5f54c2b`, notebook
`fbebbcaf4f71a1846f2bb9799a3e382d81ff0c1c0e05bf293f0e43ac2b11fbc5`.
Output SHA-256 `1c93b2be6ce9bdd524ba52b6bf3a7806e1cdd3ee21edf800e529f37f41658bf3`.
RDKit 2026.03.3, worker zonder pandas; invoerbestanden tegen het receipt gehasht.

Per DEV-identiteit is het eerste bruikbare spectrum gebruikt: 2.705
identiteiten, één zonder bruikbaar spectrum. Een eigen referentie-universum van
91.004 identiteiten is op basis van afgeleide neutrale massa gesorteerd, zonder
de waarheid in de volgorde te gebruiken; de waarheid zit wel in dat universum.
DEV is hergebruikt. Er is geen klasse-indeling of production retrieval.

| Venster | Waarheid in venster | Waarheid binnen massagerang 60 | Gemiddelde pool | Pool p95 |
|---|---:|---:|---:|---:|
| 10 ppm, minimaal 0,003 Da | 2.590/2.705 (95,75%) | 2.590/2.705 | 11,41 | 34 |
| 20 ppm, minimaal 0,003 Da | 2.618/2.705 (96,78%) | 2.618/2.705 | 16,81 | 49 |
| 50 ppm, minimaal 0,003 Da | 2.626/2.705 (97,08%) | 2.626/2.705 | 37,92 | 117 |

Bij 20 ppm zijn 28 extra identiteiten bereikbaar in deze pool, bij 50 ppm nog
8 daarboven. Zeven onbekende adducten blijven in deze meting alle drie missen.
De bestaande referentie-universum bevat ook andere rollen als ongetagde
kandidaten; alleen DEV is als gelabelde query geëvalueerd en HOLDOUT is niet
als evaluatiecohort geopend. Dit is geen uitsplitsing voor de wedstrijdklassen,
geen bewijs dat de eigen productiepipeline 28 moleculen terugvindt, en geen
ranking- of leaderboardverbetering. Op PubChem-schaal kunnen kandidaatdichtheid
en top-60-verlies anders zijn; testen daarvan vergt een productiegetrouwe
retrieval-run met vaste budgetten en een nieuwe onafhankelijke evaluatie.
