# Dagelijkse CASMI26 ontwikkeling en bewijsvoering

Opdracht eigenaar, 1 december 2026: “ontwikkel verder en kom elke dag tot nieuwe submissies, blijf ook de paper updaten met de nieuwe vondsten en bewijzen”. Daarna expliciet aangevuld met het herstellen van de eerdere BIO5-, AlphaFold- en MetaCyc-onderzoekslijn.

De cyclus draait dagelijks tot de via de Kaggle-API gecontroleerde deadline: 14 december 2026 23:59 UTC. Tijdzone van het dagritme: Europe/Amsterdam.

| Lokale tijd | Werk |
|---|---|
| 07:00 | Onderzoek, bestaande claims reconciliëren, nieuwe hypothese vastleggen en remote experiment uitvoeren. |
| 16:00 | Nieuwe gecontroleerde inzending nastreven; review/uitvoerstatus met beperkte retries opvolgen. |
| 21:00 | Officiële receipts en nieuwe bewijzen verwerken in paper en versieadministratie. |

Een gemist tijdstip wordt bij de eerstvolgende controle ingehaald. Maximaal één nieuwe officiële inzending per UTC-dag door deze worker; de gezamenlijke quota en bestaande claims hebben voorrang. Een ontbrekende, afgewezen of niet-beoordeelde kandidaat leidt tot een eerlijk blokkadeverslag, niet tot een verzonnen receipt. Nieuwe diagnostics zijn vooraf herkenbaar en vervangen geen onbewezen promotie.

De scheduler gebruikt een eigen clone op de Mac met de normale workspace-write sandbox en netwerktoegang voor Git/SSH/Kaggle. De gebruikers-CLI op node2 schakelt de sandbox in zijn wrapper uit; die wrapper wordt niet gebruikt. De beperkte shelluitvoering op de Mac is getest. Model- en dataproeven blijven remote. Een aparte caffeinate-child houdt de Mac tijdens de dagelijkse cyclus wakker; bij uitschakelen of stroomverlies kan er geen nieuwe aansturing plaatsvinden.

De controller voorkomt overlappende fasen met een lock, begrenst de agenttijd en API-opvragingen en controleert opgegeven inzendingsreferenties opnieuw via de geauthenticeerde Kaggle-API. PENDING blijft PENDING. Het model krijgt geen vaste modeloverride; de ingestelde Codex-standaard blijft gelden. Stoppen van de scheduler beëindigt zijn eigen actieve Codex-procesgroep.

## Bedieningspunten

- Eigen clone: `/Users/develuse/Kaggle/CASMI/CASMI2026_daily`.
- Config en lokale statussen: `/Users/develuse/.local/state/casmi26-daily/`.
- LaunchAgent: `eu.ehmac.casmi26.daily-research`.
- Per dag en fase: `started.json`, `agent.jsonl`, `result.json` en een onafhankelijk gecontroleerde status.
- Bronwerk en claims: GitHub-issue #19 en AgentBus, met behoud van de bestaande builder/reviewer-scheiding.
- `controller.py --config <config.json> plan` controleert de eerstvolgende fase zonder een agent te starten.

De procedure gebruikt de gedeelde node2-releasecontrole; zij maakt geen tweede lokale indienlock die andere indieners omzeilt. Lees issue #17 voor het verschil tussen de historische main-kopie en de productieguard. De actuele main-afspraak over outputverschilgrenzen blijft geldig: geen inzending wanneer de uitkomst al vrijwel vastligt door een eerder gescoorde uitvoer.

## Herstelde technische prioriteit

1. MetaCyc/Figshare-archief ophalen en verifiëren op node2, met bron- en licentievelden.
2. De echte E_bal/E_spec-lijsten ophalen en overlap vastleggen: 57/55, verschil `coconut` en `rk`.
3. Molfiles koppelen met volledige chemische identiteit én de officiële metricidentiteit, zonder auteurscode of pandas uit te voeren.
4. Pas na broncontrole en fold-veilige featureconstructie een aparte M4-ablatie op de huidige referentie. Historische V17/V22-claims worden niet stilzwijgend als actuele modelstatus gebruikt.
5. Nieuwe AlphaFold/orthologie/pathway-hypothesen krijgen eigen bewijslabels, negatieve controles en afzonderlijke modulemetingen. De claim “39,9 miljoen relaties” wordt gecorrigeerd naar mogelijke compound-pathwayparen.
