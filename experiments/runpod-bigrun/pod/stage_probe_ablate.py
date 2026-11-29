"""Probing study, LTX 13B ablation (prepared, NOT run yet): see stage_probe_ltx.py.
   python stage_probe_ablate.py [--seeds 2] [--top 3] [--items all] [--dry]"""
import os, sys
sys.argv = [sys.argv[0], "--mode", "ablate", "--seeds", "2"] + sys.argv[1:]
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage_probe_ltx.py")).read(), "stage_probe_ltx.py", "exec"))
