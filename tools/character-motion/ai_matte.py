"""Generate editable alpha masks from a local ONNX foreground segmenter."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from motion_io import require


def ai_masks(source, model, out, size=512, probabilities=False, output_index=-1, normalization="imagenet"):
    import onnxruntime as ort

    require(size >= 128 and size % 32 == 0, "Model size must be a multiple of 32 at least 128")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(model), sess_options=options, providers=["CPUExecutionProvider"])
    input_info = session.get_inputs()[0]
    require(len(input_info.shape) == 4, "Expected NCHW input from an RGB foreground model")
    outputs = session.get_outputs()
    require(-len(outputs) <= output_index < len(outputs), "Model output index does not exist")
    require(all(not isinstance(axis, int) or axis == size for axis in input_info.shape[2:]),
            "Model shape and --size disagree")
    input_type = {"tensor(float)": np.float32, "tensor(float16)": np.float16}.get(input_info.type)
    require(input_type is not None, "Unsupported model input tensor type")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    background = "#b7bfc6" if normalization == "imagenet" else "#000000"
    for index, file in enumerate(source.files):
        image = source.image(index)
        if image.getchannel("A").getextrema() != (255, 255):
            image = Image.alpha_composite(Image.new("RGBA", image.size, "#b7bfc6"), image)
        fitted = ImageOps.contain(image.convert("RGB"), (size, size), method=Image.Resampling.LANCZOS)
        x, y = (size - fitted.width) // 2, (size - fitted.height) // 2
        canvas = Image.new("RGB", (size, size), background)
        canvas.paste(fitted, (x, y))
        tensor = np.asarray(canvas, dtype=np.float32) / 255
        if normalization == "imagenet":
            tensor = (tensor - mean) / std
        prediction = session.run([outputs[output_index].name],
                                 {input_info.name: np.ascontiguousarray(tensor.transpose(2, 0, 1)[None], dtype=input_type)})
        mask = np.asarray(prediction[0], dtype=np.float32).squeeze()
        require(mask.ndim == 2 and np.isfinite(mask).all(), f"Invalid segmentation output shape or values: {mask.shape}")
        if not probabilities:
            mask = 1 / (1 + np.exp(-np.clip(mask, -50, 50)))
        # Very low confidence matte pixels in flat background are noise, not translucent detail.
        mask = np.clip((mask - 0.025) / 0.95, 0, 1)
        matte = Image.fromarray(np.rint(mask * 255).astype(np.uint8)).resize((size, size), Image.Resampling.BILINEAR)
        matte = matte.crop((x, y, x + fitted.width, y + fitted.height)).resize(image.size, Image.Resampling.LANCZOS)
        matte.save(out / file.name)
    return out
