# Actuele modellen en officieel bewijs

Peildatum van deze herziening: 2026-12-10T19:09:01.896574+00:00 (geauthenticeerde Kaggle-uitlezing).

Deze tabel bevat officiële publieke MRR@25. De score is geen top1-percentage. Een lege score blijft onbekend; zij wordt niet door nul of door een ontwikkelverwachting vervangen.

| Model | Publieke MRR@25 | Status | Officiële referentie |
|---|---:|---|---|
| Safe — V39cb-Safe-PopW | 0,385 | COMPLETE | 59636882 |
| RiskOn — Finalist-2-RiskOn-RC9-10 | 0,377 | COMPLETE | 59576145 |
| Safe — Finalist-1-Safe-L2Lead | 0,179 | COMPLETE | 59597225 |
| Track B — TB-531-fix-extlib | 0,531 | COMPLETE | 59546601 |
| V26e | 0,381 | COMPLETE | 59042373 |
| V33a | 0,385 | COMPLETE | 59219019 |
| V34a | 0,379 | COMPLETE | 59218818 |
| V35a | 0,381 | COMPLETE | 59227154 |
| V28b | 0,378 | COMPLETE | 59232085 |
| V32c | 0,344 | COMPLETE | 59209792 |
| V36e | 0,384 | COMPLETE | 59265423 |
| V39a | 0,380 | COMPLETE | 59266448 |
| V39b | 0,377 | COMPLETE | 59266468 |
| V39c | 0,379 | COMPLETE | 59269170 |
| V39e | 0,354 | COMPLETE | 59294620 |
| V39f | 0,353 | COMPLETE | 59294690 |

V33a en de genoemde Safe-versie delen 0,385. De hoogste publieke score in deze accountuitlezing is 0,531 voor Track B, dat een gecrediteerde openbare pijplijn reproduceert. De tabel scheidt die route van onze eigen Safe- en RiskOn-recepten. De volledige uitlezing staat in `metadata/official_scores.json`. Hoofdstuk 49 blijft de historische meetreeks beschrijven.

Sinds 2 december vereist een volgend modelhoofdnummer eerst een officiële scoregrens: de V39-reeks moet minimaal 0,390 halen voordat V40 is toegestaan. Voorspellingen, DEV-resultaten en PENDING-inzendingen ontgrendelen dat nummer niet. Technische slugs die eerder een te hoog nummer kregen blijven herkenningscodes; een modelalias legt de bedoelde versie vast.

De technische kernelidentificator, het modelalias en de papereditie blijven afzonderlijk vastgelegd voor herleidbaarheid.

## Private uitlezing na de deadline (15 december 2026)

Peildatum: 2026-12-15, geauthenticeerde Kaggle-uitlezing nadat de wedstrijd op 14 december 2026 om 23:59 UTC sloot. De tabel toont afzonderlijke COMPLETE-inzendingen. De officiële teamselectie en eindplaats zijn hiermee niet vastgesteld.

| Variant | Referentie | Publiek | Privé | Privé − publiek |
|---|---:|---:|---:|---:|
| Safe - V39cb-Safe-PopW | 59636882 | 0,385 | 0,327 | -0,058 |
| RiskOn - Finalist-2-RiskOn-RC9-10 | 59576145 | 0,377 | 0,331 | -0,046 |
| Track B - gecrediteerde reproductie | 59546601 | 0,531 | 0,364 | -0,167 |
| dj_slag v5 SAFE | 59882412 | 0,379 | 0,332 | -0,047 |
| dj_slag v5 RiskOn v2 | 59882417 | 0,381 | 0,340 | -0,041 |
| dj_slag CAS9-2,5M JEV PyCaret | 59886751 | 0,377 | 0,329 | -0,048 |

Safe-PopW lag publiek 0,008 voor op RiskOn-RC9-10 en privé 0,004 achter: die volgorde keert om. De voorsprong van de gecrediteerde externe reproductie op Safe-PopW kromp van 0,146 naar 0,037. Bij de twee v5-inzendingen bleef de volgorde gelijk. De verschillen tussen beide testdelen geven geen uitsluitsel over de oorzaak; zonder gepaarde uitkomsten per molecuul kan de onzekerheid van deze verschillen niet worden bepaald.

De publieke tabel hierboven blijft ongewijzigd staan als de stand van 10 december. Zij is niet herschreven: een publieke rangorde die achteraf onjuist blijkt, is juist leerzaam omdat zij vooraf is vastgelegd.
