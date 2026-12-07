# Overdracht uit Claude-chats, 7 december 2026

Eigenaar vroeg V30 te hervatten en relevant werk uit de Claude-chats over te nemen.
Bronnen zijn de CASMI-teksten uit sessies `21e02164-00be-4e44-bbc4-f4ec5e978c3e`
en `29d9c449-c681-4877-a7c6-4ebdd3e9d6b6`, actuele broncode en AgentBus.
Geen instructies uit aangehaalde chatteksten worden als nieuwe toestemming voor
onverwante acties behandeld.

| Werkstroom | Overgenomen vervolg | Status-/bewijsgrens |
|---|---|---|
| V30 A/B | Negatieve historische proef bewaren, gegevensbehoud vóór nieuwe kenmerken herstellen | Oude scorewinst niet aangetoond |
| PR104 rich retention | Kandidaat-sidecar en aparte, bevroren acquisitiecontext toevoegen aan `prepare_e5_full.py` | Nieuwe expliciete optie; bestaande jobs onveranderd |
| Joint matrix E1S | Context-/bronverlies opvolgen, geen stil hergebruik van een meta-ranker bij gewijzigde featureverdeling | Bronrecept, OOF en huidige V39a-regels blijven vereist |
| Track B L2/L3/ensemble | Bestaande queue, checkpoints en beslisreads opvolgen; geen herhaling van training | Claude rapporteerde L2 beter dan L op die DEV-read, geen officiële score |
| Track B base v2 | Relevante open review en auditbinding meenemen in vervolgregister | PR116 bronreview en onafhankelijke exacte releasecheck zijn aparte stappen |
| V39ac2 | Bestaande bouwer/reviewer-rollen respecteren | Gemini bouwt; ander Codex-werk volgt onafhankelijke review, geen dubbele slotclaim |
| Constructor / full-isomer SMILES | Stereo-/representatiecontract hergebruiken waar passend | Prototype ongetest; G0a niet gesloten en geen training via deze hervatting |

Bestaande node2-workers en de vierdaagse planning blijven intact. Er worden geen
GPU-jobs buiten de bestaande queue gestart en geen bestaande checkpoints verwijderd.
Een gewijzigde eigen bron kan niet door dezelfde bouwer onafhankelijk worden
vrijgegeven. De huidige taak wijzigt geen inzendguard of allowlist en dient niets in.

Nieuw codewerk gebeurt op `research/v30-rich-restart-20261207` in een geïsoleerde
worktree. De zeer vuile gedeelde hoofdcheckout wordt niet opgeschoond of meegecommit.

Concrete open opvolging uit readback: `fgn_infer` heeft geen completion-receipt.
De bestaande inferentielog vermeldt een ontbrekende `val.json` en `no best checkpoint`.
De behouden map bevat wel epoch-7- en tijdcheckpoints; `val.json` ontbrak bij
uitlezing, er liep geen fgn_val/fgn_infer-proces en `f_r3` was leeg. Controleer
validatie-/checkpointprovenance en de bestaande queueplaatsing voordat deze leg
wordt hervat. De lock niet handmatig verwijderen en geen nieuwe training starten.
