"""Probing study: probes for LTX (prepared, NOT run yet); see stage_probe_fit.py.  python stage_probe_fit_ltx.py [--dry]"""
import os, sys
sys.argv = [sys.argv[0], "--model", "ltx"] + sys.argv[1:]
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage_probe_fit.py")).read(), "stage_probe_fit.py", "exec"))
