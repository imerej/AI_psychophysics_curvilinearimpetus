"""5 Dec (straight end section): LTX 2B (0.9.5, fp16), prompt "neutral", on the 40 c270L<L> items, as
stage_ltx13b_segment.py. See ltx_run.py.
   python stage_ltx2b_segment.py [--seeds 3] [--items all] [--dry]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltx_run
ltx_run.main("ltx2b_segment", "2b", "neutral")
