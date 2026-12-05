"""5 Dec (round 4): LTX 13B, prompt "neutral", on the items orchestrate.py's run r2 bundles and stage_args select
(mirror: the 30 v2 items reflected top-to-bottom, ../runpod-next/stimuli/make_mirror.py; matched: make_matched.py).
See ltx_run.py.
   python stage_ltx13b_matched_neutral.py [--seeds 3] [--items all] [--dry]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltx_run
ltx_run.main("ltx13b_matched_neutral", "13b", "neutral")
