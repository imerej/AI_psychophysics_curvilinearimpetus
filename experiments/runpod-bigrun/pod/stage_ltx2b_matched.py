"""30 Nov control (q1): LTX 2b, prompt "orig", items: matched. See ltx_run.py.
   python stage_ltx2b_matched.py [--seeds 3] [--items all] [--dry]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltx_run
ltx_run.main("ltx2b_matched", "2b", "orig", "matched")
