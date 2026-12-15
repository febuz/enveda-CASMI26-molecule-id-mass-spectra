# Preregistratie: kruistoets onze eindinzendingen tegen tanakaai24's lokale set

Vastgelegd 2026-12-15T15:00Z, **vóór** enige run. Wijzigingen na dit moment worden als
addendum met tijdstempel toegevoegd, niet in deze tekst.

## Vraag
Rangschikt tanakaai24's lokale set (schone subset) onze eigen eindinzendingen in dezelfde
volgorde als de privé-uitslag? Zij vonden Spearman +0,962 over 16 eigen varianten.

## Ontwerp
- **Set:** 680 moleculen (1.119 spectra) uit hun 790. Verwijderd: 108 moleculen die in
  onze `extlib-v3` zitten (lek) en 2 moleculen zonder enig spectrum met een adduct dat in
  de wedstrijdtest voorkomt (13 spectra, adducten `[M-H2O+H]+` en `[M-H2O-H]-`).
- **Geen instrumentwijziging.** Hun set bevat geen timsTOF (Orbitrap, QFT, ZenoTOF, QTOF);
  de labels blijven staan. Dit is dus een cross-instrumenttoets en onze timsTOF-specifieke
  onderdelen kunnen ondergewicht krijgen. Dat is een beperking, geen te herstellen fout.
- **Varianten (7, privé-score uit Kaggle):** dj_slag v3 0,331 · v4-wissel 0,339 ·
  v5 SAFE 0,332 · v5 RiskOn v2 0,340 · CAS9-2,5M JEV PyCaret 0,329 · V39cz-Volledig 0,318 ·
  TB531 (externe reproductie, publiek 0,531) 0,364.
- **Notebooks ongewijzigd** behalve de testinvoer (`TEST` en `sample_submission` naar de
  nieuwe dataset). Hash van origineel en gepatcht notebook worden vastgelegd. Draait als
  privé-notebook; **er wordt niets ingediend.**
- **Score:** MRR@25 op InChIKey14 met hun canonicalisatie (stereo gestript, tautomeer),
  met de scorecode uit hun notebook (Apache 2.0), op node2.

## Hypothese en beslisregel
- H1: Spearman(lokaal, privé) ≥ 0,786 (kritieke waarde n=7, tweezijdig α=0,05).
- ρ tussen 0 en 0,786: **niet onderscheidbaar van toeval** bij n=7; zo gerapporteerd.
- ρ ≤ 0: hun set voorspelt onze privé-volgorde niet.
- Met n=7 kan niets sterker dan dit worden beweerd. Hun n=16 geeft meer vermogen.

## Verwachting (vooraf)
Positief, maar zwakker dan hun +0,962, omdat onze varianten onderling dicht bij elkaar
liggen (0,318–0,340 op zes van de zeven) en het instrument afwijkt. Ik zet geen sterke
prior op ρ ≥ 0,786.

## Regels voor uitval
- Een variant die in een tijdbudget-terugval raakt (de pijplijn schakelt dan naar oudere
  modellen) of crasht, wordt **gemarkeerd en niet stilzwijgend meegeteld**.
- Alle runs worden gerapporteerd, ook mislukte, met reden.
- Geen selectie van varianten na het zien van uitkomsten.
