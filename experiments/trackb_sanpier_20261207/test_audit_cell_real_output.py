# Rerun the Track B audit cell offline on a downloaded kernel output (Claude 07-12). Usage: python3 test_audit_cell_real_output.py CELL.py DIR (DIR/working = kernel output, DIR/input/competitions/<comp>/sample_submission.csv)
import json, sys, io, contextlib
src = open(sys.argv[1]).read(); head = src.split("\n\ntry:\n    _tb_audit_writer()", 1)[0]
g = {"__name__": "__main__", "IS_RERUN": False}; exec(compile(head, "tb_audit_cell", "exec"), g)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    g["_tb_audit_writer"](sys.argv[2] + "/working", sys.argv[2] + "/input")
a = json.load(open(sys.argv[2] + "/working/submission_audit.json"))
print({k: a[k] for k in ("status","molecules","ids_match_sample_exactly","expected_molecules_sample","sample_paths","degraded","degraded_sources","rows_metric_duplicates","log_markers","stage_coverage")})
print([l[:200] for l in buf.getvalue().splitlines() if "done" in l])
