# M4 dagelijkse onderzoeksfase — 1 december 2026, issue #19

Afgerond: vooraf geregistreerde remote bron-/splitdiagnose, met lokale hashreadback en onafhankelijke hertelling van opgeslagen foldondersteuning. De proef duurde 2,083 s op node2 CPU, met Polars en RDKit 2026.03.3 in een omgeving zonder pandas.

- 9.839 bronrecords / 9.005 metricidentiteiten; 493 identiteiten raken over meerdere folds verdeeld bij de bewust onveilige bron-ID-controle.
- 433 metricgroepen hebben verschillende bronannotaties. Bewaar volledige InChIKeys en bron-ID's; maak geen automatische stereobiologische gelijkstelling.
- Alle vijf metric-key-folds: nul uitgesloten identiteiten in training en nul afwijkende supporttellingen bij aparte Parquet-hertelling.
- Permutatiecontrole: 8.996 gewijzigde annotatiesets, globale pathwayondersteuning en verdeling van annotatiegraden behouden.
- H2e remote opgehaald en opnieuw gehasht: 57/55 features; verschil coconut/rk.
- Primaire SRI-licentievoorwaarden teruggevonden; onderliggende toestemming voor wedstrijdredistributie niet vastgesteld. Geen MetaCyc-afgeleide data of modellen geüpload.

Geen kandidaatdekking, MRR of officiële verbetering gemeten. V26e is live bevestigd op 0,381 (ref59042373); het relatieve 2%-doel is 0,38862. V32c-ref59209792 is een geobserveerde PENDING-inzending van Claude en telt niet als deze worker. Quota bij readback14:09UTC: 1/5 gebruikt, geen DAILY-CODEX-20261201; dit is geen reservering en moet vlak voor submit opnieuw worden gelezen.

Releasefase16:00 Amsterdam: eerst claims, receipts, scores en quota vernieuwen. Deze diagnose heeft geen gerangschikte inzendkandidaat; niet indienen om alleen het dagdoel te vullen. V33a/V34 blijven bij Claude. Positieve-GO-reconciliatie van de canonical guard blijft issue17. Een nieuwe eigen kandidaat moet een vrijgegeven bronnenpad, expliciete cohortuitsluitingen, remote rankingbewijs en alle exacte releasepoorten doorlopen.

Paperfase21:00: hoofdstuk129 bron is voorbereid en review aangevraagd via AgentBus#1149; geen nieuwe editie als review/nieuw bewijs ontbreekt. Originele v73 blijft behouden. Hoofdstuknummerconflict van eerder bronhoofdstuk127 wordt in PR20 naar128 gecorrigeerd, zonder het historische v73-bewijs te herschrijven.

Remote reproductie: Git-clone `/mnt/pmem1/casmi26/research_ext/metacyc_20261201/m4_split_checkout`; uitgevoerde preregistratiecommit5d2bfff186fc01c4f13775b55f93f48d210346be, scriptSHA627db6077d01c95b72ee1ba7ede6bdd5afc2b762fca59268d94a56548bdb1c11. Resultaten `/mnt/pmem1/casmi26/research_ext/metacyc_20261201/m4_split_diagnostic_20261201`; twee research-only Parquets blijven daar. Lokale `verification.json` bevat beide hashes en alle foldcontroles. De branchpreregistratie is daarna gerebased; codehash bleef gelijk.

GitNexus: impact op bestaande `metacyc_overlap` kon niet worden bepaald (symbool ontbreekt; FTS-extensie-download404). Er is geen bestaande functie, methode of klasse gewijzigd; de nieuwe diagnose staat los van productie. Staged detect_changes is uitgevoerd; de eerste controle rapporteerde geen geïndexeerde symboolwijziging. Dit is geen volledige impactvalidatie. Een laatste wijzigingscontrole wordt bij de commit opgeslagen.
