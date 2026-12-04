"""30 Nov control (q1): LTX 13b, prompt "nodir", items: the 30 v2 items. See ltx_run.py.
   python stage_ltx13b_nodir.py [--seeds 3] [--items all] [--dry]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltx_run
ltx_run.main("ltx13b_nodir", "13b", "nodir", None)
