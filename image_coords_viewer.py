#!/usr/bin/env python3
"""Display an image and show pixel coordinates under the mouse cursor."""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageTk

try:
    import tkinter as tk
    from tkinter import ttk
except ImportError:
    print("tkinter is required (usually included with Python).", file=sys.stderr)
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="View an image and show pixel coordinates under the mouse."
    )
    parser.add_argument(
        "image",
        type=Path,
        nargs="?",
        default=Path("images/Baskin_New_Engineering_rotated_8deg.png"),
        help="Path to the image file (default: images/Baskin_New_Engineering.png)",
    )
    args = parser.parse_args()

    path = args.image.resolve()
    if not path.exists():
        print(f"Error: file not found: {path}", file=sys.stderr)
        sys.exit(1)

    img = Image.open(path)
    if img.mode != "RGB":
        img = img.convert("RGB")
    img_width, img_height = img.size

    root = tk.Tk()
    root.title(f"Image coordinates — {path.name}")

    # Frame to hold canvas and avoid it expanding too much
    frame = ttk.Frame(root, padding=4)
    frame.pack(fill=tk.BOTH, expand=True)

    canvas = tk.Canvas(frame, highlightthickness=0)
    canvas.pack(fill=tk.BOTH, expand=True)

    # Scale image to fit within a max size but keep aspect ratio
    max_display = 900
    scale = min(max_display / img_width, max_display / img_height, 1.0)
    display_w = int(img_width * scale)
    display_h = int(img_height * scale)

    resample = getattr(Image, "Resampling", Image).LANCZOS
    img_resized = img.resize((display_w, display_h), resample)
    photo = ImageTk.PhotoImage(img_resized)
    canvas.create_image(0, 0, anchor=tk.NW, image=photo)
    canvas.config(width=display_w, height=display_h)

    # Coordinates label (below canvas)
    coord_var = tk.StringVar(value="x: —  y: —")
    coord_label = ttk.Label(root, textvariable=coord_var, font=("", 11))
    coord_label.pack(pady=4)

    def on_motion(event):
        x, y = event.x, event.y
        if 0 <= x < display_w and 0 <= y < display_h:
            px = int(x / scale)
            py = int(y / scale)
            px = min(px, img_width - 1)
            py = min(py, img_height - 1)
            coord_var.set(f"x: {px}  y: {py}")
        else:
            coord_var.set("x: —  y: —")

    canvas.bind("<Motion>", on_motion)

    # Show dimensions in status
    root.geometry(f"{display_w}x{display_h + 50}")
    ttk.Label(
        root,
        text=f"Image size: {img_width} × {img_height} px",
        font=("", 9),
        foreground="gray",
    ).pack(pady=2)

    root.mainloop()


if __name__ == "__main__":
    main()
