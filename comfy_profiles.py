"""Only fixed, single-output graphs may be submitted."""
MODELS = {
    "anima-turbo": "anima-turbo-v1.1.safetensors",
    "hakushi": "hakushiMixAnima_v01.safetensors",
    "wai": "waiANIMA_v10Base10.safetensors",
    "nova": "novaAnimeXL_ilV110.safetensors",
    "qwen": "Qwen-Image-2.1-Turbo-AD-Q4_K.gguf",
}
NEGATIVE = "text, letters, logo, watermark, speech balloon, bad anatomy, low quality"


def workflow(model, prompt, size, seed, *, selected=None, reference=None):
    if (selected is None and model not in MODELS) or not isinstance(prompt, str) or not 0 < len(prompt) <= 8000 or not prompt.strip():
        raise ValueError("Invalid model or prompt")
    if type(seed) is not int or not 0 <= seed < 2**31:
        raise ValueError("Invalid seed")
    if len(size) != 2 or any(type(n) is not int or not 256 <= n <= 2048 or n%16 for n in size):
        raise ValueError("ComfyUI size は各256〜2048、16の倍数")
    name = selected["name"] if selected else MODELS[model]
    kind = selected["family"] if selected else {"nova":"sdxl","hakushi":"anima","wai":"anima"}.get(model,model)
    if reference is not None and kind != "qwen":
        raise ValueError("Reference images require Qwen Image 2.1 Turbo")
    graph = {}

    def add(key, kind, **inputs):
        graph[key] = dict(class_type=kind, inputs=inputs)
        return [key, 0]

    latent = add("1", "EmptyLatentImage", width=size[0], height=size[1], batch_size=1)
    if kind == "qwen":
        net = add("2", "UnetLoaderGGUF", unet_name=name)
        clip = add("3", "CLIPLoaderGGUF", clip_name="Qwen-Image-2.1-Turbo-Abliterated-Uncensored-AD-Q4_K.gguf", type="qwen_image")
        vae = add("4", "VAELoader", vae_name="qwen_image_2.1_vae_bf16.safetensors")
        pos = add("5", "TextEncodeQwenImage21", clip=clip, prompt=prompt,
                  negative_prompt=NEGATIVE, resolution=1024)
        if reference is not None:
            image = add("14", "LoadImage", image=reference)
            graph["5"]["inputs"].update({
                "images.image_1": image, "vae": vae,
                "prompt": "Preserve the character identity, face, hairstyle and clothing of <image1>. Draw a new manga panel. " + prompt,
            })
        # Turbo8 uses the original sampler and sigma schedule.
        noise = add("10", "RandomNoise", noise_seed=seed)
        guide = add("11", "CFGGuider", model=net, positive=pos, negative=["5",1], cfg=1.0)
        sampler = add("12", "KSamplerSelect", sampler_name="euler")
        sigmas = add("13", "ManualSigmas", sigmas="1.0,0.978453,0.95418,0.926626,0.89508,0.845148,0.704534,0.414568,0.0")
        samples = add("7", "SamplerCustomAdvanced", noise=noise, guider=guide,
                      sampler=sampler, sigmas=sigmas, latent_image=latent)
    else:
        if kind in ("sdxl","sd15"):
            net = add("2", "CheckpointLoaderSimple", ckpt_name=name)
            clip, vae = ["2",1], ["2",2]
            settings = (25, 5.0, "euler_ancestral", "normal")
        else:
            net = add("2", "UNETLoader", unet_name=name, weight_dtype="default")
            clip = add("3", "CLIPLoader", clip_name="qwen_3_06b_base.safetensors", type="stable_diffusion")
            vae = add("4", "VAELoader", vae_name="qwen_image_vae.safetensors")
            settings = (12, 1.0, "euler", "simple") if kind=="anima-turbo" else (30, 4.0, "er_sde", "simple")
        pos = add("5", "CLIPTextEncode", clip=clip, text=prompt)
        neg = add("6", "CLIPTextEncode", clip=clip, text=NEGATIVE)
        steps,cfg,sampler,scheduler = settings
        samples = add("7", "KSampler", model=net, positive=pos, negative=neg, latent_image=latent,
                      seed=seed, steps=steps, cfg=cfg, sampler_name=sampler, scheduler=scheduler, denoise=1.0)
    image = add("8", "VAEDecode", samples=samples, vae=vae)
    add("9", "SaveImage", images=image, filename_prefix="MusePanels/panel")
    return graph

