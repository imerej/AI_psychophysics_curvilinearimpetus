"""5 Dec (prompt confound for 2B): LTX 2B on the 30 v2 items, prompt "neutral" ("a metal tube" + the true exit
direction), otherwise as stage_ltx2b.py (same seeds). Pairs with stage_ltx13b_neutral.py. See ltx_run.py.
   python stage_ltx2b_neutral.py [--seeds 3] [--items all] [--dry]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltx_run
ltx_run.main("ltx2b_neutral", "2b", "neutral")
