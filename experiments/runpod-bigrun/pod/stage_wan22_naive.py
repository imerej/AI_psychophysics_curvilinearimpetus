"""Wan 2.2 I2V A14B on the two new naive-physics families (common_naive.py): each item's still (the last frame with the
clamp or string still holding the ball) + a direction-free prompt -> 49 frames at 16 fps, as in the tube run.
Output: runs/wan22_naive/<item>__still__s<j>.mp4      python stage_wan22_naive.py [--seeds 1] [--dry]"""
import i2v_common as V, common as C, common_naive as N

a = V.args(seeds=1, steps=40, frames=49, repo="Wan-AI/Wan2.2-I2V-A14B-Diffusers")
gen, mod = None, 16
if not a.dry:
    import torch
    from diffusers import WanImageToVideoPipeline
    pipe = WanImageToVideoPipeline.from_pretrained(a.repo, torch_dtype=torch.bfloat16)
    pipe.enable_model_cpu_offload()
    mod = pipe.vae_scale_factor_spatial * pipe.transformer.config.patch_size[1]

    def gen(img, prompt, neg, seed):
        return pipe(image=img, prompt=prompt, negative_prompt=neg, height=img.size[1], width=img.size[0],
                    num_frames=a.frames, num_inference_steps=a.steps, guidance_scale=3.5,
                    generator=torch.Generator("cpu").manual_seed(seed)).frames[0]

ITEMS = N.items(a.items)
size = C.size_for(768, 512, 480 * 832, mod)               # 768x512, as for the tubes
V.run("wan22_naive", a, size, 16, 1000, gen, items=ITEMS, prompt=N.prompt, neg=N.NEG)
