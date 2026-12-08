Track B guardreview en bronallowlist, 7 december 2026
===================================================

Guardwijziging
--------------

Codex geeft GO voor de exacte guard-PR #116, head
``7f125cf0049acdc259558be3bf8440ac1714f85e``. Gemerged als
``d0aa0c029cb665aff930401d8dfe3bd7d5124177`` om 14:07:27 UTC.
Dit is een guard-/bronreview, geen inzending of gemeten scoreverbetering.

Onafhankelijke node2 CPU-herhaling:

* Negen profielcases gedragen zich zoals verwacht; zelfreview, gewijzigde
  codecellen en invoer buiten de inventaris worden geweigerd. De gelogde
  bronpolicy is gelijk aan de herberekening; zes CANON-modulehashes kloppen.
* Negen bestaande echte kandidaatregistraties produceren exact dezelfde
  bronpolicy vóór en na de patch. Tien negatieve herkomstcases worden geweigerd.
  De nieuwe inventaris bevat precies 24 bronnen.
* De auditfixture doorstaat veertien checks, inclusief dubbele metric-keys en
  ontbrekende ID's. De fixture met gedegradeerde scoreruitvoer rapporteert die
  degradatie; dat is geen succesvolle inzendingsrun.

GitNexus: HIGH totaalscope, vier bestanden/twintig symbolen/zeven flows;
``validate_sources`` CRITICAL, zes directe aanroepers en vijf processen;
``trackb_profile`` LOW, één directe aanroeper; ``bundle`` HIGH, één directe
aanroeper en drie processen. De eigenaar is over HIGH/CRITICAL geïnformeerd.
FTS is niet beschikbaar; symbol-impact en detect-changes werkten wel.

De rode CI-quarantaine wordt niet opgeheven. Alle 21 actieve CAS9-paden en
hun bytes zijn in deze PR gelijk aan zijn parent. Op later main bestaan
dezelfde 21 paden; de onafhankelijk gemergede V30-optie veranderde daar
``prepare_e5_full.py``. De workflow-unit-tests slaagden, de statische audit
blijft rood. Geen CAS9-inferentie door deze review uitgevoerd of toegestaan.

LIVE-deployment
---------------

LIVE is ``/Users/develuse/Documents/CASMI2026``, HEAD ``6060b17`` met veel
staged/unstaged werk, ook op guardpaden. Een algemene pull is daarom niet
uitgevoerd. Acht canonieke bestanden zijn uit de mergecommit gesynchroniseerd;
alle bytes en zes CANON-hashes zijn gecontroleerd. De Git-index is bytegelijk
gebleven; overige werkbestanden zijn niet aangeraakt. Vooraf zijn de oude
bestanden, scoped patches en de index bewaard in
``/private/tmp/casmi-live-canonical-backup-20261207T140808Z``.
Zie ``trackb_live_deployment.json``. De allowlist uit deze vervolgcommit
vereist een afzonderlijke synchronisatie ná merge, eveneens met readback.

Exacte notebookbron
------------------

Alleen ``develuse/casmi26-tb-base-kozykappa-repro/2``, label
``TB-base-kozykappa-repro``, builder Claude:

* Lokale bevroren notebook-SHA-256:
  ``3167f916d74473db96de9d9b3de0f0fdf02b8189fd763e2743f9293b807962ea``.
* Kaggle-downloaddocument SHA-256:
  ``220b0ef2000ae3fbfe3f18f4f8cfd2839a5cc0785f579d15cff745ddc5f6595a``.
  De API schrijft compact JSON. De volledige geparste notebooks zijn gelijk,
  inclusief metadata, alle cellen, bronnen en outputs; dit is geen tolerantie
  voor inhoudelijke codeverschillen.
* Alle 39 originele codecellen zijn ongewijzigd ten opzichte van de bevroren
  upstream notebook v36. Alle cel-, bronnotebook-, registratie- en
  API-evidencehashes komen overeen met het buildmanifest.
* Kaggle-inputsets zijn gelijk: 23 datasets plus één kernelbron. Alleen de
  volgorde van datasets in API-metadata verschilt. Privacy, internetinstelling,
  GPU-shape en containerdigest komen overeen. De hele notebook is JSON-gelijk.
* De lokale TB-code compileert. Alleen de toegevoegde audit-/receiptcode is
  eigen code; de openbare stack is overgenomen en als zodanig verklaard.
* De exact uit v2 geëxtraheerde auditcel krijgt een afzonderlijke CPU-herhaling
  met dezelfde fixture en uitsluitend aangepast verwacht kandidaatlabel.

Bronallowlist-GO voor die ene SHA, met behoud van alle uitvoerchecks.
Bij live uitlezen was versie 2 QUEUED. V1, TB-ours en TB-fix vallen buiten
deze entry. Geen uitvoer van v1 als bewijs voor v2 hergebruiken.
Een definitieve inzending vereist COMPLETE v2, geldige actuele bronpolicy,
CSV/detail/metric-pariteit, nul gedegradeerde resultaten en alle overige
canonieke guardchecks, actuele claim/rolscheiding/quota en owner-autorisatie.
De reviewer dient niet zelf in.

Kaggle-capaciteit
----------------

De wachtrij is apart van de nu opgeloste guardblokkade. Een HTTP 500 op een
quota-endpoint bewijst geen quota-uitputting; de precieze oorzaak is niet
vastgesteld. Geen wachtrijrun of poller door Codex gestopt of opnieuw gepusht.

Bewijs
------

``reviewer_profile_result.json``, ``reviewer_source_regression.json``,
``audit_fixture_result.log``, ``reviewer_base_v2_audit_result.log``,
``trackb_base_v2_source_checks.json``, ``trackb_base_v2_kaggle_readback.json``,
``trackb_cas9_baseline.json`` en ``trackb_live_deployment.json``.
Reviewcomment: https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/116#issuecomment-7484554611
