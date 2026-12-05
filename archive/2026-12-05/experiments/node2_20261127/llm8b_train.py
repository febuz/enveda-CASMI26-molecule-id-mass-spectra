"""S8B: Qwen3-8B-Base (Apache-2.0, 8.19B parameters) + own LoRA (no peft) for spectrum -> SMILES (Claude, 28-11).
One GPU (A6000), bf16 base, LoRA r=32 on q/k/v/o/gate/up/down, non-reentrant gradient checkpointing, loss only on the
SMILES tokens, length-sorted micro-batches, time budget. A LoRA checkpoint every 45 minutes.
At the end, the pre-registered blind test on 300 blind timsTOF identities: 25 samples each (T=0.8, top-p 0.95). Measures:
valid SMILES, mass-consistent (neutral mass from precursor and adduct within 10 ppm), exact hit@1/5/25 on the stereo-free
InChIKey14, and the best Tanimoto (Morgan r2/2048). Gate: hit@25 >= 0.03 -> candidate source for a pipeline screen.
Usage: CUDA_VISIBLE_DEVICES=0 python3 llm8b_train.py --minutes 240 --max-examples 120000"""
from __future__ import annotations
import argparse, json, math, sys, time
from pathlib import Path
import numpy as np
import polars as pl
import torch
import torch.nn as nn
import torch.nn.functional as F
assert 'pandas' not in sys.modules
MODEL = Path('/mnt/pmem0/casmi26/data/llm/qwen3-8b-base'); D = Path('/mnt/pmem0/casmi26/runs/llm8b/data'); OUT = Path('/mnt/pmem0/casmi26/runs/llm8b/s8b_v1'); OUT.mkdir(parents=True, exist_ok=True)
TARGETS = ('q_proj', 'k_proj', 'v_proj', 'o_proj', 'gate_proj', 'up_proj', 'down_proj')
ADDUCT_DM = {'[M+H]+': 1.007276, '[M-H]-': -1.007276, '[M+Na]+': 22.989218, '[M+NH4]+': 18.033823, '[M+K]+': 38.963158, '[M+CH2O2-H]-': 44.998201, '[M+Cl]-': 34.969402, '[M+H-H2O]+': -17.003289}
T0 = time.monotonic()


def log(**k):
    line = json.dumps({'t': round(time.monotonic()-T0), **k}, default=float); print(line, flush=True); open(OUT/'train.log', 'a').write(line+'\n')


class LoRALinear(nn.Module):
    def __init__(self, base: nn.Linear, r=32, alpha=64, dropout=.05):
        super().__init__(); self.base = base; self.scale = alpha/r; self.drop = nn.Dropout(dropout)
        self.A = nn.Parameter(torch.empty(r, base.in_features, device=base.weight.device)); nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))
        self.B = nn.Parameter(torch.zeros(base.out_features, r, device=base.weight.device))

    def forward(self, x):
        return self.base(x)+(F.linear(F.linear(self.drop(x).float(), self.A), self.B)*self.scale).to(x.dtype)


def add_lora(model, r):
    n = 0
    for name, mod in list(model.named_modules()):
        for child in TARGETS:
            sub = getattr(mod, child, None)
            if isinstance(sub, nn.Linear):
                setattr(mod, child, LoRALinear(sub, r=r)); n += 1
    return n


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--minutes', type=float, default=240); ap.add_argument('--max-examples', type=int, default=120000)
    ap.add_argument('--r', type=int, default=32); ap.add_argument('--lr', type=float, default=2e-4); ap.add_argument('--mb', type=int, default=16); ap.add_argument('--accum', type=int, default=2)
    ap.add_argument('--max-len', type=int, default=320); ap.add_argument('--eval-only', action='store_true'); a = ap.parse_args()
    from transformers import AutoModelForCausalLM, AutoTokenizer
    dev = torch.device('cuda:0'); tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16, attn_implementation='sdpa').to(dev)
    for p in model.parameters():
        p.requires_grad = False
    n_lora = add_lora(model, a.r); model.config.use_cache = False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant': False})
    lora = [p for p in model.parameters() if p.requires_grad]; log(stage='model', lora_modules=n_lora, lora_params=sum(p.numel() for p in lora), gpu=torch.cuda.get_device_name(0))
    eos = tok.eos_token or '<|endoftext|>'
    if not a.eval_only:
        tr = pl.read_parquet(D/'train.parquet').sample(fraction=1.0, shuffle=True, seed=20261128).head(a.max_examples)
        P = tok(tr['prompt'].to_list(), add_special_tokens=False)['input_ids']; Tt = tok([t+eos for t in tr['target'].to_list()], add_special_tokens=False)['input_ids']
        ex = [(p+t, [-100]*len(p)+t) for p, t in zip(P, Tt) if len(p)+len(t) <= a.max_len]
        log(stage='data', examples=len(ex), mean_tokens=round(float(np.mean([len(x[0]) for x in ex])), 1))
        order = np.argsort([len(x[0]) for x in ex], kind='stable'); batches = [order[i:i+a.mb] for i in range(0, len(order), a.mb)]
        np.random.default_rng(7).shuffle(batches)
        opt = torch.optim.AdamW(lora, lr=a.lr, weight_decay=0.); total = math.ceil(len(batches)/a.accum); warm = 100; step = 0; seen_tok = 0; t_ck = time.monotonic(); model.train()
        for bi, b in enumerate(batches):
            L = max(len(ex[i][0]) for i in b); pad = tok.pad_token_id if tok.pad_token_id is not None else 0
            ids = torch.full((len(b), L), pad, dtype=torch.long); lab = torch.full((len(b), L), -100, dtype=torch.long); att = torch.zeros((len(b), L), dtype=torch.long)
            for k, i in enumerate(b):
                x, y = ex[i]; ids[k, :len(x)] = torch.tensor(x); lab[k, :len(y)] = torch.tensor(y); att[k, :len(x)] = 1
            ids, lab, att = ids.to(dev), lab.to(dev), att.to(dev)
            with torch.autocast('cuda', dtype=torch.bfloat16):
                logits = model(input_ids=ids, attention_mask=att).logits
            loss = F.cross_entropy(logits[:, :-1].float().reshape(-1, logits.shape[-1]), lab[:, 1:].reshape(-1), ignore_index=-100)/a.accum
            loss.backward(); seen_tok += int(att.sum())
            if (bi+1) % a.accum == 0:
                lr = a.lr*min(1., (step+1)/warm)*(0.1+0.9*0.5*(1+math.cos(math.pi*min(1., step/max(1, total)))))
                for g in opt.param_groups:
                    g['lr'] = lr
                torch.nn.utils.clip_grad_norm_(lora, 1.); opt.step(); opt.zero_grad(set_to_none=True); step += 1
                if step % 50 == 0:
                    el = time.monotonic()-T0; log(stage='step', step=step, of=total, loss=round(float(loss)*a.accum, 4), tok_per_s=round(seen_tok/el, 1), examples=(bi+1)*a.mb)
            if time.monotonic()-t_ck > 45*60:
                torch.save({k: v.detach().cpu() for k, v in model.state_dict().items() if k.endswith('.A') or k.endswith('.B')}, OUT/'lora.pt'); t_ck = time.monotonic(); log(stage='checkpoint', step=step)
            if (time.monotonic()-T0)/60 > a.minutes:
                break
        torch.save({k: v.detach().cpu() for k, v in model.state_dict().items() if k.endswith('.A') or k.endswith('.B')}, OUT/'lora.pt'); log(stage='trained', step=step, examples_seen=(bi+1)*a.mb)
    else:
        sd = torch.load(OUT/'lora.pt', map_location='cpu'); model.load_state_dict({**model.state_dict(), **sd}, strict=False)
    # blind generation test
    from rdkit import Chem, RDLogger, DataStructs
    from rdkit.Chem import rdFingerprintGenerator, Descriptors
    RDLogger.DisableLog('rdApp.*'); gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    ev = pl.read_parquet(D/'eval.parquet'); model.eval(); model.config.use_cache = True; tok.padding_side = 'left'; res = []
    def key(s):
        m = Chem.MolFromSmiles(s) if s else None
        if m is None:
            return None, None, None
        Chem.RemoveStereochemistry(m); return Chem.MolToInchiKey(m)[:14], Descriptors.ExactMolWt(m), gen.GetFingerprint(m)
    for i in range(0, ev.height, 4):
        rows = ev.slice(i, 4).to_dicts(); enc = tok([r['prompt'] for r in rows], return_tensors='pt', padding=True, add_special_tokens=False).to(dev)
        with torch.no_grad(), torch.autocast('cuda', dtype=torch.bfloat16):
            out = model.generate(**enc, do_sample=True, temperature=.8, top_p=.95, max_new_tokens=100, num_return_sequences=25, pad_token_id=tok.pad_token_id or tok.eos_token_id)
        txt = tok.batch_decode(out[:, enc['input_ids'].shape[1]:], skip_special_tokens=True)
        for k, r in enumerate(rows):
            tk, tm, tf = key(r['target'].strip()); neutral = r['precursor_mz']-ADDUCT_DM.get(r['adduct'], 1.007276)
            cands = [t.strip().split('\n')[0].split()[0] if t.strip() else '' for t in txt[k*25:(k+1)*25]]; ks = [key(c) for c in cands]
            valid = [x for x in ks if x[0]]; mass_ok = [x for x in valid if abs(x[1]-neutral)/neutral*1e6 <= 10]
            first = [x[0] for x in ks]; hit_rank = next((j+1 for j, kk in enumerate(first) if kk == r['inchikey14']), None)
            best_t = max([DataStructs.TanimotoSimilarity(tf, x[2]) for x in valid], default=0.)
            res.append({'iid': r['iid'], 'valid': len(valid)/25, 'mass_ok': len(mass_ok)/25, 'hit_rank': hit_rank, 'best_tanimoto': best_t, 'unique': len({x[0] for x in valid})})
        if i % 40 == 0:
            log(stage='eval', done=i+4, of=ev.height)
    R = pl.DataFrame(res, schema_overrides={'hit_rank': pl.Int64}, infer_schema_length=None); hr = R['hit_rank'].to_numpy()   # all-None leading rows broke schema inference (28-11 run)
    def hit(k):
        return float(np.mean([h is not None and h <= k for h in hr]))
    verdict = {'n': R.height, 'valid_mean': float(R['valid'].mean()), 'mass_ok_mean': float(R['mass_ok'].mean()), 'hit@1': hit(1), 'hit@5': hit(5), 'hit@25': hit(25),
               'best_tanimoto_median': float(R['best_tanimoto'].median()), 'unique_mean': float(R['unique'].mean()), 'gate_hit25_ge_0.03': hit(25) >= .03,
               'note': 'blind timsTOF identities; exact match on stereo-free InChIKey14; sampling T=0.8 top-p 0.95; no formula given'}
    R.write_parquet(OUT/'eval_per_query.parquet'); (OUT/'verdict.json').write_text(json.dumps(verdict, indent=1)); log(stage='verdict', **verdict)


if __name__ == '__main__':
    main()
