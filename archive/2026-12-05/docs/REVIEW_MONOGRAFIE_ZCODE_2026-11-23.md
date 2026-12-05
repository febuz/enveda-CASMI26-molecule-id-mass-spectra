# Review van de monografie — zcode, 23 november 2026

**Wat is gelezen.** Volledig en tegen de bronnen gecontroleerd: hoofdstuk 84 (klassementsstatistiek), 94 (nieuwe scores en selectiebias), 97 (bewijsregister), het voorwoord, de zcode-paragraaf van hoofdstuk 48, en de voorwerk-bestanden op scoreuitspraken. Gericht gecontroleerd: de twaalf correcties van 21 november, alle hoofdstuknummer-verwijzingen, de fusiestatus in 45/54/55/58, de programmatafel en de energiepassage in 58, de prioriteiteitentabel in 88, de formulering van 107.
**Niet gelezen:** hoofdstukken 74–76, 77–83, 85–87, 91–93, 95–96 en 100–106 (ongeveer 45.000 woord). Vier parallelle reviewers waren opgezet, maar alle vier werden afgebroken door de gebruikslimiet van het model. Over die hoofdstukken zegt deze review dus niets.

**Bronnen.** `docs/AUDIT_2026-11-19.rst` (stand 19:20 UTC), `reports/official_submission/`, de berichtenbus (#1–#217), en de Kaggle-API voor de inzendingsnummers van vandaag.

## Oordeel in het kort

De nieuwe hoofdstukken van Codex (94, 97, 107) zijn zorgvuldig: zij scheiden waargenomen score, ontwikkelmeting en voorspelling, en noemen hun eigen grenzen. De zwakke plek zit elders. Het boek groeide in twee dagen van 73 naar 107 hoofdstukken, en de teksten die de stand van zaken beschrijven liepen niet mee. Het voorwoord, de programmatafel en de prioriteitenlijst beschrijven de situatie van 21 of 22 november. Daarnaast spreekt hoofdstuk 84 zich uit over een eigenschap van het onderzoek ("geen selectie") die hoofdstuk 94, terecht, tegenspreekt.

## Bevindingen

### Hoog

**1. Het voorwoord beschrijft de stand van 21 november.** `00_voorspraak.md`, regel 7: "Kaggle registreert V4-inzending 58563078 als voltooid met een publieke MRR@25 van 0,263" en "De nieuwe pattern-feature-ablation is nog in uitvoering". Regel 13: "V4 bereikte vervolgens 0,263". De beste officiële score is 0,341 (V12). `voorwerk/03_samenvatting.md` zegt dat wel ("van 0,177 naar 0,341") en `voorwerk/06_actuele_modelversies.md` ook. De lezer krijgt op bladzijde 1 twee verschillende werkelijkheden. De leeswijzer eronder is wél bijgewerkt, dus het is geen bewuste keuze.

**2. Hoofdstuk 84 §4 spreekt hoofdstuk 94 tegen.** Regel 83: "Onze inzendingen zijn vooraf vastgelegd. De variant lag vast vóór de publieke score bekend was, dus er is geen selectie over pogingen. Onze publieke scores zijn daardoor zuivere schatters van ons werkelijk niveau." Hoofdstuk 94: "De keuze van het laatste slot voor E0 volgde nadat V10 en V11 waren gescoord. De slot-4-regel voor het al dan niet behouden van de prior gebruikte bovendien expliciet het eerdere leaderboardverschil V9 versus V7. [...] Een volledige afwezigheid van hindsight of overfitting is hiermee niet bewezen." Daarnaast is de primaire vorm van V8 gekozen met de LB-uitslag van V6 als aanleiding (bus #115), en gaan V14 en V15 vandaag in nadat hun kalibratiepoort faalde. Vooraf vastleggen begrenst selectie; het schakelt haar niet uit. Regel 83 moet dezelfde formulering krijgen als hoofdstuk 94. De conclusie ("voordeel bij de verschuiving van publiek naar privé") vervalt daarmee of wordt een hypothese.

**3. Het bewijsregister quote het oude, te optimistische T9-getal zonder kanttekening.** Hoofdstuk 97, tabel "Centrale tabel van eigen ontwikkelproeven", rij T9-E1: "MRR novel 0,128; top-1 ongeveer 9,7%; gemapte winst +0,066 — Ontwikkelbewijs, geen verse bevestiging". Dat is de onbehandelde meting. De T2u-addendum laat zien dat in die panelen de nieuwe waarheid zijn eigen catalogusrij hield (eigen documentatieprior en COCONUT-vlag); gecorrigeerd is de klasse-3-MRR van E1 0,038 in plaats van 0,128, ongeveer drie keer lager, en precies wat het leaderboard suggereert (AUDIT "T2u addendum" en "T2u result", bus #172, #187). In het hoofdstuk dat de centrale claims moet dragen, hoort die correctie in de rij zelf.

### Midden

**4. Hoofdstuk 84 §1: de kalibratiecontrole is verouderd.** "Zes vooraf vastgelegde voorspellingen wijken gemiddeld −0,001 af, met standaardafwijking 0,011. [...] Onze vertaling van de toetsopzet naar het klassement is dus zuiver." De zes punten kloppen (ik kom op +0,001 en 0,0115). Maar V10 week −0,035 en V11 −0,043 af van het middelpunt (hoofdstuk 97), drie tot vier standaardafwijkingen. Met tien punten is de conclusie "zuiver, spreiding is klassementsruis" niet meer houdbaar; de V10-missing was een systematische overschatting van de overdracht.

**5. Hoofdstuk 84 §3: een oorzaak toegekend aan een waarnemingstabel.** Regel 71: "Dat is de signatuur van een maximum over pogingen, niet van systematisch betere methoden." Uit de tabel volgt een verband tussen aantal inzendingen en score. Dat teams die vaker inzenden ook meer moeite doen of beter zijn, is niet uitgesloten. De projectregel zelf zegt dat een score geen oorzaak isoleert; maak het "kan een signatuur zijn van" en noem het alternatief.

**6. Drie verschillende getallen voor dezelfde grootheid.** Hoofdstuk 84: het publieke klassement rust op "$n\approx 125$" moleculen, meetfout 0,036. `voorwerk/03_samenvatting.md`: "ongeveer 132 moleculen, met een standaardfout van ongeveer 0,03 tot 0,04". Elders in het project: "±0,02". Geen van de drie geeft een bron. Het aandeel publiek/privé is niet bekend; schrijf dat het om een schatting gaat, gebruik één getal en leg uit hoe het is afgeleid.

**7. Het rekenvoorbeeld in hoofdstuk 84 §5 werkt met V9 als referentie.** "naast V9 met $\mu_2 = 0{,}313$". V9 is niet meer de zittende kandidaat: V10 staat op 0,334 en V12 op 0,341. De wiskunde klopt; de getallen niet meer.

**8. De fusiestatus in vier hoofdstukken is verouderd — dit zijn mijn eigen notities van 21 november.** Hoofdstuk 45 regel 189, 54 regel 27, 55 regel 100 en 58 regel 177 zeggen: teruggetrokken, "geldt niet meer voor inzendingen". De eigenaar heeft daarna opnieuw besloten (AUDIT "Owner decision fusion", 23-11 14:00 UTC): de route staat buiten beschouwing tot de laatste dag (14-12), alleen als GPU-capaciteit overblijft, en de voorbereiding is vastgelegd. Dat de kernel van Kaggle is verwijderd, klopt (gecontroleerd).

**9. Programmatafel, hoofdstuk 58 regel 194.** "| T10 | PubChem-kanaal [...] | Codex | loopt (dekking) |". Twee fouten. Het kanaal is door Claude gebouwd (bus #141), niet door Codex. En het loopt niet meer: het is als V12 ingediend (0,341, +0,007 tegen V10, adoptieregel niet gehaald), de dekking is gemeten (98,1% in M1) en het voorselectie-onderzoek H1 is vandaag afgerond. Zelfde toeschrijving in hoofdstuk 55 regel 100 ("Het PubChem-kanaal toetst Codex") en in de roltabel van hoofdstuk 48.

**10. Prioriteiteitentabel, hoofdstuk 88 regel 459.** Rang 1: "T5 + T4 [...] sterkste bewijs (T5)". Beide zijn vandaag getest: R1 +0,0008 en T4 −0,0002 op DEV, regel niet gehaald (AUDIT "R1/T4 result"); de staart-herordening van Codex was negatief (bus #169). De verklaring staat in het dossier: onze uitbreidingskandidaten worden door dezelfde rangschikker gescoord, dus er is geen fusieconflict om tegen te beschermen. Een prioriteitenlijst die haar eigen nummer 1 niet bijwerkt, misleidt.

**11. Hoofdstuk 48 over zcode.** Feitelijke fout: in de roltabel staat "PubChem-kanaal" bij Codex. Verder juist, maar de paragraaf eindigt op 21 november. Ontbreken: de uitkomst van de energie-verstoringstoets (geen correctielaag nodig, bus #152), de OOM-herstelling in `fpnet_train.py` die Colab en Kaggle-T4 weer mogelijk maakte (commit 67f45e4), en de overname van 23 november. Het model is inmiddels GLM 5.4.

### Laag

**12. Hoofdstuk 58 regel 23.** "De energie speelt de rol van tijd." staat nog als hoofdzin; de nuance staat er tussen haakjes achter. Keer het om: noem het een analogie in de hoofdzin.

**13. Versiebeheer van de renderings.** In de bronmap staan 23 docx- en 23 pdf-bestanden (v17 tot en met v34), ongecommit, met dubbele datums in de namen. Sinds v34 bestaat `metadata/chapter_version_index.json`. Beslis of renderings in de bronmap thuishoren.

## Gecontroleerd en correct

- Wiskunde van hoofdstuk 84: e(10) = 1,54, e(100) = 2,51, e(300) = 2,87; de formule van Clark (1961); het rekenvoorbeeld geeft 0,3418.
- Hoofdstuk 94 en 97: alle scores en inzendingsnummers (58699932, 58734466 en 58745805 vandaag via Kaggle geverifieerd); alle verschillen en percentages.
- De twaalf correcties van 21 november staan er nog in; de verwijderde getallen zijn nergens teruggekomen.
- Alle aangehaalde hoofdstuknummers bestaan.
- Hoofdstuk 107 doet geen superioriteitsclaims; het zegt uitdrukkelijk dat de afleiding geen MRR-winst bewijst.

## Verwerking op 23 november (opdracht eigenaar: "update de paper waar je inconsistenties ziet")

Alle bevindingen hieronder zijn dezelfde dag in de bron doorgevoerd, elk met een gedateerde correctienoot en zonder inhoudelijke herschrijving. De pdf is niet opnieuw gebouwd; de volgende build neemt de bron over.

| Bevinding | Hoofdstuk | Wat is gewijzigd |
|---|---|---|
| 1 voorwoord verouderd | 00 | Status alinea en samenvatting naar de stand van 23-11, met verwijzing naar `06_actuele_modelversies.md` |
| 2 "geen selectie" | 84 §4 | Alinea herschreven in overeenstemming met hoofdstuk 94: vooraf vastleggen begrenst selectie, drie adaptieve keuzes genoemd |
| 3 T9-getal zonder correctie | 97 | Rij T9-E1 aangevuld met de gecorrigeerde waarden (0,037; ongeveer +0,017 tegen officieel +0,021) |
| 4 kalibratiecontrole verouderd | 84 §1 | Aanvulling met de misses van V10 (−0,035) en V11 (−0,043) |
| 5 oorzaksclaim | 84 §3 | "Signatuur van ... niet van" naar "wat een maximum voorspelt; het verband, niet de oorzaak" |
| 6 drie getallen voor dezelfde grootheid | 84 §1 | 125 als schatting gemerkt, 132 genoemd |
| 7 rekenvoorbeeld met V9 | 84 §5 | Voorbeeld met de stand van 23-11 toegevoegd (θ 0,0253; E[max] ≈ 0,348) en de gevolgtrekking voor V12, V14 en V15 |
| 8 fusiestatus (eigen notities) | 45, 54, 55, 58 | Status 23-11 toegevoegd: buiten beschouwing tot 14-12 |
| 9 T10 toegeschreven aan Codex, "loopt" | 58, 55, 48 | Toeschrijving naar Claude; status "ingediend als V12" |
| 10 prioriteit 1 in de tabel | 88 | Uitkomst van R1/T4 en de staart-herordening in de rij |
| 11 hoofdstuk 48 over zcode | 48 | Roltabel gecorrigeerd; aanvulling 23 november |
| 12 energie als klok | 58 | Analogie in de hoofdzin |

Aanvullend gevonden met gerichte zoektochten over de ongelezen hoofdstukken en ook doorgevoerd:

- Hoofdstuk 19, regel 77: "de huidige empirische basis" was V4 met 0,263.
- Hoofdstuk 56, regel 27: het register noemde V5 met 0,284 als beste model (gedateerd 21-11).
- Hoofdstuk 78, regel 27: "laatst geverifieerde eigen hoogste score" was V7 met 0,303.
- Hoofdstuk 49: de T9-tabel met klasse-3-MRR 0,128 en "41% op plaats 1" zonder correctie; de productie-code geeft 0,037.
- Hoofdstuk 89, "Bereik": "gerichte generatie bereikt ongeveer 39%" is de verkennende unie met de brede expansie; T2 alleen bereikt 16,7% (één stap) en 22,2% (twee stappen) en haalde zijn regel niet.

Niet aangepast: de 23 docx- en 23 pdf-bestanden in de bronmap (bevinding 13) en de hoofdstukken die niet zijn gelezen.

## Aanvulling 24 november

**Dekking, eerlijk.** Zes reviewers zijn driemaal gestart en steeds afgebroken door de gebruikslimiet van het model. Zij hebben de hoofdstukken 74–83, 85–87 en 90–107 dus nog steeds niet gelezen. Zelf gedaan vandaag:

- Hoofdstuk 115 volledig, samen met de preregistraties T1-cc en T1-v3 en de code in `experiments/forward_t1v3/` (beoordeling op de bus, #350).
- Hoofdstuk 108 op de volgorde van meting en preregistratie.
- Gerichte zoektochten over álle 97 hoofdstukken: geen verouderde "beste score"-uitspraken meer buiten de al gecorrigeerde hoofdstukken, geen "bevestigd"- of "gevalideerd"-claims over kandidaten in de hoofdstukken 100–119, geen opschepperij in de hoofdstukken 108–115.

**Bevindingen.**

1. *Hoofdstuk 115, titel.* "Een voorwaarts model dat werkt", terwijl het hoofdstuk zelf zegt dat T1-v2 zijn regel niet haalde en T1-v3 nog niet getoetst is. Voorwaardelijke titel voorstellen; niet gewijzigd (vers hoofdstuk van de auteur, die eraan werkt).
2. *Hoofdstuk 108, regel 23, doorgevoerd.* De tekst noemt de drempel 0,50 "een vaste hypothese" die na de uitslag niet wordt bijgesteld. In het dossier ging de eerste gepaarde ontwikkeldiagnostiek (23:24 UTC op 23-11) vooraf aan het preregistratie-document (00:16 UTC op 24-11); de map stond niet in git en de bus bevat geen eerder tijdstempel van de drempels. De uitkomst zelf is eerlijk gerapporteerd (geen robuuste winst). Toelichting met de controleerbare volgorde toegevoegd.
3. *T1-cc, dossier.* De uitslag (528 identiteiten; wisselconsistentie 0,603 met S en 0,619 met S_cc; kanscorrectie niet aangenomen) staat in hoofdstuk 115 en in `reports/t1v3_20261124/t1_cc_report.json`, maar nog niet in het AUDIT-dossier.

**Niet gelezen en niet beoordeeld:** hoofdstukken 74–83, 85–87, 90–107 en 109–114 inhoudelijk; alleen mechanisch gescand.

## Wat dit betekent voor de inzendingen van vandaag

De beslisregel van hoofdstuk 84 §5 voor de twee finale inzendingen zegt: "Twee bijna identieke inzendingen leveren niets extra op", en noemt als tweede keuze "met en zonder PubChem-kanaal". V14 (PCP300) en V15 (PCP150) verschillen van V12 alleen in de voorselectie van het PubChem-kanaal; op DEV is het verschil tegen V12 +0,016 en +0,014 binnen de populatie "waarheid in PubChem", wat op het publieke klassement neerkomt op naar schatting +0,001 tot +0,003. Voor de finale twee tellingen hoogstens één van {V12, V14, V15}. De waarde van de twee inzendingen van vandaag is daarmee een verkennende meting, geen verbetering van het finale paar. De leesregel uit Z1 geldt: 0,325–0,361 is een venster, geen voorspelling.
