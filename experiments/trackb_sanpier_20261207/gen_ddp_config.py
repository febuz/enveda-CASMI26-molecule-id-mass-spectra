"""Rebuild the config.json that tb_train_ddp.py writes at the END of a run, from the same inputs (Claude 07-12).
Lets a fine-tune start its holdout stage before the base arm has finished its refit.
Usage: gen_ddp_config.py OUT_DIR OVR_JSON WORLD_SIZE   (prints the config JSON)"""
import json, sys
from pathlib import Path
TB = Path('/media/knight2/claude-data/knight1/trackb_20261207'); BASE = TB / 's2_adv'
out, ovr_env, W = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
OVR = dict(width=384, layers=6, heads=6, embedding=256, lr=3e-4, epochs=60, steps_per_epoch=500, batch_size=192)   # tb_train_ddp.py l.31
OVR.update(json.loads(ovr_env))
cfg = json.loads((TB / 'kit_dl' / 'casmi_spectrum_model_v1' / 'config.json').read_text())
cfg.update(n_adduct_ids=19)
cfg.update(OVR, work=str(BASE / 'work'), output=str(out), trackb_variant='L_ddp_adv', world_size=W, global_batch=OVR['batch_size'] * W)
print(json.dumps(cfg, indent=2))
