"""5 Dec (new layouts): LTX 13B, original prompt, on the 60 rotated layouts (../runpod-next/stimuli/make_layouts.py:
exit heading left, +15 or -15 deg, both bend directions, 5 shapes, 2 speeds), 3 seeds. See ltx_run.py.
   python stage_l13.py [--seeds 3] [--items all] [--dry]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltx_run
ltx_run.main("l13", "13b", "orig")
