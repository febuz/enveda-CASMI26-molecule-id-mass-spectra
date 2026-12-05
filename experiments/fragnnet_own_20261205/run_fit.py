"""Thin entry point (Claude, 05-12): upstream scripts/run_pl_model_fit.py calls init_run without the newer 'override' arg."""
import sys
from fragnnet.runner import init_run
init_run('config/template.yml', sys.argv[1], 'disabled', sys.argv[2] if len(sys.argv) > 2 else 'casmi_pilot', None)
