Exacte kernellogs en complete Colab-guardbundel
==============================================

De canonieke submitroute geeft owner/kernel/version door aan kernel_log,
maar main899301f verwachtte daar slechts twee slashdelen. De fix gebruikt
de officiële SDK-parser en zet expliciet request.version_label op vN.
Vijf remoteCPU-regressies met de echte SDK-requesttypes slagen, ook met de
Colab-gepinde kaggle2.2.5. Er is geen stil terugvallen naar latest.

Read-only liveverificatie leverde verschillende complete V39aa1/2 logs op:
11872/11875tekens, SHA256c78fd489.../4c221ec0.... Dezelfde readback zag
V39ac1/2 nog RUNNING met lege logs; dat is geen uitvoerings- of kwaliteits-GO.
Geen submission-API is aangeroepen.

De bestaande Colab-verpakking had bovendien nog de oude submit_own-hash,
geen v39a_recipe_guard.py in MODULES en geen contract/evidence-JSONs in de
bundel. Daardoor zou de VM de nieuwe familiecontrole weigeren of niet kunnen
importeren/lezen. De verpakking bindt nu alle zes modules aan volledige
SHA256s en neemt uitsluitend de gehashte, binnen de gekozen kandidaatmap
gelegen contractreferenties mee. Gekozen build, notebook en bewijsfiles
komen uit dezelfde map; een los nieuwer bestand uit een andere worktree kan
ze niet mengen. Gewijzigde of ontsnappende bewijsbestanden worden geweigerd.

Acht remoteCPU-bundelcontroles PASS; geen VM gestart, geen credentials gelezen,
geen netwerk/GPU. De canonicaliteit/uitvoeringsroute heeft GitNexus-risicoHIGH;
de scope is vooraf gemeld. De bestaande TrackB-profieluitzonderingen, tokens,
allowlistkeuze en VM-opstartprocedure zijn niet aangepast.

Deze tests betreffen software-uitvoering. Zij bewijzen geen nieuwe modelscore
of recht op een live-inzending. local_sync_status.json legt read-only vast
welke LIVE-modulebytes nog afwijken van de gereviewde doelbundel; de eerdere
rolafspraak dat de eigenaar de hoofdcheckout synct blijft zichtbaar.
