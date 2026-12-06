# FIORA channel A (PREREG_P1_P3.md addendum "A4 FIORA channel A and arm E1SA", 18:59 UTC 06-12): fiora_channel.py on the
# r3 + FRESHDEV panels, top-20 by E0 per view. GPU0 only (the worker sets CUDA_VISIBLE_DEVICES). Resumable per chunk
# (work/chunks/cNNNN.{mgf,done.json}); rerun is idempotent: exits 0 once scores_long_a.json (written last) exists.
D=/media/knight2/claude-data/knight1/fiora_r3fd_20261206; O=/media/knight2/claude-data/knight1/joint_matrix_20261206/a_r3
[ -f $O/scores_long_a.json ] && { echo "fiora_r3fd output exists"; exit 0; }
cd $D && OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 POLARS_MAX_THREADS=8 FIORA_PAR=${FIORA_PAR:-16} FIORA_CHUNK=250 \
  python3 -u fiora_channel.py $O $D/work
