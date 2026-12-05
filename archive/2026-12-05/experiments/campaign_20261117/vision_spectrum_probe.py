"""Bounded offline T4 vision-vs-text ablation on reused DEVELOPMENT spectra.

No fresh confirmation input, hidden labels, training or automatic promotion.
"""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,re,sys,time,traceback,inspect
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from PIL import Image,ImageDraw,ImageFont
from transformers import AutoProcessor,Qwen3VLForConditionalGeneration
from polars_catalogue_inference import official_key,digest


def render(row,path):
    mz=np.asarray(row['ms2_mzs'],float);v=np.asarray(row['ms2_normalized_intensities'],float)
    keep=np.isfinite(mz)&np.isfinite(v)&(mz>0)&(v>0)&(np.abs(mz-float(row['precursor_mz']))>1)
    mz=mz[keep];v=v[keep];assert len(v)
    ids=np.argsort(-v,kind='stable')[:64];mz=mz[ids];v=v[ids];v=v/max(float(v.max()),1e-12)
    image=Image.new('RGB',(800,480),'white');draw=ImageDraw.Draw(image)
    try:font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16)
    except OSError:font=ImageFont.load_default()
    left,right,top,bottom=65,775,65,410;xmax=max(float(row['precursor_mz']),float(mz.max()))*1.03
    draw.text((65,12),f"Measured MS/MS | precursor {row['precursor_mz']:.5f} | {row['adduct']}",fill='black',font=font)
    draw.line((left,top,left,bottom,right,bottom),fill='black',width=2)
    for tick in np.linspace(0,xmax,6):
        x=left+(right-left)*tick/xmax;draw.line((x,bottom,x,bottom+5),fill='black')
        draw.text((x-15,bottom+9),f'{tick:.0f}',fill='black',font=font)
    for i,(mass,intensity) in enumerate(zip(mz,v)):
        x=left+(right-left)*mass/xmax;y=bottom-(bottom-top)*intensity
        draw.line((x,bottom,x,y),fill='#164e87',width=2)
        if i<5:draw.text((max(left,min(right-70,x-25)),max(top-22,y-22)),f'{mass:.2f}',fill='black',font=font)
    draw.text((360,452),'Fragment m/z',fill='black',font=font)
    image.save(path)
    return image,[(float(m),float(i)) for m,i in zip(mz[:20],v[:20])],float(mz[0])


def parse_response(text,count):
    try:
        start=text.index('{');obj,_=json.JSONDecoder().raw_decode(text[start:])
        order=obj.get('order',[]);order=[str(x).strip().upper() for x in order]
        expected=[chr(65+i) for i in range(count)]
        valid=len(order)==count and set(order)==set(expected)
        peak=float(obj['base_peak_mz']) if 'base_peak_mz' in obj else None
        return order if valid else None,peak
    except (ValueError,TypeError,KeyError):return None,None


def main():
    p=argparse.ArgumentParser()
    for name in ['model','benchmark','predictions','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--model-ref',default='qwen-lm/qwen-3-vl/transformers/2b-instruct/1')
    a=p.parse_args();a.out.mkdir(exist_ok=True);(a.out/'spectrum_images').mkdir(exist_ok=True);started=time.monotonic()
    plan={'model':a.model_ref,'samples':32,'candidate_rerank':5,
        'data':'Reused external development, not fresh confirmation','selection':'32 lowest SHA256(seed+ID), no label filtering',
        'comparison':'Next-token likelihood of candidate letters, with/without image; average two shared randomized display permutations',
        'output':'Restricted candidate-letter probabilities; no generated text or JSON parser required',
        'promotion':False,'query_truth_formula_in_prompt':False,'answer_images_in_prompt':False,
        'pretraining_limit':'Generic foundation pretraining exposure to public spectra/structures unknown.'}
    (a.out/'vision_probe_plan.json').write_text(json.dumps(plan,indent=2))
    report={'status':'running','production_promoted':False,'colab_tested':False,'official_score':None}
    model=processor=None
    try:
        assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0)
        torch.set_num_threads(2);torch.manual_seed(20261118)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        predictions=pl.read_csv(a.predictions);queries=pl.read_parquet(a.benchmark/'external_measured_queries.parquet')
        ids=sorted(predictions['molecule_id'].to_list(),key=lambda s:hashlib.sha256(('vision20261118'+s).encode()).digest())[:32]
        baseline=dict(predictions.iter_rows());fixtures=[]
        for mid in ids:
            rows=queries.filter(pl.col('molecule_id')==mid).to_dicts()
            row=max(rows,key=lambda r:len(r['ms2_mzs']))
            image,peaks,base_peak=render(row,a.out/'spectrum_images'/(mid+'.png'))
            candidates=baseline[mid].split(';')[:5]
            prompt=('Which candidate SMILES best explains the measured mass spectrum? '
                'Use molecular fragmentation compatibility. Reply with exactly one candidate letter.\n'
                +f"Precursor m/z: {row['precursor_mz']:.6f}; adduct: {row['adduct']}.\n"
                +'Top measured fragment m/z and relative intensity: '+json.dumps(peaks)+'\nCandidates:\n')
            fixtures.append({'molecule_id':mid,'image_path':str(a.out/'spectrum_images'/(mid+'.png')),
                'prompt_prefix':prompt,'candidates':candidates,'base_peak':base_peak});image.close()
        # Frozen fixtures contain no query answers. Only input observations and
        # existing baseline candidates are exposed to the model.
        (a.out/'label_blind_fixtures.json').write_text(json.dumps(fixtures,indent=2))
        hashes=[{'file':str(path.relative_to(a.model)),'sha256':digest(path),'bytes':path.stat().st_size}
            for path in sorted(a.model.rglob('*')) if path.is_file() and path.suffix in ['.safetensors','.json']]
        (a.out/'model_manifest.json').write_text(json.dumps({'source':a.model_ref,'files':hashes},indent=2))
        processor=AutoProcessor.from_pretrained(a.model,local_files_only=True,trust_remote_code=False,use_fast=False,
            min_pixels=64*32*32,max_pixels=256*32*32)
        model=Qwen3VLForConditionalGeneration.from_pretrained(a.model,local_files_only=True,trust_remote_code=False,
            torch_dtype=torch.float16,attn_implementation='sdpa').to('cuda:0').eval()
        torch.cuda.reset_peak_memory_stats();outputs=[]
        letters=[chr(65+i) for i in range(5)]
        encoded=[processor.tokenizer.encode(letter,add_special_tokens=False) for letter in letters]
        assert all(len(ids)==1 for ids in encoded),'Candidate letters must each be exactly one token'
        label_tokens=torch.tensor([ids[0] for ids in encoded],device='cuda:0')
        def likelihood(fixture,vision,permutation):
            seed=int(hashlib.sha256((fixture['molecule_id']+str(permutation)).encode()).hexdigest()[:8],16)
            perm=np.random.default_rng(seed).permutation(len(fixture['candidates']))
            mapping={chr(65+i):fixture['candidates'][int(j)] for i,j in enumerate(perm)}
            prompt=fixture['prompt_prefix']+'\n'.join(k+': '+s for k,s in mapping.items())+'\nAnswer:'
            image=Image.open(fixture['image_path']).convert('RGB') if vision else None
            content=([{'type':'image','image':image}] if vision else [])+[{'type':'text','text':prompt}]
            text=processor.apply_chat_template([{'role':'user','content':content}],tokenize=False,add_generation_prompt=True)
            inputs=processor(text=[text],images=[image] if vision else None,return_tensors='pt').to('cuda:0')
            assert ('pixel_values' in inputs)==vision
            input_tokens=inputs['input_ids'].shape[-1];tick=time.monotonic()
            kwargs={'use_cache':False}
            if 'logits_to_keep' in inspect.signature(model.forward).parameters:kwargs['logits_to_keep']=1
            with torch.inference_mode():output=model(**inputs,**kwargs)
            logits=output.logits[0,-1,label_tokens[:len(mapping)]].float();assert torch.isfinite(logits).all()
            probs=torch.softmax(logits,0).cpu().numpy();assert abs(float(probs.sum())-1)<1e-5
            value={'candidate_probabilities':{mapping[letter]:float(v) for letter,v in zip(mapping,probs)},
                'seconds':time.monotonic()-tick,'input_tokens':int(input_tokens),'vision_tensor_present':vision}
            del inputs,output,logits,probs
            if image is not None:image.close()
            gc.collect();torch.cuda.empty_cache();return value
        for n,fixture in enumerate(fixtures):
            mid=fixture['molecule_id'];row={'molecule_id':mid}
            modes=['text','vision'] if n%2==0 else ['vision','text']
            for mode in modes:
                probes=[likelihood(fixture,mode=='vision',i) for i in range(2)]
                original=baseline[mid].split(';')
                scores={s:float(np.mean([value['candidate_probabilities'][s] for value in probes])) for s in fixture['candidates']}
                order=sorted(fixture['candidates'],key=lambda s:-scores[s]);guesses=order+original[5:]
                row[mode]={'prediction':';'.join(guesses),'valid_order':True,'candidate_probabilities':scores,
                    'display_permutations':probes,'vision_tensor_present':mode=='vision'}
            outputs.append(row);(a.out/'raw_predictions.json').write_text(json.dumps(outputs,indent=2))
            print(json.dumps({'completed_pairs':n+1,'total':len(fixtures),'seconds':time.monotonic()-started}),flush=True)
        repeated=likelihood(fixtures[0],True,0)
        first=outputs[0]['vision']['display_permutations'][0]['candidate_probabilities']
        repeat_error=max(abs(v-repeated['candidate_probabilities'][s]) for s,v in first.items());assert repeat_error<1e-4
        del label_tokens
        # Open development truth only after all prompts and predictions exist.
        truth=dict(pl.read_parquet(a.benchmark/'external_labels.parquet').select('molecule_id','truth_key').iter_rows())
        rows=[]
        def rr(prediction,target):
            keys=[official_key(s) for s in prediction.split(';')]
            return 1/(keys.index(target)+1) if target in keys else 0.
        for row in outputs:
            mid=row['molecule_id'];rows.append({'molecule_id':mid,'baseline_rr':rr(baseline[mid],truth[mid]),
                'text_rr':rr(row['text']['prediction'],truth[mid]),'vision_rr':rr(row['vision']['prediction'],truth[mid])})
        values=pl.DataFrame(rows);values.write_csv(a.out/'vision_development_per_identity.csv')
        delta=values['vision_rr'].to_numpy()-values['text_rr'].to_numpy();rng=np.random.default_rng(20261118)
        bootstrap=rng.integers(len(delta),size=(4000,len(delta)))
        def metrics(v):return {'mrr25':float(v.mean()),'top1':float((v==1).mean()),'molecules':len(v)}
        report.update(status='passed_offline_t4_vision_ablation',gpu=torch.cuda.get_device_name(0),dtype='float16',
            model_parameters=sum(p.numel() for p in model.parameters()),metrics={k:metrics(values[k+'_rr'].to_numpy()) for k in ['baseline','text','vision']},
            vision_minus_text_mrr=float(delta.mean()),paired_identity_delta_ci95=np.quantile(delta[bootstrap].mean(1),[.025,.975]).tolist(),
            valid_orders={k:sum(r[k]['valid_order'] for r in outputs) for k in ['text','vision']},
            repeat_max_probability_error=repeat_error,torch_peak_allocated_bytes=torch.cuda.max_memory_allocated(),
            seconds=time.monotonic()-started,pandas_imported='pandas' in sys.modules,
            query_labels_read_after_predictions=True,fresh_confirmation_accessed=False,hidden_test_accessed=False,
            probability_note='Probabilities are normalized over five letters, not calibrated whole-catalogue correctness probabilities.',
            limit='32 reused development identities; exploratory, not a powered holdout or official score; no automatic model promotion.')
        assert not report['pandas_imported']
    except Exception as error:
        report.update(status='failed',error_type=type(error).__name__,error=str(error)[-1500:],traceback=traceback.format_exc()[-5000:]);raise
    finally:
        del model,processor;gc.collect()
        if torch.cuda.is_available():torch.cuda.empty_cache();report['allocated_after_cleanup']=torch.cuda.memory_allocated()
        (a.out/'vision_probe_report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
