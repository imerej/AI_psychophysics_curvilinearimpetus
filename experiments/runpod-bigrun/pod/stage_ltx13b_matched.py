"""30 Nov control (q1): LTX 13b, prompt "orig", items: matched. See ltx_run.py.
   python stage_ltx13b_matched.py [--seeds 3] [--items all] [--dry]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltx_run
ltx_run.main("ltx13b_matched", "13b", "orig", "matched")
