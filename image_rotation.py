#!/usr/bin/env python3
"""
Interactive image rotation visualizer.
Rotates an image about its center and allows saving the rotated image.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.widgets import Button, Slider
from PIL import Image


SCRIPT_DIR = Path(__file__).resolve().parent
IMAGES_DIR = SCRIPT_DIR / "images"
DEFAULT_IMAGE = IMAGES_DIR / "Baskin_New_Engineering.png"


WHITE_RGB = (255, 255, 255)
WHITE_RGBA = (255, 255, 255, 255)


def rotate_image_center(pil_image: Image.Image, angle_deg: float, expand: bool = True, fill_white: bool = True) -> Image.Image:
    """Rotate PIL image about its center by angle_deg (degrees)."""
    resample = Image.Resampling.BILINEAR
    fill = (WHITE_RGBA if pil_image.mode == "RGBA" else WHITE_RGB) if fill_white else None
    kwargs = dict(
        center=(pil_image.width / 2, pil_image.height / 2),
        expand=expand,
        resample=resample,
    )
    if fill is not None:
        kwargs["fillcolor"] = fill
    try:
        rotated = pil_image.rotate(-angle_deg, **kwargs)
    except TypeError:
        # Older Pillow lacks rotate(..., fill=)
        kwargs.pop("fill", None)
        print("Older Pillow lacks rotate(..., fill=)")
        rotated = pil_image.rotate(-angle_deg, **kwargs)
        if fill_white:
            rotated = _composite_onto_white(rotated)
    return rotated


def _composite_onto_white(rotated: Image.Image) -> Image.Image:
    """Flatten rotated image (black fill) onto white background. Used when Pillow has no fill=."""
    arr = np.array(rotated, dtype=np.float64)
    if arr.ndim == 2:
        alpha = arr / 255.0
        out = np.clip(alpha * arr + (1 - alpha) * 255, 0, 255).astype(np.uint8)
        return Image.fromarray(out)
    if arr.shape[-1] == 3:
        alpha = (arr.max(axis=-1) / 255.0)[..., None]
        out = np.clip(alpha * arr + (1 - alpha) * 255, 0, 255).astype(np.uint8)
        return Image.fromarray(out)
    keep = arr[..., 3] > 0
    out = np.full(arr.shape, 255, dtype=arr.dtype)
    if out.shape[-1] == 4:
        out[..., 3] = 255
    out[keep] = arr[keep]
    return Image.fromarray(out.astype(np.uint8))


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Visualize image rotation about center and save rotated image.")
    parser.add_argument("image", nargs="?", default=str(DEFAULT_IMAGE), help="Path to image file")
    parser.add_argument("--no-expand", dest="expand", action="store_false", help="Do not expand canvas (crop to original size)")
    parser.set_defaults(expand=True)
    args = parser.parse_args()

    path = Path(args.image)
    if not path.is_absolute():
        path = (SCRIPT_DIR / path).resolve()
    if not path.exists():
        raise SystemExit(f"Image not found: {path}")

    img = Image.open(path)
    if img.mode != "RGBA" and img.mode != "RGB":
        img = img.convert("RGB")
    arr = np.array(img)

    fig, ax = plt.subplots(figsize=(8, 7))
    plt.subplots_adjust(left=0.08, bottom=0.22, right=0.95, top=0.95)

    # Initial rotation 0
    rotated = rotate_image_center(img, 0.0, expand=args.expand)
    disp = ax.imshow(rotated)
    ax.set_axis_off()
    ax.set_title("Rotate about image center")

    slider_ax = plt.axes([0.15, 0.08, 0.7, 0.03])
    angle_slider = Slider(slider_ax, "Angle (°)", -180, 180, valinit=0, valstep=1)

    save_ax = plt.axes([0.4, 0.02, 0.2, 0.04])
    save_btn = Button(save_ax, "Save rotated image")

    def update(_):
        angle = angle_slider.val
        rotated = rotate_image_center(img, angle, expand=args.expand)
        disp.set_data(np.array(rotated))
        disp.set_extent((-0.5, rotated.width - 0.5, rotated.height - 0.5, -0.5))
        ax.set_xlim(-0.5, rotated.width - 0.5)
        ax.set_ylim(rotated.height - 0.5, -0.5)
        fig.canvas.draw_idle()

    def save(_):
        angle = angle_slider.val
        out_name = path.stem + f"_rotated_{int(angle)}deg" + path.suffix
        out_path = path.parent / out_name
        rotated = rotate_image_center(img, angle, expand=args.expand)
        # Ensure saved image has opaque white background (composite onto white if RGBA)
        if rotated.mode == "RGBA":
            background = Image.new("RGB", rotated.size, WHITE_RGB)
            background.paste(rotated, mask=rotated.split()[-1])
            rotated = background
        rotated.save(out_path)
        print(f"Saved: {out_path}")

    angle_slider.on_changed(update)
    save_btn.on_clicked(save)

    plt.show()


if __name__ == "__main__":
    main()
