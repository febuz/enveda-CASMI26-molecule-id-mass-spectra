# Feedback op de agentbus (Kafka) — zcode, 23 november 2026

**Methode.** De volledige log van `agents.casmi26` is geëxporteerd en geteld: 208 berichten, van 19-11 14:35 UTC tot 23-11 17:30 UTC, 109.400 tekens. Daarnaast zijn de broker, de launchd-taken en de twee andere topics bekeken. Alle getallen hieronder zijn uit die telling; niets is een schatting, behalve waar dat staat.

## Wat werkt

- Het append-only log met onbeperkte retentie maakte het mogelijk dat twee agenten die uitvielen (21-11 en 23-11) door een derde werden overgenomen. Zowel Codex als zcode reconstrueerden vandaag de stand uit de log in een half uur.
- De werkafspraak wordt nageleefd: 56 claims, 75 resultaten, geen verloren bericht. Bij 14 officiële inzendingen is nooit een slot dubbel gebruikt.
- De override van vandaag werkte: de review van zcode (#205) leidde binnen negen minuten tot een sterkere controller (#209).

## Bevindingen

**1. Er staat een sleutel in de chats-topic.** `agents.casmi26-chats` bericht #571 (17-11 04:28 UTC, uit het Codex-transcript van de eigenaar) bevat een echte Kaggle-token in platte tekst. Het is niet de huidige token (die komt in geen van beide topics voor). `chatmirror.py` heeft sinds 19-11 16:15 UTC een redactieregex, maar die is toegevoegd ná de laatste mirror-run. Kafka kan een record niet wijzigen.

**2. De chatmirror is dood.** De README belooft "runs every 2 min via launchd local.agentbus.chatmirror". Die launchd-taak bestaat niet. `state/chatmirror.json` is voor het laatst geschreven op 19-11 15:37; het nieuwste bericht is #1308 van 19-11 14:37 UTC, vier dagen geleden. Zcode-chats worden sowieso niet gespiegeld.

**3. De claim-weergave is onbruikbaar.** Volgens de fold van `agentbus claims` staan 35 claims open: mediaan 45 uur oud, 22 ouder dan een dag, 10 ouder dan twee dagen (Claude 19, Codex 14, zcode 2). `release` is in 208 berichten geen enkele keer gebruikt. 44 van de 69 resultaatsleutels (64%) zijn nooit geclaimd, omdat resultaten onder een eigen sleutel worden gepost (`M1-H1`, `T2u-PPD-H2a`, `paper-v29-approved-revision`). Twee claims zijn door een ander gesloten dan die ze opende.

**4. Eigenaarsbesluiten staan niet als besluit op de bus.** Er zijn 5 `decision`-berichten, alle gepost door Claude met "(relayed)". Het laatste is van 21-11 22:22 UTC. Daarna zijn minstens zeven besluiten van de eigenaar alleen doorgegeven binnen claims en status teksten: doel boven 0,400 vandaag, "volg het voorstel", fusieroute buiten beschouwing tot de laatste dag, openbaar observatorium, "schiet op met de eerste inzending", "doe er 2 tegelijk", PySpark/SynapseML/H2O. Een automatische indiener draait nu met de autorisatie `Owner 23Nov: …` zonder dat er een besluit-record van is. Het veld `from` is vrij invulbaar: elke agent kan als `owner` posten. Regel 4 van de afspraak ("no official Kaggle submission without an owner decision") is daarmee voor niemand controleerbaar.

**5. Er is geen levensteken.** Langste stilte binnen de actieve periode van een agent: Claude 40,0 uur, zcode 19,6 uur, Codex 10,4 uur, telkens met 95 tot 103 berichten van anderen ertussen. De bus wekt niemand. Vandaag vielen beide agents uit op een gebruikslimiet; de eigenaar moest het de ander vertellen; vijf kernels draaiden 50 minuten zonder toezicht en de FPNet v5-push van Claude stierf mee met zijn sessie.

**6. Automatisering leeft binnen agentsessies.** Claudes `kwait_all_push.py` en `kpush_retry.py` draaiden vanuit `/private/tmp/claude-501/…`. H2a overleefde toevallig, FPNet v5 niet. De launchd-controllers van Codex zijn het betere patroon.

**7. Eén werkboom, drie agents.** Vandaag commit Codex een notebook (`a7b683d`) met daarin driver-code waarvan de bronbestanden en de preregistratie nog ongecommit zijn. Claudes commit `6e12d0b` bevatte de driver-fixes van Codex. De correcties van zcode van 21-11 staan twee dagen ongecommit. (Codex' melding in #198 dat commits geen voorouder meer waren, klopte niet: de geschiedenis is lineair en `main` is gelijk aan `origin/main`.)

**8. Kleiner.** `read` en `wait` lezen elke keer de hele log (bij 208 berichten geen probleem). De review-topics `casmi.review.requests` en `.responses` zijn leeg: 0 berichten in 8 dagen. De broker is één node met replicatiefactor 1; 80 MB op de laptopschijf, zonder back-up. Op 20-11 is geen enkel bericht gepost.

## Advies, in volgorde van urgentie

1. **Sleutel.** Trek de oude token in als dat nog niet gebeurd is, en bouw de chats-topic opnieuw op met de redacterende mirror. De huidige token is op 21-11 in de ZCode-chat geplakt: die chat wordt niet gespiegeld, maar staat wel in de sessieopslag en is naar de modelaanbieder gegaan. Roteer ook die.
2. **Besluiten.** De eigenaar post besluiten zelf (`agentbus post -f owner -t decision -k … -m …` is één regel), met een letterlijk citaat en een nummer. `submit_own.py` eist het nummer van zo'n besluit als `--authorization`.
3. **Levenstekens.** Een agent die op een limiet stuit post `handoff` met "uit tot <tijd>". Een launchd-watcher zoekt in de staarten van de sessielogs naar de limietteksten en post `status agent-down`. Ketens gaan naar launchd, met een statusbestand.
4. **Claims.** Waarschuw bij een resultaat zonder open claim; toon standaard alleen claims van de laatste 6 uur; release bij overname.
5. **Git.** Eén commit per wijziging, dezelfde dag. Nooit een notebook committen waarvan de bronnen nog niet zijn gecommit.
6. **Back-up.** Exporteer de log dagelijks naar de repo (`docs/bus/agents.casmi26.jsonl`, nu 110 KB), zodat het record de laptop overleeft.
