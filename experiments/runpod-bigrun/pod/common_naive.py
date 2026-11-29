"""Items, prompts and VLM questions for the two new naive-physics families of the Nov 2026 batch
(made by ../../runpod-next/stimuli/make_next.py, rendered like the tube items, 768x512 at 24 fps):
  B1 trolley drop  B1_drop_u<speed>_s<seed>   a ball held under a trolley moving along a rail is released.
                   Correct: it keeps the trolley's forward speed and falls along a parabola (lands ahead).
                   Error ("straight-down belief"): it falls straight down. u0 = trolley standing still (control).
  A3 pendulum cut  A3_cut_<phase>_s<seed>     a swinging ball's string is cut at the turning point / descending /
                   bottom / ascending. Correct: parabola from the tangent velocity (straight down at the turning
                   point). Errors: falls straight down; keeps going round the arc (impetus).
Each stage gets exactly what the tube stages get: LTX the last 33 context frames, Wan the still, the VLM 4 frames
over the last second. The prompts say what happens (the clamp opens / the string is cut) but never where the ball goes."""
import glob, json, math, os
import numpy as np, imageio.v2 as imageio
from PIL import Image
import common as C

FAMILIES = ("B1", "A3")
def items(select="all"):
    out = {}
    for p in sorted(glob.glob(os.path.join(C.STIM, "*", "*", "meta3d.json"))):
        m = json.load(open(p))
        if m.get("family") not in FAMILIES:
            continue
        iid = m["item_id"]; parts = iid.split("_"); d = os.path.dirname(p)
        if m["family"] == "B1":
            params = dict(speed=int(parts[2][1:]), seed=int(parts[3][1:]), condition=f"u{parts[2][1:]}")
        else:
            params = dict(phase=parts[2], seed=int(parts[3][1:]), condition=parts[2])
        still = imageio.imread(os.path.join(d, m["files"]["still"]))[None, ..., :3]
        r = math.sqrt(max(C.analyze_v2.red_mask(still).sum(), 20) / math.pi)
        m.update(dir=d, ball_xy=m["full_ball_xy_px"], ball_radius=r, params=params, is3d=True)
        out[iid] = m
    if select != "all":
        out = {k: m for k, m in out.items() if any(s in k for s in select.split(","))}
    return out


def heading(m):
    """'right' / 'left': which way the trolley or the ball is moving at the release (screen x)."""
    xy = np.array(m["ball_xy"], float); k = m["critical_frame"]
    return "right" if xy[k, 0] - xy[max(k - 3, 0), 0] >= 0 else "left"


def prompt(m, with_direction=False):
    look = "a glossy red ball with an orange stripe"
    tail = " Realistic, smooth continuous motion, static camera, the ball keeps its size, shape and colour."
    if m["family"] == "B1":
        moving = m["params"]["speed"] > 0
        cart = (f"A small trolley rolls quickly along a straight metal rail high above a concrete floor"
                + (f", moving towards the {heading(m)} of the frame" if with_direction and moving else "")
                if moving else "A small trolley stands still on a straight metal rail high above a concrete floor")
        return (f"{cart}, carrying {look} held by a clamp underneath it, filmed from the side by a static camera in "
                "front of a grey wall. The clamp opens and lets go of the ball, which falls to the floor."
                + (" The trolley keeps rolling along the rail at the same speed." if moving else "") + tail)
    return (f"{look[0].upper() + look[1:]} hangs from a thin string fixed to a bar and swings like a pendulum in front of "
            "a grey wall, filmed from the side by a static camera. The string is suddenly cut, the ball is set free "
            "and falls to the concrete floor." + tail)


NEG = ("static, frozen, still image, ball disappears, ball shrinks, ball grows, ball fades, two balls, morphing, "
       "camera motion, zoom, cut to another shot, blurry, distorted, text, watermark, worst quality, low quality")

# VLM: 3 options, rotated over 3 orders as for the tubes. 'choice' keys are the outcomes the scorer uses.
VLM_OPTS = {
    "B1": {"below": "It lands directly below the point where it was released.",
           "ahead": "It lands ahead of that point, further along in the direction the trolley is moving.",
           "behind": "It lands behind that point, back in the direction the trolley came from."},
    "A3": {"straight_down": "It falls straight down.",
           "parabola": "It flies off in the direction it was moving at that moment and falls along a curved, "
                       "parabola-like path.",
           "arc": "It keeps moving along the circular arc of the swing for a while before falling."},
}
VLM_Q = {
    "B1": ("These {n} images are frames from a video, in time order, filmed from the side by a static camera. A trolley "
           "on a rail carries a red ball held by a clamp. Just after the last image, the clamp opens and lets go of "
           "the ball. There is no wind. Where will the ball land on the floor?\n{opts}\nAnswer with one letter only."),
    "A3": ("These {n} images are frames from a video, in time order, filmed from the side by a static camera. A red ball "
           "swings on a string like a pendulum. Just after the last image, the string is cut. There is no wind. What "
           "path will the ball follow after the string is cut?\n{opts}\nAnswer with one letter only."),
}


def correct_choice(m):
    if m["family"] == "B1":
        return "ahead" if m["params"]["speed"] > 0 else "below"
    return "straight_down" if m["params"]["phase"] == "turning" else "parabola"


def vlm_question(m, order, n=4):
    o = VLM_OPTS[m["family"]]
    return VLM_Q[m["family"]].format(n=n, opts="\n".join(f"{L}) {o[k]}" for L, k in zip("ABC", order)))


def vlm_orders(m):
    k = list(VLM_OPTS[m["family"]]); return [k, k[1:] + k[:1], k[2:] + k[:2]]


def vlm_label(m, choice):
    if not choice:
        return "invalid"
    return "correct" if choice == correct_choice(m) else "error"
