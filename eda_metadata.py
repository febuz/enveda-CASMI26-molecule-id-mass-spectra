"""Bounded, CPU-only metadata EDA. Exit this worker before model inference."""
from pathlib import Path
from collections import Counter
import argparse, gc, json, math, os, resource, sys, time

# Set before importing numeric/plotting libraries; this worker never sees GPUs.
os.environ['CUDA_VISIBLE_DEVICES']=''
os.environ['MPLBACKEND']='Agg'
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BINS=np.linspace(0,2000,81)
COLORS={'train':'#1d7885','test':'#e79940','ink':'#173248','muted':'#637b8a','grid':'#e8eef1'}

def release():
    gc.collect()
    pa.default_memory_pool().release_unused()

def summarize(path):
    start=time.monotonic();pf=pq.ParquetFile(path)
    counts={'ionization_mode':Counter(),'adduct':Counter()}
    histogram=np.zeros(len(BINS)-1,dtype=np.int64)
    result={'rows':pf.metadata.num_rows,'columns':len(pf.schema_arrow.names),'valid_precursors':0,
            'missing_precursors':0,'outside_plotted_range':0,'precursor_min':None,'precursor_max':None,'batches':0}
    selected=[x for x in ['precursor_mz','ionization_mode','adduct'] if x in pf.schema_arrow.names]
    assert 'precursor_mz' in selected
    try:
        for batch in pf.iter_batches(batch_size=4096,columns=selected,use_threads=False):
            masses=np.asarray(batch.column('precursor_mz').to_numpy(zero_copy_only=False),dtype=float)
            finite=masses[np.isfinite(masses)]
            result['valid_precursors']+=len(finite)
            result['missing_precursors']+=len(masses)-len(finite)
            if len(finite):
                lo,hi=float(finite.min()),float(finite.max())
                result['precursor_min']=lo if result['precursor_min'] is None else min(lo,result['precursor_min'])
                result['precursor_max']=hi if result['precursor_max'] is None else max(hi,result['precursor_max'])
                histogram+=np.histogram(finite,bins=BINS)[0]
                result['outside_plotted_range']+=int(((finite<BINS[0])|(finite>BINS[-1])).sum())
            for col,counter in counts.items():
                if col not in selected:continue
                counted=pc.value_counts(batch.column(col))
                for item in counted.to_pylist():
                    key=str(item['values']) if item['values'] is not None else 'Missing'
                    if key not in counter and len(counter)>=32:key='Other categories'
                    counter[key]+=int(item['counts'])
                del counted
            result['batches']+=1
            del finite,masses,batch
            release()
    finally:
        pf.close();del pf;release()
    result.update(histogram=histogram.tolist(),counts={k:dict(v) for k,v in counts.items()},seconds=time.monotonic()-start)
    return result

def style_axes(ax):
    ax.set_facecolor('white');ax.spines[['top','right','left']].set_visible(False)
    ax.spines['bottom'].set_color(COLORS['grid']);ax.grid(axis='y',color=COLORS['grid'],linewidth=.8)
    ax.set_axisbelow(True);ax.tick_params(colors=COLORS['muted'],labelsize=9,length=0)

def mass_plot(summary,out):
    fig,ax=plt.subplots(figsize=(10.4,3.5),layout='constrained')
    try:
        for name in ['train','test']:
            if name not in summary:continue
            r=summary[name];fraction=np.asarray(r['histogram'],float)/max(r['valid_precursors'],1)*100
            ax.stairs(fraction,BINS,label=name.title(),color=COLORS[name],linewidth=1.8,fill=True,alpha=.18)
            ax.stairs(fraction,BINS,color=COLORS[name],linewidth=1.8)
            del fraction
        style_axes(ax);ax.set_xlim(0,2000);ax.set_xlabel('Precursor m/z',color=COLORS['muted'])
        ax.set_ylabel('Spectra per bin (%)',color=COLORS['muted'])
        ax.set_title('Precursor mass: training versus current test',loc='left',color=COLORS['ink'],weight='bold',pad=14)
        ax.legend(frameon=False);fig.savefig(out/'01_precursor_distribution.png',dpi=150,facecolor='white')
    finally:
        plt.close(fig);del ax,fig;release()

def category_plot(summary,out):
    fig,axes=plt.subplots(1,2,figsize=(10.4,3.9),layout='constrained')
    try:
        for ax,column,title in zip(axes,['ionization_mode','adduct'],['Ionisation mode','Most frequent adducts']):
            total=Counter()
            for r in summary.values():total.update(r['counts'][column])
            labels=[key for key,_ in total.most_common(6)];y=np.arange(len(labels))
            for i,name in enumerate(['train','test']):
                if name not in summary:continue
                r=summary[name];values=[100*r['counts'][column].get(key,0)/max(r['rows'],1) for key in labels]
                ax.barh(y+(i-.5)*.32,values,height=.30,color=COLORS[name],label=name.title(),alpha=.9)
                del values
            ax.set_yticks(y,labels);ax.invert_yaxis();style_axes(ax);ax.grid(axis='x',color=COLORS['grid'])
            ax.set_xlabel('Share of spectra (%)',color=COLORS['muted'])
            ax.set_title(title,loc='left',color=COLORS['ink'],weight='bold',pad=14)
            ax.legend(frameon=False,fontsize=8)
        fig.savefig(out/'02_ionisation_and_adducts.png',dpi=150,facecolor='white')
    finally:
        plt.close(fig);del axes,fig;release()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--train',type=Path);ap.add_argument('--test',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    started=time.monotonic()
    summary={}
    for name,path in [('train',a.train),('test',a.test)]:
        if path is not None:summary[name]=summarize(path)
    mass_plot(summary,a.out);category_plot(summary,a.out)
    assert plt.get_fignums()==[] and 'torch' not in sys.modules and 'cupy' not in sys.modules
    report={'status':'passed','source_scope':'Only precursor_mz, ionization_mode and adduct metadata. No SMILES, formula, identity or test labels.',
            'rows':{k:v['rows'] for k,v in summary.items()},'summary':summary,'histogram_edges':BINS.tolist(),
            'batch_size':4096,'category_limit_per_field':32,'seconds':time.monotonic()-started,
            'peak_worker_rss_bytes':int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*1024,
            'arrow_live_bytes_after_cleanup':pa.total_allocated_bytes(),'open_figures_after_cleanup':len(plt.get_fignums()),
            'gpu_visible_devices':os.environ.get('CUDA_VISIBLE_DEVICES'),'torch_imported':False,'cupy_imported':False,
            'dataframe_created':False,'full_dataset_loaded':False,
            'reclamation':'Worker exits before inference; operating system releases its entire heap and file mappings.',
            'output_image_bytes':sum(p.stat().st_size for p in a.out.glob('*.png'))}
    (a.out/'eda_report.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in report.items() if k!='summary'},indent=2),flush=True)

if __name__=='__main__':main()
