V39aa regressieonderzoek na officiële uitslag
============================================
Aanleiding: eigenaar vraagt waarom V39aa0.369 vs V39s0.385 daalt en wil een
verbetering. Officiële ref59461242 COMPLETE live gecontroleerd07-12.
Dit is expliciet post-mortem, geen retrospectieve preregistratie of verse CV.

Vragen vóór nieuwe counterfactual-uitkomsten:
1. Is de echt beschermde baseline dezelfde score als V39s, of de M1-only proxy?
2. Verandert de gemeten winst bij gebruik van volle BIO5 op exact dezelfde
   FRESHDEV-pool? Kan een incumbent-behoudende order zo werkelijk iets oplossen?
3. Welke validatieclaims waren gebaseerd op de train-copy voorbeeldtest en
   welke training/inferentie-panelpariteit bleef ongetoetst?
4. Zijn canonicalisatie/labels/dedup in de vergelijking consequent?

Rekenregels:
- alle300 bestaande FRESHDEV-mids, beide klassen, clean; geen CONFIRM/R3HOLD;
- dezelfde reeds gebouwde kandidaatpool en eerder opgeslagen E1S-scores/gate;
- nieuwe truthlabels/metric-dedup uit de V39ad-crosswalk, bron-SMILES behouden;
- geen nieuwe encoder/GPU of selectie van gewichten/policies op deze analyse;
- vergelijk E0proxy, gereconstrueerde volleBIO5-baseline, oudeE1Sgate en
  counterfactual dezelfdegate met bescherming van de volleBIO5-top1;
- laatste counterfactual is géén gekalibreerd nieuw gate-model: daarvoor is
  nieuwe TRAIN/OOF nodig. Het mag niet rechtstreeks worden ingediend;
- reconstrueer eerst M2/M3-correctie en controleer die numeriek tegen de
  gepubliceerde V39aa2 productie-dump; dit is uitsluitend implementatiebewijs,
  want de voorbeeldtest levert geen wetenschappelijk kwaliteitsbewijs;
- alle scores blijven hergebruiktDEV, gepaarde effecten perklasse met
  canonieke-identiteit-bootstrap; geen verborgen klasseverhouding verzinnen.

Verbeteringsrichting vóór de uitkomst: één gedeeld feature/baselinecontract,
werkelijke productiebaseline in trainingsfeatures en gate-targets, canonieke
splits/labels en brongebonden parity-evidence. Behoud V39s als actieve referentie.
Een gewijzigde kernelnaam, medianencontrole of 29releasechecks bewijst op
zichzelf geen betere molecuulidentificatie.
