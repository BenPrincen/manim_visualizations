from pathlib import Path

import numpy as np
from PIL import Image

from manim import *

# Resolve image paths relative to this script so they work from any cwd
SCRIPT_DIR = Path(__file__).resolve().parent
IMAGES_DIR = SCRIPT_DIR / "images"


def center_crop_image(
    path: Path | str,
    crop_fraction: float = 0.5,
    center_x: int | None = None,
    center_y: int | None = None,
    left: int | None = None,
    top: int | None = None,
    width: int | None = None,
    height: int | None = None,
) -> np.ndarray:
    """Load image and return crop as RGBA uint8 array for ImageMobject.

    By default performs a center crop using crop_fraction (fraction of image
    width/height to keep, e.g. 0.5 = center 50%).

    To crop a specific region, pass pixel coordinates:
      left, top: upper-left corner (inclusive)
      width, height: size of the crop region
    If all four (left, top, width, height) are given, they take precedence
    over crop_fraction.
    """
    path = Path(path)
    img = Image.open(path)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    arr = np.array(img)
    h, w = arr.shape[:2]

    if left is not None and top is not None and width is not None and height is not None:
        # Explicit crop region: clamp to image bounds
        right = min(left + width, w)
        bottom = min(top + height, h)
        left = max(0, left)
        top = max(0, top)
        return arr[top:bottom, left:right].copy()

    if center_x is not None and center_y is not None:
        # Center crop around (center_x, center_y); clamp to image bounds
        crop_h, crop_w = int(h * crop_fraction), int(w * crop_fraction)
        top = np.clip(center_y - crop_h // 2, 0, h - crop_h)
        left = np.clip(center_x - crop_w // 2, 0, w - crop_w)
        return arr[top : top + crop_h, left : left + crop_w].copy()

    # Center crop using crop_fraction
    crop_h, crop_w = int(h * crop_fraction), int(w * crop_fraction)
    top = (h - crop_h) // 2
    left = (w - crop_w) // 2
    return arr[top : top + crop_h, left : left + crop_w].copy()


def apply_circular_mask(arr: np.ndarray) -> np.ndarray:
    """Set alpha to 0 outside a circle centered in the image. Modifies in place and returns arr."""
    h, w = arr.shape[:2]
    cy, cx = h / 2.0, w / 2.0
    r = min(h, w) / 2.0
    yy, xx = np.ogrid[:h, :w]
    outside = (yy - cy) ** 2 + (xx - cx) ** 2 > r**2
    arr[outside, 3] = 0
    return arr


class Main(Scene):
    """A simple scene: circle, square, and title."""

    def construct(self):
        circle = Circle(radius=1.5, color=BLUE)
        square = Square(side_length=1.5, color=GREEN)

        title = Text("Manim", font_size=48).to_edge(UP)

        self.play(Write(title))
        self.play(Create(circle))
        self.play(Transform(circle, square))
        self.play(FadeOut(circle), FadeOut(title))


class Slide_5(Scene):
    """Slide 5: phone-in-hand and second image pop up side by side."""

    def construct(self):
        self.camera.background_color = WHITE

        phone_path = str(IMAGES_DIR / "phone_in_hand.png")
        other_path = str(IMAGES_DIR / "Baskin_New_Engineering.png")

        phone_img = ImageMobject(phone_path)
        other_img = ImageMobject(other_path)

        # Scale to a reasonable height and arrange side by side
        max_height = 3.5
        phone_img.height = max_height
        other_img.height = max_height

        group = Group(phone_img, other_img).arrange(RIGHT, buff=1.0)

        # Pop-up: fade in and grow from center (reliable with ImageMobject)
        group.set(opacity=0)
        group.scale(0.3)
        self.add(group)
        self.play(
            group.animate.set_opacity(1).scale(1.0 / 0.3),
            rate_func=rate_functions.rush_from,
            run_time=1.0,
        )
        self.wait()


def pixel_to_manim(image_mobject, px: float, py: float, img_width: int, img_height: int):
    """Map image pixel (px, py) with (0,0) at top-left to Manim position on the image."""
    ul = image_mobject.get_corner(UL)
    return ul + RIGHT * (px / img_width) * image_mobject.width + DOWN * (py / img_height) * image_mobject.height


class Slide_6(Scene):
    """Slide 6: robot appears, then Baskin with red dot at (center_x, center_y)."""

    def construct(self):
        self.camera.background_color = WHITE

        center_x = 177
        center_y = 322

        robot_path = str(IMAGES_DIR / "robot.png")
        baskin_path = IMAGES_DIR / "Baskin_New_Engineering.png"
        with Image.open(baskin_path) as img:
            img_w, img_h = img.size

        robot_img = ImageMobject(str(robot_path))
        baskin_img = ImageMobject(str(baskin_path))

        robot_height = 2.2
        baskin_height = 3.5
        robot_img.height = robot_height
        baskin_img.height = baskin_height

        robot_img.move_to(LEFT * 2)
        baskin_img.next_to(robot_img, RIGHT, buff=1.0)

        # Robot appears first
        self.play(FadeIn(robot_img), run_time=0.6)
        self.wait(0.3)

        # Baskin appears to the right of the robot
        self.play(FadeIn(baskin_img), run_time=0.6)
        self.wait(0.3)

        # Red dot at (center_x, center_y) on the Baskin image
        dot_pos = pixel_to_manim(baskin_img, center_x, center_y, img_w, img_h)
        red_dot = Dot(point=dot_pos, color=RED, radius=0.12)
        self.play(FadeIn(red_dot), run_time=0.4)
        self.wait()
