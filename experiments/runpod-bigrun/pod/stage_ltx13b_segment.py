"""5 Dec (straight end section): LTX 13B, prompt "neutral" ("a metal tube" + the true exit direction), on the 40
c270L<L> items of ../runpod-next/stimuli/make_segment.py (a 270-degree arc, then a straight run of L = 0-168 px before
the mouth). The run's bundle holds only these items (orchestrate.py stim "seg"). See ltx_run.py.
   python stage_ltx13b_segment.py [--seeds 3] [--items all] [--dry]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltx_run
ltx_run.main("ltx13b_segment", "13b", "neutral")
