from __future__ import annotations

from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REF_IMG = Path(r"C:\Users\yosi\.gemini\antigravity\brain\a224e73d-62c9-4873-8b5f-f275d9477b94\scratch\ref_vid\f_01.png")
PUBLIC_GIF = Path(r"C:\Users\yosi\Documents\Antigravity\פרוייקטים\LiveScreenTranslator\public\guide.gif")
DESKTOP_GIF = Path(r"C:\Users\yosi\Documents\Antigravity\פרוייקטים\LiveScreenTranslator\desktop\assets\guide.gif")
PEAK_PREVIEW = Path(r"C:\Users\yosi\.gemini\antigravity\brain\a224e73d-62c9-4873-8b5f-f275d9477b94\scratch\hotkey_peak.png")

# Exact polygons mapped on 1280x720 f_01.png
CTRL_TOP = [(164, 326), (246, 276), (370, 324), (286, 384)]
CTRL_BODY = [(134, 386), (162, 326), (246, 276), (372, 324), (398, 386), (308, 456), (284, 456)]
CTRL_UNDER = [(138, 392), (290, 456), (394, 388)]

LEFT_TOP = [(380, 396), (456, 346), (548, 384), (472, 444)]
LEFT_BODY = [(344, 476), (380, 396), (456, 346), (548, 384), (552, 432), (484, 522), (466, 522)]
LEFT_UNDER = [(348, 480), (474, 528), (528, 466)]
DOWN_OCCLUDER = [(490, 528), (522, 458), (602, 398), (710, 446), (722, 526), (620, 598)]


def poly_mask(size: tuple[int, int], pts: list[tuple[int, int]], blur: float = 1.5) -> Image.Image:
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    if blur > 0:
        m = m.filter(ImageFilter.GaussianBlur(radius=blur))
    return m


def line_glow_layer(size: tuple[int, int], lines: list[list[tuple[int, int]]], width: int, blur: float) -> np.ndarray:
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    for pts in lines:
        d.line(pts, fill=255, width=width, joint="curve")
    m = m.filter(ImageFilter.GaussianBlur(radius=blur))
    return np.asarray(m, dtype=np.float32) / 255.0


def build_frame(
    base_rgb: Image.Image,
    base_arr: np.ndarray,
    ctrl_body_mask: Image.Image,
    left_body_mask: Image.Image,
    ctrl_legend_mask: np.ndarray,
    left_legend_mask: np.ndarray,
    under_tight: np.ndarray,
    under_wide: np.ndarray,
    press: float,
    glow: float,
) -> Image.Image:
    w, h = base_rgb.size
    canvas = base_arr.copy()

    # 1) Darken key well slightly where the two keycaps travel down
    if press > 0.01:
        well_m = np.maximum(
            np.asarray(ctrl_body_mask, dtype=np.float32),
            np.asarray(left_body_mask, dtype=np.float32),
        ) / 255.0
        canvas *= (1.0 - 0.58 * press * well_m[:, :, None])

    # 2) Add realistic turquoise-cyan under-keycap LED glow BEFORE pasting depressed keycaps
    # so the keycap itself sits cleanly above the switch LED cavity!
    if glow > 0.01:
        cyan_core = np.array([62.0, 232.0, 238.0], dtype=np.float32)
        cyan_spill = np.array([28.0, 168.0, 186.0], dtype=np.float32)
        canvas += cyan_spill[None, None, :] * (under_wide[:, :, None] * glow * 0.65)
        canvas += cyan_core[None, None, :] * (under_tight[:, :, None] * glow * 1.15)

    # 3) Shift ONLY the Ctrl and Left Arrow keycaps smoothly downward along mechanical travel vector
    dy = int(round(press * 15.0))
    dx = int(round(press * -2.0))

    canvas_im = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8), mode="RGB")

    # Build illuminated keycap layer (base image + glowing 'Ctrl' and '←' translucent legends + subtle bevel rim)
    lit_arr = base_arr.copy()
    if glow > 0.01:
        legend_cyan = np.array([92.0, 244.0, 246.0], dtype=np.float32)
        legend_comb = np.maximum(ctrl_legend_mask, left_legend_mask)
        # Brighten the translucent white legend into glowing turquoise-cyan
        lit_arr = lit_arr * (1.0 - 0.65 * glow * legend_comb[:, :, None]) + legend_cyan[None, None, :] * (
            1.15 * glow * legend_comb[:, :, None]
        )

    lit_im = Image.fromarray(np.clip(lit_arr, 0, 255).astype(np.uint8), mode="RGB")

    for mask in (ctrl_body_mask, left_body_mask):
        # Paste depressed keycap cleanly at (dx, dy)
        shifted_key = Image.new("RGB", (w, h), (0, 0, 0))
        shifted_mask = Image.new("L", (w, h), 0)
        shifted_key.paste(lit_im, (dx, dy))
        shifted_mask.paste(mask, (dx, dy))
        canvas_im.paste(shifted_key, (0, 0), shifted_mask)

    # Restore the foreground Down-arrow keycap cleanly in front so it never gets clipped by Left-arrow travel
    down_mask = poly_mask((w, h), DOWN_OCCLUDER, blur=1.0)
    canvas_im.paste(base_rgb, (0, 0), down_mask)

    # 4) Soft top spill halo right over the glowing legends after keycap depression
    if glow > 0.01:
        out_arr = np.asarray(canvas_im, dtype=np.float32)
        shifted_leg = Image.fromarray(
            np.clip(np.maximum(ctrl_legend_mask, left_legend_mask) * 255, 0, 255).astype(np.uint8),
            mode="L",
        )
        leg_halo = Image.new("L", (w, h), 0)
        leg_halo.paste(shifted_leg, (dx, dy))
        leg_halo = leg_halo.filter(ImageFilter.GaussianBlur(radius=7.0))
        leg_halo_f = np.asarray(leg_halo, dtype=np.float32) / 255.0
        out_arr += np.array([50.0, 224.0, 232.0], dtype=np.float32)[None, None, :] * (
            leg_halo_f[:, :, None] * glow * 0.85
        )
        canvas_im = Image.fromarray(np.clip(out_arr, 0, 255).astype(np.uint8), mode="RGB")

    return canvas_im


def ease_in_out(t: float) -> float:
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


def main() -> None:
    base_rgb = Image.open(REF_IMG).convert("RGB")
    w, h = base_rgb.size
    base_arr = np.asarray(base_rgb, dtype=np.float32)

    ctrl_body_mask = poly_mask((w, h), CTRL_BODY, blur=1.4)
    left_body_mask = poly_mask((w, h), LEFT_BODY, blur=1.4)

    # Detect exact 'Ctrl' and '←' printed legends inside their top faces by local luminance above keycap surface
    gray = 0.299 * base_arr[:, :, 0] + 0.587 * base_arr[:, :, 1] + 0.114 * base_arr[:, :, 2]

    def extract_legend(top_pts: list[tuple[int, int]], thresh: float) -> np.ndarray:
        tm = np.asarray(poly_mask((w, h), top_pts, blur=0.8), dtype=np.float32) / 255.0
        # Slight inner inset so bevel edge highlights don't trigger as legend
        tm_eroded = np.asarray(
            poly_mask((w, h), top_pts, blur=0).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(1.0)),
            dtype=np.float32,
        ) / 255.0
        leg = np.clip((gray - thresh) / 28.0, 0.0, 1.0) * tm_eroded
        return leg

    ctrl_legend = extract_legend(CTRL_TOP, 84.0)
    left_legend = extract_legend(LEFT_TOP, 88.0)

    under_tight = line_glow_layer((w, h), [CTRL_UNDER, LEFT_UNDER], width=14, blur=10.0)
    under_wide = line_glow_layer((w, h), [CTRL_UNDER, LEFT_UNDER], width=28, blur=32.0)

    # 54 frames @ 18 fps = 3.0 seconds smooth loop
    total_frames = 54
    frames: list[Image.Image] = []
    out_size = (800, 450)

    for i in range(total_frames):
        t = i / total_frames  # 0..1
        if t < 0.16:
            press = 0.0
            glow = 0.0
        elif t < 0.32:
            p = ease_in_out((t - 0.16) / 0.16)
            press = p
            glow = p
        elif t < 0.72:
            press = 1.0
            # Subtle breathing glow while held
            glow = 0.92 + 0.08 * math.sin((t - 0.32) / 0.40 * math.pi * 2.0)
        elif t < 0.86:
            p = 1.0 - ease_in_out((t - 0.72) / 0.14)
            press = p
            glow = p
        else:
            press = 0.0
            glow = 0.0

        fr = build_frame(
            base_rgb,
            base_arr,
            ctrl_body_mask,
            left_body_mask,
            ctrl_legend,
            left_legend,
            under_tight,
            under_wide,
            press,
            glow,
        )
        if i == 24:
            fr.save(PEAK_PREVIEW, "PNG")
        frames.append(fr.resize(out_size, Image.Resampling.LANCZOS).convert("P", palette=Image.Palette.ADAPTIVE, colors=224))

    PUBLIC_GIF.parent.mkdir(parents=True, exist_ok=True)
    DESKTOP_GIF.parent.mkdir(parents=True, exist_ok=True)

    frames[0].save(
        PUBLIC_GIF,
        save_all=True,
        append_images=frames[1:],
        duration=56,
        loop=0,
        optimize=True,
    )
    frames[0].save(
        DESKTOP_GIF,
        save_all=True,
        append_images=frames[1:],
        duration=56,
        loop=0,
        optimize=True,
    )
    print(f"Generated photorealistic hotkey GIF: {PUBLIC_GIF} ({PUBLIC_GIF.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
