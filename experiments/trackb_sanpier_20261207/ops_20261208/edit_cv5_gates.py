"""Claude 08-12 (PREREG_TRACKB addendum 14:15Z): one training job at a time. CV5 fold 0 DDP starts after the whole seed chain
(L2_s2 fine-tune waiter w3, the L2_s3 follow-up, and the ens3 read unless L2_s3 has no fine-tuned model); fold k>0 DDP starts after
fold k-1's fine-tune. Asserted single replacement of the gate line in the five not-yet-started tb_cv5_f{k}_ddp.sh."""
import sys
from pathlib import Path
J = Path(sys.argv[1])
OLD = 'until [ -f $Q/done/tb_l2_s2_ddp_resume.rc ] && [ -f $Q/done/tb_l2_s3_ddp.rc ]; do sleep 120; done   # no third DDP context\n'
G0 = ('until [ -f $Q/done/tb_l2_s2_tims_w3.rc ] && [ -f $Q/done/tb_l2_s3_ddp_r.rc ] && { [ -f $Q/done/tb_eval_ens3_l2tims.rc ] || '
      '[ ! -f $TB/l2_s3_tims/final_model.pt ]; }; do sleep 120; done   # one training job at a time (08-12 14:15Z, after Xid 109)\n')
for k in range(5):
    p = J / f'tb_cv5_f{k}_ddp.sh'; s = p.read_text(); assert s.count(OLD) == 1, p
    new = G0 if k == 0 else f'until [ -f $Q/done/tb_cv5_f{k-1}_ft.rc ]; do sleep 120; done   # one training job at a time (08-12 14:15Z, after Xid 109)\n'
    p.write_text(s.replace(OLD, new)); print('edited', p.name)
