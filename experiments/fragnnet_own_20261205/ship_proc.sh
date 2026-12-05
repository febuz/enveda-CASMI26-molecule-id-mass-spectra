#!/bin/bash
# Ship the stage-02 output needed by stage 03 to the second VM via a private Kaggle dataset (Claude, 05-12; no laptop relay).
# Stage 03 only fragments molecules, so spec_df goes without its 'peaks' column (identical rows/ids otherwise).
U=/content/fgn/up_proc; P=/content/fgn/fragnnet/data/proc/casmi_full; rm -rf $U && mkdir -p $U
/content/fv/bin/python -c "
import pandas as pd, shutil
s = pd.read_pickle('$P/spec_df.pkl'); s.drop(columns=['peaks']).to_pickle('$U/spec_df.pkl'); shutil.copy('$P/mol_df.pkl', '$U/mol_df.pkl')
print('slim', len(s))" || { echo "PFAIL slim"; exit 1; }
printf '{"title": "casmi26-fragnnet-proc-full", "id": "develuse/casmi26-fragnnet-proc-full", "licenses": [{"name": "other"}]}\n' > $U/dataset-metadata.json
/content/fv/bin/kaggle datasets create -p $U -q > /content/fgn/up_proc.log 2>&1; grep -q -i -E "error|invalid|denied" /content/fgn/up_proc.log && { echo "PFAIL kaggle"; tail -3 /content/fgn/up_proc.log; exit 1; }
echo "PROC_SHIPPED $(du -sh $U | cut -f1) $(sha256sum $U/*.pkl | cut -c1-16 | tr '\n' ' ') $(date -u +%T)"
