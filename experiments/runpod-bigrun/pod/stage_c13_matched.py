"""5 Dec (consolidation): LTX 13B, prompt "orig", NEW seeds (--seed-start) on existing scenes; run c1/c2 in
orchestrate.py picks the items and seeds through stage_args. See ltx_run.py.
   python stage_c13_matched.py [--seeds 3] [--seed-start 6] [--items all] [--dry]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltx_run
ltx_run.main("c13_matched", "13b", "orig")
