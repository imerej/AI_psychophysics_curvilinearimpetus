"""Probing study: probes for WAN (prepared, NOT run yet); see stage_probe_fit.py.  python stage_probe_fit_wan.py [--dry]"""
import os, sys
sys.argv = [sys.argv[0], "--model", "wan"] + sys.argv[1:]
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage_probe_fit.py")).read(), "stage_probe_fit.py", "exec"))
