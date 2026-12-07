#!/bin/bash
# Redirect (Claude 07-12 15:04Z): the original _r watchdog counted its grace from the job start and stopped L3 at 15:02:25Z.
# If the worker retries _r, run the corrected r2 logic instead (atomic replace; r2 then finds DONE_ALREADY or resumes).
exec bash /media/knight2/claude-data/knight1/gpu_queue_20261206/jobs/tb_l3_ddp_adv_r2.sh
