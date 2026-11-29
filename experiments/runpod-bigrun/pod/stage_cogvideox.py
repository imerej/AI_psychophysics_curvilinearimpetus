"""CogVideoX-5B image-to-video (Zhipu / THUDM): still -> 49 frames at 8 fps (6 s, the model's native length and rate),
720x480 (same 3:2 shape as the stills), 50 steps, guidance 6 with dynamic CFG (the model card's settings).
The scorer reads it at 8 fps (score_next.py passes model_fps=8).
Output: runs/cogvideox/<item>__still__s<j>.mp4          python stage_cogvideox.py [--seeds 3] [--dry]"""
import i2v_common as V

a = V.args(seeds=3, steps=50, frames=49, repo="zai-org/CogVideoX-5b-I2V")
gen = None
if not a.dry:
    import torch
    from diffusers import CogVideoXImageToVideoPipeline
    pipe = CogVideoXImageToVideoPipeline.from_pretrained(a.repo, torch_dtype=torch.bfloat16).to("cuda")
    pipe.vae.enable_tiling()

    def gen(img, prompt, neg, seed):
        return pipe(image=img, prompt=prompt, negative_prompt=neg, height=480, width=720, num_frames=a.frames,
                    num_inference_steps=a.steps, guidance_scale=6.0, use_dynamic_cfg=True,
                    generator=torch.Generator("cpu").manual_seed(seed), output_type="np").frames[0]

V.run("cogvideox", a, (720, 480), 8, 4000, gen)
