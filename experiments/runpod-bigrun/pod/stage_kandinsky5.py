"""Kandinsky 5.0 I2V Lite (2B, Kandinsky Lab), in place of Mochi 1 (Mochi is text-to-video only, so it cannot be
shown the scene): still -> 61 frames at 24 fps (2.5 s), 768x512 (the stills' own size), 50 steps, guidance 5.
Output: runs/kandinsky5/<item>__still__s<j>.mp4          python stage_kandinsky5.py [--seeds 3] [--dry]"""
import i2v_common as V

a = V.args(seeds=3, steps=50, frames=61, repo="kandinskylab/Kandinsky-5.0-I2V-Lite-5s-Diffusers")
gen = None
if not a.dry:
    import torch
    from diffusers import Kandinsky5I2VPipeline
    pipe = Kandinsky5I2VPipeline.from_pretrained(a.repo, torch_dtype=torch.bfloat16).to("cuda")

    def gen(img, prompt, neg, seed):
        return pipe(image=img, prompt=prompt, negative_prompt=neg, height=512, width=768, num_frames=a.frames,
                    num_inference_steps=a.steps, guidance_scale=5.0,
                    generator=torch.Generator("cpu").manual_seed(seed), output_type="np").frames[0]

V.run("kandinsky5", a, (768, 512), 24, 5000, gen)
