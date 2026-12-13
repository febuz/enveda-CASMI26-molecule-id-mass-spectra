"""GradScaler mechanics without a GPU (zcode, 05-12). The loss scale doubles every 2000 steps without overflow, so an fp16
overflow is a matter of time; the rule of the frozen train.py stops on the first one, the fixed rule skips it and halves the scale.
Usage: python check_scaler.py   (needs torch)"""
import json, torch

out = {}
model = torch.nn.Linear(4, 4); optimizer = torch.optim.SGD(model.parameters(), lr=.1)
scaler = torch.amp.GradScaler('cpu'); x = torch.ones(8, 4); seen = {}
for step in range(1, 20001):
    optimizer.zero_grad(); scaler.scale(model(x).square().mean()).backward(); scaler.step(optimizer); scaler.update()
    if step in (1, 2000, 4000, 18000, 18001, 20000):
        seen[step] = float(scaler.get_scale())
out['default_scale_at_step'] = seen
out['defaults'] = {'init_scale': 65536., 'growth_interval': 2000, 'growth_factor': 2.0, 'backoff_factor': .5}
out['largest_finite_gradient_per_element'] = {f'2^{16+k}': round(65504/2**(16+k), 5) for k in (8, 9, 10)}
assert seen[18000] == 2**25 and seen[20000] == 2**26


def run(rule, overflow_steps=(7, 8)):
    """Thirty steps; on the chosen steps a gradient turns infinite inside the backward pass, as an fp16 overflow does."""
    torch.manual_seed(0); m = torch.nn.Linear(4, 4); opt = torch.optim.AdamW(m.parameters(), lr=1e-3)
    sc = torch.amp.GradScaler('cpu', init_scale=1024.); x = torch.ones(8, 4); skipped = 0
    for step in range(1, 31):
        opt.zero_grad(set_to_none=True)
        with torch.autocast('cpu', dtype=torch.bfloat16):
            loss = m(x).square().mean()
        for q in m.parameters():
            hook = q.register_hook(lambda g: g*float('inf') if step in overflow_steps else g)
        sc.scale(loss).backward()
        for q in m.parameters():
            hook.remove()
        sc.unscale_(opt); norm = torch.nn.utils.clip_grad_norm_(m.parameters(), 1.)
        if rule == 'frozen' and not torch.isfinite(norm):
            return {'ended': 'raise', 'why': 'nonfinite gradient', 'step': step}
        skipped += not torch.isfinite(norm)
        before = m.weight.detach().clone(); sc.step(opt); sc.update()
        assert torch.equal(before, m.weight.detach()) == (step in overflow_steps), 'a step must change the weights exactly when it was not skipped'
    return {'ended': 'finished', 'steps': 30, 'skipped': skipped, 'final_scale': float(sc.get_scale()), 'final_loss': round(float(loss.detach()), 6)}


out['frozen_rule'] = run('frozen'); out['fixed_rule'] = run('fixed')
assert out['frozen_rule'] == {'ended': 'raise', 'why': 'nonfinite gradient', 'step': 7}
assert out['fixed_rule']['ended'] == 'finished' and out['fixed_rule']['skipped'] == 2 and out['fixed_rule']['final_scale'] == 256.
out['torch'] = torch.__version__
print(json.dumps(out, indent=1))
