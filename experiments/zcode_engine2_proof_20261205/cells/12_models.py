# Laad de getrainde modellen (alleen gewichten, op de CPU) en controleer dat ze bij deze data horen.
import torch
torch.set_num_threads(os.cpu_count() or 4)
def load_model(name, folder):
    if folder is None:
        return None
    path = folder/(name + '.pt')
    saved = torch.load(path, map_location='cpu', weights_only=True)
    assert saved['architecture']['nbits'] == data['n_bits'], 'het model hoort niet bij deze vingerafdrukbits'
    assert saved['fp_bits_sha256'] == own_sha(data['root']/'fp_bits.npy'), 'het model hoort niet bij dit bitmasker'
    model = FPNet(saved['architecture']['nbits'], d=saved['architecture']['d'], layers=saved['architecture']['layers'], heads=saved['architecture']['heads'])
    model.load_state_dict(saved['state_dict']); model.eval()
    report = folder/(name + '_training.json')
    print(f"{name}: stap {saved['optimizer_step']}, dev-BCE van dit checkpoint {saved['dev_bce']:.4f}, sha256 {own_sha(path)[:16]}")
    if report.is_file():
        info = json.loads(report.read_text())
        print(f"   getraind: {info['steps']} stappen in {info['seconds']:.0f} s, beste stap {info['selected_step']}, begin-BCE {info['initial_dev_bce']:.4f}, overgeslagen stappen {info.get('overflowed_steps_skipped', 0)}")
    else:
        print('   geen trainingsrapport naast het checkpoint: de fase is niet afgerond, dus dit is een tussenstand')
    return model
MODELS = {name: load_model(name, folder) for name, folder in MODEL_DIRS.items()}
print('Beschikbaar:', [k for k, v in MODELS.items() if v is not None] or 'geen: stap B wordt overgeslagen')