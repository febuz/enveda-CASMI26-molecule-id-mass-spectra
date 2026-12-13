# ==== INSTELLINGEN (hier mag je wijzigen; voer daarna de cellen opnieuw uit) ====
SEED = 20261205       # vaste uitkomst bij dezelfde invoer
MASS_PPM = 10.0       # massavenster rond de afgeleide massa van de query
MASS_MIN_DA = 0.003   # het venster is minstens zo breed (in Da)
MAX_GROUPS = 3000     # hoeveel dev-groepen meedoen (identiteit x adduct x instrument x mode)
MAX_VIEWS = 4         # hooguit zoveel spectraweergaven per groep, zoals in de training
BATCH = 32            # hoeveel spectra tegelijk door het model (op de CPU)
BOOT = 2000           # herhalingen voor het 90 %-interval
N_DEBUG = 12          # aantal voorbeelden in debug_voorbeelden.json
print('Instellingen:', SEED, MASS_PPM, MASS_MIN_DA, MAX_GROUPS, MAX_VIEWS, BATCH, BOOT, N_DEBUG)