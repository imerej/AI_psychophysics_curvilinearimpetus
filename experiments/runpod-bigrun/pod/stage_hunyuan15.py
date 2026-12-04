"""HunyuanVideo 1.5 image-to-video (8.3B, 480p-class checkpoint, Tencent): still -> 61 frames at 24 fps (2.5 s), 50 steps.
The 768x512 still maps exactly onto the model's 512x768 bucket (target_size 640), so nothing is cropped.
Output: runs/hunyuan15/<item>__still__s<j>.mp4         python stage_hunyuan15.py [--seeds 3] [--dry]"""
import i2v_common as V

a = V.args(seeds=3, steps=50, frames=61, repo="hunyuanvideo-community/HunyuanVideo-1.5-Diffusers-480p_i2v")
gen = None
if not a.dry:
    import torch
    from diffusers import HunyuanVideo15ImageToVideoPipeline
    pipe = HunyuanVideo15ImageToVideoPipeline.from_pretrained(a.repo, torch_dtype=torch.bfloat16).to("cuda")
    pipe.vae.enable_tiling()

    def gen(img, prompt, neg, seed):
        return pipe(image=img, prompt=prompt, negative_prompt=neg, num_frames=a.frames, num_inference_steps=a.steps,
                    generator=torch.Generator("cpu").manual_seed(seed), output_type="np").frames[0]

V.run("hunyuan15", a, (768, 512), 24, 3000, gen)
