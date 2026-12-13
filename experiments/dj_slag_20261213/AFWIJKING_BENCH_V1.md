# Benchmark dj_slag v1: uitslag en één afwijking (2026-12-13T21:56:04Z)

- Set V (n=819): E5 0,53707, dj_slag 0,54401, winst +0,00694 [+0,0021; +0,0120]; 78 beter, 53 slechter. Gelijk aan de simulatie (0,54401) en binnen de verwachting.
- V39dj op dezelfde set 0,54354. Stap 10d in 9 van 9 delen OK; plaats 1 van E5 nergens gewijzigd.
- **Afwijking:** de eis "afgeschermde moleculen gelijk aan E5" is bij 254 van 255 gehaald, niet bij alle 255. `score_dj.py` telde deze eis niet mee in `passed`.
- Oorzaak, nagerekend: bij V1K_0807 staat één stof twee keer in de kandidatentabel. Het terugschrijven op sleutel trekt de tweede rij gelijk (verschil 3e-9), en dat wisselt een gelijkstand op plaats 25/26.
- Effect op de MRR: nul; het juiste antwoord staat op plaats 1. Het notebook is niet aangepast. v2 gebruikt dezelfde code en kan hetzelfde tonen.
