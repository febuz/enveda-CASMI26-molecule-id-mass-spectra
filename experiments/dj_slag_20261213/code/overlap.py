import polars as pl
K='/media/knight2/claude-data/knight1/'; R=K+'experimenten_20261213/dj_slag_20261213/'
ids=pl.read_parquet(K+'jevsim_20261212/dom3/ids.parquet',columns=['inchikey14','deel','skelet','ok'])
part=dict(zip(ids['inchikey14'].to_list(),ids['deel'].to_list()))
print('domein',ids.group_by('deel').len().sort('deel').to_dicts())
for n,t in (('U0',K+'testcases15k_20261212/U/U_labels.parquet'),('V',K+'testcases15k_20261212/V/V_labels.parquet'),('R3DEV',None)):
    mids=pl.read_parquet(R+f'frame250_{n}.parquet',columns=['molecule_id'])['molecule_id'].unique().to_list()
    if t:
        L=pl.read_parquet(t).filter(pl.col('molecule_id').is_in(mids)); print(n,L.columns); kc='metric_key'
    else:
        L=pl.read_parquet(K+'zoo_20261211/inputs_prodpool/labels.parquet').filter(pl.col('label').cast(pl.Boolean)&pl.col('molecule_id').is_in(mids)).select('molecule_id',pl.col('cand_key').alias('metric_key')).unique(); kc='metric_key'
    p=[part.get(str(k)[:14]) for k in L[kc].to_list()]
    from collections import Counter
    print(n,'moleculen',len(mids),'met antwoord',L.height,'antwoord in domeindeel:',dict(Counter(p)))
    pl.DataFrame({'molecule_id':L['molecule_id'],'jev_part':p}).write_parquet(R+f'jev_overlap_{n}.parquet')
