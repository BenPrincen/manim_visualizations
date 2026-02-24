from math import tan
from pathlib import Path

import numpy as np
from PIL import Image
import json
from manim import *

# Resolve image paths relative to this script so they work from any cwd
SCRIPT_DIR = Path(__file__).resolve().parent
IMAGES_DIR = SCRIPT_DIR / "images"


with open("coords.json", "r") as f:
    coords = json.load(f)

points = [(d["center_x"], d["center_y"]) for d in coords["zoom_coords"]]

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
        # Explicit crop region: clamp to image bounds (indices must be int for slicing)
        right = int(min(left + width, w))
        bottom = int(min(top + height, h))
        left = int(max(0, left))
        top = int(max(0, top))
        return arr[top:bottom, left:right].copy()

    if center_x is not None and center_y is not None:
        # Center crop around (center_x, center_y); clamp to image bounds
        crop_h, crop_w = int(h * crop_fraction), int(w * crop_fraction)
        top = int(np.clip(center_y - crop_h // 2, 0, h - crop_h))
        left = int(np.clip(center_x - crop_w // 2, 0, w - crop_w))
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


def circular_crop_with_border(
    image_path: Path | str,
    center_x: int,
    center_y: int,
    *,
    crop_fraction: float = 0.2,
    height: float = 2.2,
    border_offset: float = 0.04,
    stroke_width: float = 3,
    stroke_color: str = BLACK,
) -> Group:
    """Build a Group containing a circular crop of the image at (center_x, center_y) and a circle drawn under it as border.

    Returns Group(border_circle, crop_image) so the border is behind the crop. Caller can position the group.
    """
    path = Path(image_path)
    crop_arr = center_crop_image(path, crop_fraction=crop_fraction, center_x=center_x, center_y=center_y)
    apply_circular_mask(crop_arr)
    crop_img = ImageMobject(crop_arr)
    crop_img.height = height

    crop_radius = crop_img.height / 2
    border_circle = Circle(
        radius=crop_radius + border_offset,
        stroke_color=stroke_color,
        stroke_width=stroke_width,
        fill_opacity=0,
    )
    border_circle.move_to(crop_img.get_center())

    return Group(border_circle, crop_img)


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
        other_path = str(IMAGES_DIR / "Baskin_New_Engineering_rotated_8deg.png")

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

def define_cones(
    tip_point: np.ndarray | tuple[float, float] | None = None,
    *,
    radius: float = 1.2,
    angle: float = PI / 4,
    color: str = BLUE,
    fill_opacity: float = 0.35,
    stroke_width: float = 0,
) -> Sector:
    """Create a sector (cone) with optional tip at a specific coordinate.
    tip_point: place the tip (arc center / vertex) at this point; 2D (x, y) or 3D array.
    """
    cone = Sector(
        radius=radius,
        angle=angle,
        color=color,
        fill_opacity=fill_opacity,
        stroke_width=stroke_width,
    )
    if tip_point is not None:
        tip = np.array([*tip_point, 0.0]) if len(np.array(tip_point).flat) == 2 else np.array(tip_point)
        if hasattr(cone, "move_arc_center_to"):
            cone.move_arc_center_to(tip)
        else:
            cone.shift(tip - cone.get_arc_center())
    return cone


class Slide_6(Scene):
    """Slide 6: robot appears, then Baskin with red dot at (center_x, center_y)."""

    def visualize_points(self, manim_img, img_w, img_h, points: list[tuple[float, float]]):
        for point in points:
            manim_point = pixel_to_manim(manim_img, point[0], point[1], img_w, img_h)
            dot = Dot(point=manim_point, color=RED, radius=0.03)
            self.add(dot)

    def construct(self):
        self.camera.background_color = WHITE

        center_x = 185
        center_y = 340      

        robot_path = str(IMAGES_DIR / "robot.png")
        baskin_path = IMAGES_DIR / "Baskin_New_Engineering_rotated_8deg.png"
        with Image.open(baskin_path) as img:
            img_w, img_h = img.size

        robot_img = ImageMobject(str(robot_path))
        baskin_img = ImageMobject(str(baskin_path))

        robot_height = 2.2
        baskin_height = 3.5
        robot_img.height = robot_height
        baskin_img.height = baskin_height

        robot_img.move_to(LEFT * 4.5)
        baskin_img.next_to(robot_img, RIGHT * 3.5, buff=1.0)

        robot_label = Text("PALMS", font="Lato", font_size=36, color=BLACK).next_to(robot_img, DOWN, buff=0.2)

        # Robot appears first
        self.play(FadeIn(robot_img), FadeIn(robot_label), run_time=1)
        self.wait(0.3)

        # Baskin appears to the right of the robot
        self.play(FadeIn(baskin_img), run_time=1)
        self.wait(0.3)

        # Visualize zoom in points.
        # self.visualize_points(baskin_img, img_w, img_h, points)

        # Cone (field of view) emanates from the robot toward the floor plan
        cone_tip = robot_img.get_right() + UP * 0.63 + LEFT * 0.8
        cone = define_cones(tip_point=cone_tip)
        cone.rotate(-PI / 8, about_point=cone_tip)
        self.play(FadeIn(cone), run_time=0.6)
        self.wait(0.3)

        # Circular crop of floor plan at (center_x, center_y) with border circle
        circle_height = tan(45 / 2) * 1.2 + 0.35
        print(circle_height)
        baskin_circular_crop = circular_crop_with_border(
            baskin_path,
            center_x,
            center_y,
            crop_fraction=0.2,
            height=circle_height,
        )
        
        baskin_circular_crop.next_to(cone.get_right(), aligned_edge=LEFT)
        baskin_circular_crop.shift(LEFT)
         
        self.play(FadeIn(baskin_circular_crop), run_time=0.4)
        self.wait(0.2)

        # Create more cones at all different points (tip at each zoom_coord on the floor plan).
        # Add half the sector angle so the center (bisector) of the cone aligns with the defined angle.
        sector_angle = -PI / 4  # same as default in define_cones
        cone_radius = 1.2  # same as default in define_cones
        zoom_coords = coords["zoom_coords"]
        for entry in zoom_coords:
            cx, cy = entry["center_x"], entry["center_y"]
            angle_deg = entry.get("angle", 0)
            angle_rad = angle_deg * PI / 180
            tip_manim = pixel_to_manim(baskin_img, cx, cy, img_w, img_h)
            extra_cone = define_cones(tip_point=tip_manim)
            cone_bisector_angle = angle_rad + sector_angle / 2
            extra_cone.rotate(cone_bisector_angle, about_point=tip_manim)
            self.play(FadeIn(extra_cone), run_time=0.4)
            # Circular crop at the end of the cone (along the bisector, at the arc).
            end_of_cone = tip_manim + cone_radius * 1.2 * (
                np.cos(cone_bisector_angle) * RIGHT + np.sin(cone_bisector_angle) * UP
            )
            point_crop = circular_crop_with_border(
                baskin_path,
                cx,
                cy,
                crop_fraction=0.1,
                height=circle_height - 0.1,
            )
            point_crop.move_to(end_of_cone)
            # Shift crop up or down by angle: positive angle → up, negative → down
            crop_vertical_shift = 0.55 * (np.cos(angle_rad) * UP + np.sin(angle_rad) * LEFT)
            point_crop.shift(crop_vertical_shift)
            self.play(FadeIn(point_crop), run_time=0.4)
        self.wait(0.2)

        dot = Dot(baskin_circular_crop.get_center(), color=RED)
        self.play(FadeIn(dot), run_time=0.4)
        self.play(FadeOut(dot), run_time=0.4)

        # Question mark pops up next to the robot at the end
        question_mark = Text("?", font_size=72, color=BLACK)
        question_mark.next_to(robot_img.get_top(), UP, buff=0.2)
        question_mark.scale(0.3).set(opacity=0)
        self.play(
            question_mark.animate.set_opacity(1).scale(1 / 0.3),
            rate_func=rate_functions.rush_from,
            run_time=0.5,
        )
        self.wait(0.5)

        """
        Plan:
        1. Have the robot appear and then the floor plan.
        2. The robot should then observe an area of the floor plan. This is represented by a cropped part of the floor plan showing up in front of the robot.
        3. Afterwards, red dots should appear at the saved locations with redundant structure. Cropped portions should appear near the dots to represent all possibilities.
        4. A question mark should appear over the robot's head to represent confusion.
        """
