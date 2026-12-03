# Symbolen en meeteenheden

Dezelfde notatie verbindt de probleemdefinitie, de operationele keten en de foutanalyse. Een symbool krijgt hieronder één betekenis; een lokale uitbreiding moet haar bereik expliciet vermelden. Het machineleesbare definitieregister en de code-ankers staan in hoofdstuk 128.

| Symbool | Definitie | Eenheid of bereik |
|---|---|---|
| $q$ | Query van één molecuul, met alle beschikbare spectra en meetcontext | Eén identiteit |
| $S_q$ | Verzameling spectra die bij query $q$ hoort | Meerdere acquisities mogelijk |
| $G$ en $G_q^\star$ | Kandidaatgraaf en juiste structuur voor $q$ | Chemische structuren |
| $\kappa(G)$ | Metricidentiteit na stereoverwijdering en tautomeercanonisatie | InChIKey14 onder RDKit 2026.03.3 |
| $C_K(q)$ | Na voorselectie overblijvende verzameling van maximaal $K$ kandidaten | Unieke metricidentiteiten |
| $r_q$ | Eerste rang van de juiste identiteit in de uiteindelijke lijst | Positief geheel getal; oneindig als niet gevonden |
| $u_q$ | Reciproke rang, $1/r_q$ bij $r_q\le25$, anders nul | Dimensieloos, 0 tot 1 |
| $n$ | Aantal geëvalueerde molecuulidentiteiten | Moleculen, niet spectra |
| $R_K$ | Fractie queries met de juiste identiteit in $C_K(q)$ | 0 tot 1 |
| $A_K$ | Gemiddelde $u_q$, conditioneel op aanwezigheid in $C_K(q)$ | 0 tot 1 |
| $L$ | MRR@25 op de benoemde populatie | $L=R_K A_K$ bij hetzelfde panel en dezelfde weging |
| $p_j(q)$ | Door het spectrum voorspelde kans voor fingerprintbit $j$ | Modeluitvoer, niet automatisch gekalibreerd |
| $b_j(G)$ | Berekende binaire fingerprintbit van kandidaat $G$ | 0 of 1 |
| $\pi_j$ | Bitfrequentie geschat op de toegestane trainingspopulatie | 0 tot 1, foldafhankelijk |
| $s_\theta(q,G)$ | Geleerde rangscore of compatibiliteit | Ordinaal; niet zonder kalibratie een kans |
| $f_\theta(S_q)$ en $g_\phi(G)$ | Spectrum- en molecuulembedding | Hier L2-genormaliseerde vectoren |
| $\Delta L$ | Gepaard scoreverschil van kandidaat tegenover referentie | MRR@25-punten |
| $I_{AB}$ | Interactie van twee toevoegingen: $L_{AB}-L_A-L_B+L_0$ | Dezelfde queries, referentie en metriek |
| $T$ en $M$ | Gemeten totale walltime en piekgeheugen | Seconden en bytes; meetgrenzen vermelden |
| $n_{\mathrm{pub}}$ | Aantal publiek gescoorde verborgen queries | Onbekend tenzij officieel vastgesteld |
| $\boldsymbol{\alpha}$ | Expliciet gekozen offline klassengewichten | Som 1; geen vastgestelde verborgen mix |
| $z_i$ | Gestandaardiseerde rangschikkerscore binnen een kandidatenlijst | Dimensieloos; geen kans |
| $\eta$ | Documentatie-/populatieprior van een kandidaat | Productiescorekenmerk; historisch ook $\pi$ genoemd |
| $\cos\theta(\mathbf{q},\mathbf{r})$ | Cosinusovereenkomst van genormaliseerde spectra | Dimensieloos; geen unieke structuuridentificatie |
| $I_k$ | Intensiteit van spectrumpiek $k$ | Eenheid en normalisatie volgens het spectrumcontract |

Een interval moet de resamplingeenheid vermelden. Bij een identiteitsbootstrap gaan alle spectra en klassen van een getrokken identiteit samen mee. Intervallen op hergebruikt ontwikkeldata beschrijven die steekproef; zij corrigeren niet vanzelf voor herhaalde modelselectie of voor een andere competitiepopulatie.

W_COMP en W_C2 zijn expliciet benoemde interne gewichtsensitiviteiten. Hun gewichten zijn geen vastgesteld aandeel van de verborgen wedstrijdgroepen. Waar een klasse niet is gemeten, wordt geen absolute totale competitiescore gereconstrueerd door de ontbrekende bijdrage stilzwijgend op nul te zetten.
