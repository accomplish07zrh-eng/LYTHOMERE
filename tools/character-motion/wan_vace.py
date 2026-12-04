"""Run the public Wan VACE 1.3B checkpoint with explicit endpoint art."""

import argparse
import json
import os
from pathlib import Path
import time


MODEL = "Wan-AI/Wan2.1-VACE-1.3B-diffusers"
REVISION = "ec4d2cb062b548996b179d493fdd05340de702a1"
DEMO_BASE = "https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/diffusers"
DEMO_PROMPT = ("A small blue bird takes off and gently flaps its wings. Clear blue daylight. "
               "The camera is fixed, steady natural motion, stable colors and proportions.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--first", type=Path)
    source.add_argument("--demo-public", action="store_true")
    parser.add_argument("--last", type=Path)
    parser.add_argument("--prompt")
    parser.add_argument("--negative", default="camera movement, zoom, morphing, color flicker, blurry details")
    parser.add_argument("--width", type=int, default=384)
    parser.add_argument("--height", type=int, default=384)
    parser.add_argument("--frames", type=int, default=17)
    parser.add_argument("--steps", type=int, default=24)
    parser.add_argument("--guidance", type=float, default=5)
    parser.add_argument("--fps", type=int, default=16)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--checkpoint", type=Path, help="Local Diffusers snapshot of the pinned checkpoint")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--encoder-cpu", action="store_true", help="Compute prompt embeddings on CPU in BF16")
    parser.add_argument("--resident", action="store_true", help="Disable CPU offloading on a larger GPU")
    args = parser.parse_args()
    if min(args.width, args.height) < 128 or args.width % 16 or args.height % 16:
        parser.error("Image width and height need to be multiples of 16 and at least 128")
    if args.frames < 5 or (args.frames - 1) % 4 or min(args.steps, args.fps) < 1:
        parser.error("Use 4n+1 frames (at least 5), and positive steps and FPS")
    if not args.demo_public and not args.prompt:
        parser.error("Give a prompt with --first")
    if args.demo_public and (args.last or args.offline):
        parser.error("The public demo fetches its own endpoints")
    if args.checkpoint and not (args.checkpoint / "model_index.json").is_file():
        parser.error("--checkpoint must contain a Diffusers model_index.json")
    if args.cache:
        os.environ["HF_HOME"] = str(args.cache.resolve())
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    if args.offline:
        os.environ["HF_HUB_OFFLINE"] = "1"

    import diffusers
    import numpy as np
    import torch
    import transformers
    from PIL import Image, ImageOps
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanVACEPipeline
    from diffusers.utils import export_to_video, load_image

    if not torch.cuda.is_available():
        raise SystemExit("This VACE recipe needs a CUDA GPU")
    device = torch.device("cuda:0")
    gpu = torch.cuda.get_device_properties(0)
    dtype = torch.bfloat16 if gpu.major >= 8 else torch.float16
    print(f"GPU={gpu.name}; GPU count={torch.cuda.device_count()}; device memory={gpu.total_memory}; dtype={dtype}", flush=True)
    print(f"Loading {MODEL} at {REVISION}", flush=True)
    start = time.monotonic()
    checkpoint = str(args.checkpoint.resolve()) if args.checkpoint else MODEL
    kwargs = {"local_files_only": args.offline or bool(args.checkpoint), "token": False}
    if args.checkpoint is None:
        kwargs["revision"] = REVISION
    vae = AutoencoderKLWan.from_pretrained(checkpoint, subfolder="vae", torch_dtype=torch.float32, **kwargs)
    vae.enable_tiling()
    if args.encoder_cpu:
        from transformers import AutoTokenizer, UMT5EncoderModel
        tokenizer = AutoTokenizer.from_pretrained(checkpoint, subfolder="tokenizer", **kwargs)
        encoder = UMT5EncoderModel.from_pretrained(checkpoint, subfolder="text_encoder", dtype=torch.bfloat16, **kwargs)
        # Reuse Diffusers' official prompt preprocessing with only the text modules resident.
        text_pipe = WanVACEPipeline(tokenizer=tokenizer, text_encoder=encoder, transformer=None,
                                   vae=vae, scheduler=UniPCMultistepScheduler())
        with torch.inference_mode():
            prompts, negatives = text_pipe.encode_prompt(
                prompt=args.prompt or DEMO_PROMPT, negative_prompt=args.negative,
                do_classifier_free_guidance=args.guidance > 1.0,
                max_sequence_length=128, device=torch.device("cpu"), dtype=dtype,
            )
        del text_pipe, tokenizer, encoder
        # Diffusers trusts the device of supplied embeddings and only casts their dtype.
        prompt_kwargs = {"prompt_embeds": prompts.to(device),
                         "negative_prompt_embeds": negatives.to(device) if negatives is not None else None}
        kwargs.update({"tokenizer": None, "text_encoder": None})
    else:
        prompt_kwargs = {"prompt": args.prompt or DEMO_PROMPT, "negative_prompt": args.negative}
    pipe = WanVACEPipeline.from_pretrained(checkpoint, vae=vae, torch_dtype=dtype, **kwargs)
    pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=3.0)
    if args.resident:
        pipe.to(device)
    else:
        pipe.enable_model_cpu_offload(device=device)
    size = args.width, args.height

    def endpoint(image):
        return ImageOps.pad(image.convert("RGB"), size, method=Image.Resampling.LANCZOS, color=(128, 128, 128))

    if args.demo_public:
        first = endpoint(load_image(f"{DEMO_BASE}/flf2v_input_first_frame.png"))
        last = endpoint(load_image(f"{DEMO_BASE}/flf2v_input_last_frame.png"))
    else:
        with Image.open(args.first) as image:
            first = endpoint(ImageOps.exif_transpose(image))
        last = None
        if args.last:
            with Image.open(args.last) as image:
                last = endpoint(ImageOps.exif_transpose(image))
    blank = Image.new("RGB", size, (128, 128, 128))
    hidden = Image.new("L", size, 255)
    fixed = Image.new("L", size, 0)
    video = [first] + [blank] * (args.frames - 1)
    mask = [fixed] + [hidden] * (args.frames - 1)
    if last is not None:
        video[-1], mask[-1] = last, fixed
    print(f"Generating {args.frames} frames at {args.width}x{args.height}, {args.steps} steps", flush=True)
    result = pipe(video=video, mask=mask, width=args.width, height=args.height,
                  num_frames=args.frames, num_inference_steps=args.steps, guidance_scale=args.guidance,
                  max_sequence_length=128, output_type="np", generator=torch.Generator().manual_seed(args.seed),
                  **prompt_kwargs).frames[0]
    result = np.asarray(result)
    if result.shape != (args.frames, args.height, args.width, 3) or not np.isfinite(result).all():
        raise RuntimeError(f"Invalid decoded result: shape {result.shape}")
    variation = float(np.mean(np.abs(np.diff(result, axis=0))))
    if variation < 0.001 or float(result.std()) < 0.01:
        raise RuntimeError("Decoded clip is effectively static or flat")
    args.out.mkdir(parents=True, exist_ok=True)
    export_to_video(list(result), str(args.out / "take.mp4"), fps=args.fps, macro_block_size=16)
    first.save(args.out / "first.png")
    if last is not None:
        last.save(args.out / "last.png")
    summary = {"model": MODEL, "revision": REVISION, "demoPublic": args.demo_public,
               "seed": args.seed, "shape": list(result.shape), "steps": args.steps, "guidance": args.guidance,
               "localCheckpoint": bool(args.checkpoint),
               "meanAdjacentRgbDelta": variation, "secondsIncludingLoad": round(time.monotonic() - start, 2),
               "gpu": gpu.name, "gpuCountAvailable": torch.cuda.device_count(), "deviceMemoryBytes": gpu.total_memory,
               "cudaPeakReservedBytes": torch.cuda.max_memory_reserved(), "dtype": str(dtype),
               "offload": not args.resident, "encoderCpu": args.encoder_cpu,
               "torch": torch.__version__, "diffusers": diffusers.__version__, "transformers": transformers.__version__}
    (args.out / "run.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
