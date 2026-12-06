P2: labelblind spectrumbuurnetwerk, beschermde kop
================================================

Issue 78, busclaim1772. Nieuwe zelfstandige implementatie; geen wijziging
van de productie-ranker of bestaande M8-policy. Vaste primaire proef,
geen parameterraster of DEV-afhankelijke instellingen.

Hypothese: spectra van verwante verbindingen leveren informatie over de
kandidaten op rang3-25 via de chemische overeenkomst met sterke kandidaten
bij spectrale buren. Dit is geen bewijs voor een exacte identiteit of taxon.

Een query gebruikt de eerste bruikbare spectrumrij uit de bestaande
panelspectrumgroep. De eerste zes of meer fragmenten moeten niet de
precursor zijn: binnen1,5Da van de precursor wordt verwijderd. Selecteer
maximaal128pieken op intensiteit, worteltransformeer en L2-normaliseer.
Modified cosine: directe massa-overeenkomst of verschuiving met het
precursormassaverschil, tolerantie0,02Da, greedy een-op-een piekmatching.
Alleen hetzelfde ionisatiemodus/adductkanaal. Minimaal6matches en cosine
minstens0,60. Per query maximaal5buren, gewichten cosine^4.

Buurondersteuning van kandidaatc is per buur het maximum over diens
oorspronkelijke top5 van MorganR2/2048 Tanimoto(c,b)/rang(b). Neem het
gewogen gemiddelde over buren. Rangschik uitsluitend de bestaande
posities3-25 op z(baseline over de volledige querypool)+0,25*ondersteuning.
De oorspronkelijke eerste twee en posities26+ blijven exact staan.
Geen kandidaat-invoeging, iteratieve propagatie, eigen-buur of labels in
features. Ontbrekende chemie van een actieve buur wordt overgeslagen;
ontbrekende chemie van de doel-top25 geeft ongewijzigde terugval.

Screen uitsluitend R3DEV, per klasse een afzonderlijk netwerk en maximaal
één query per identiteit binnen dat netwerk; anders stop. Geen R3HOLD.
Labels uitsluitend achteraf voor baseline/candidate MRR25, paired identity-
bootstrap4000, top1/top2-invarianten en echte bijdrage. Primaire score is
het gemiddelde per identiteit over de beschikbare klassen; klassen ook
apart. Vooraf groen voor verdere bevestiging: delta>=0,002 en CI95ondergrens>0,
geen klasseverlies onder-0,002, en correcte kandidaten/volgordebescherming.
Shuffled-spectrum negatieve controle via één vaste permutatie(seed6106)
van spectrum-inhoud tussen queries. Controle maakt geen identiteitshypothese:
het juiste spectrum moet beter zijn dan de verwisselde proef. Niet selecteren
op afwezige of gunstige klassen. Negatief betekent geen promotie of slot.

Dit is hergebruikt, gereconstrueerd C1/E5 DEV en geen productie-V39s-pariteit
of onafhankelijke bevestiging. Upstream exposurebeperkingen blijven gelden.
Raw-generator recall is onbekend. Geen winstconversie naar0,385/0,485.
RDKit2026.03.3, stereo verwijderen vóór tautomeercanonicalisatie.
Kandidaatsleutels blijven identiek; een afwijkende metricidentiteit wordt
niet hernoemd maar onbruikbaar verklaard. CPU node2 max4threads; geen GPU.
