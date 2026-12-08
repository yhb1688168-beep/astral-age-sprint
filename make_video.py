#!/usr/bin/env python3
"""Astral Age Sprint — procedural video generator.

Makes a 36-second vertical (1080x1920) 80s New Age space magic fantasy
pilot, entirely from code: nebula skies, chrome geometry, glowing sigils,
synth pads, and one hooded traveller who appears in the first shot and
is remembered by the last. No borrowed footage, art or music.

Frames are rendered at 720x1280 with numpy + PIL and upscaled by ffmpeg.
Run:  python3 make_video.py   (writes frames to /tmp/astral-frames,
then encodes video.mp4 and pad.wav in this directory)
"""
import math
import os
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280
FPS = 24
DUR = 36
NFRAMES = FPS * DUR
FRAMES_DIR = "/tmp/astral-frames"
OUT = os.path.dirname(os.path.abspath(__file__))

rng = np.random.default_rng(7)

# ---------------------------------------------------------------- sky base
def make_sky():
    """One static nebula sky: deep violet gradient + soft coloured blobs."""
    top = np.array([16, 6, 48], dtype=float)
    mid = np.array([72, 20, 110], dtype=float)
    bot = np.array([12, 60, 90], dtype=float)
    y = np.linspace(0, 1, H)[:, None]
    base = top * (1 - y) + mid * np.sin(y * math.pi) + bot * y
    base = np.repeat(base[:, None, :], W, axis=1)
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    blobs = Image.new("RGB", (W, H), (0, 0, 0))
    bd = ImageDraw.Draw(blobs)
    palette = [(255, 80, 180), (120, 60, 255), (40, 200, 220),
               (255, 140, 90), (90, 255, 190)]
    for i in range(14):
        cx, cy = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(90, 260)
        c = palette[i % len(palette)]
        bd.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7], fill=c)
    blobs = blobs.filter(ImageFilter.GaussianBlur(90))
    img = Image.blend(img, Image.fromarray(
        np.clip(np.asarray(img, float) * 0.55 +
                np.asarray(blobs, float) * 0.45, 0, 255).astype(np.uint8)), 1.0)
    return img

SKY = make_sky()

# Stars: fixed positions, per-star phase for twinkling.
STAR_X = rng.uniform(0, W, 240)
STAR_Y = rng.uniform(0, H, 240)
STAR_R = rng.uniform(0.6, 2.4, 240)
STAR_P = rng.uniform(0, 2 * math.pi, 240)

# ---------------------------------------------------------------- helpers
def glow_circle(draw, cx, cy, r, color, width=4):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=width)

def sigil(draw, cx, cy, r, color, t, spokes=8):
    """A glowing rune ring: circles, spokes and small triangles."""
    glow_circle(draw, cx, cy, r, color, 5)
    glow_circle(draw, cx, cy, r * 0.72, color, 3)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes + t * 0.15
        x1, y1 = cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a)
        x2, y2 = cx + r * math.cos(a), cy + r * math.sin(a)
        draw.line([x1, y1, x2, y2], fill=color, width=3)
    for k in range(4):
        a = 2 * math.pi * k / 4 + t * 0.1 + 0.4
        px, py = cx + r * 0.86 * math.cos(a), cy + r * 0.86 * math.sin(a)
        s = 10
        draw.polygon([(px, py - s), (px + s, py + s), (px - s, py + s)],
                     outline=color, width=2)

def chrome_pyramid(draw, cx, base_y, w, h, t):
    """A faceted chrome pyramid: light face, dark face, bright edge."""
    apex = (cx, base_y - h)
    left = (cx - w / 2, base_y)
    right = (cx + w / 2, base_y)
    draw.polygon([apex, left, (cx, base_y)], fill=(200, 215, 235))
    draw.polygon([apex, (cx, base_y), right], fill=(70, 80, 110))
    draw.line([apex, left], fill=(255, 255, 255), width=3)
    draw.line([apex, right], fill=(140, 240, 255), width=3)
    draw.line([left, right], fill=(190, 200, 220), width=2)

def traveller(draw, cx, base_y, scale, t, arm_up=False):
    """Hooded traveller silhouette, dark violet with a cyan rim light."""
    s = scale
    cloak = [(cx - 34 * s, base_y), (cx - 26 * s, base_y - 150 * s),
             (cx - 12 * s, base_y - 185 * s), (cx + 12 * s, base_y - 185 * s),
             (cx + 26 * s, base_y - 150 * s), (cx + 34 * s, base_y)]
    draw.polygon(cloak, fill=(18, 8, 38))
    draw.ellipse([cx - 20 * s, base_y - 225 * s, cx + 20 * s, base_y - 185 * s],
                 fill=(18, 8, 38))
    draw.polygon([(cx - 20 * s, base_y - 205 * s), (cx, base_y - 245 * s),
                  (cx + 20 * s, base_y - 205 * s)], fill=(18, 8, 38))
    # face shadow with two faint glowing eyes
    draw.ellipse([cx - 9 * s, base_y - 208 * s, cx + 9 * s, base_y - 196 * s],
                 fill=(6, 2, 16))
    draw.ellipse([cx - 6 * s, base_y - 204 * s, cx - 2 * s, base_y - 200 * s],
                 fill=(120, 240, 255))
    draw.ellipse([cx + 2 * s, base_y - 204 * s, cx + 6 * s, base_y - 200 * s],
                 fill=(120, 240, 255))
    # rim light on the cloak's right edge
    draw.line([(cx + 26 * s, base_y - 150 * s), (cx + 34 * s, base_y)],
              fill=(120, 240, 255), width=3)
    # staff with a glowing tip
    sx = cx + 40 * s
    draw.line([(sx, base_y), (sx, base_y - 200 * s)], fill=(60, 50, 90), width=4)
    glow = 90 + 40 * math.sin(t * 3)
    draw.ellipse([sx - glow * 0.12, base_y - 200 * s - glow * 0.12,
                  sx + glow * 0.12, base_y - 200 * s + glow * 0.12],
                 fill=(150, 240, 255))
    if arm_up:
        draw.line([(cx + 10 * s, base_y - 170 * s), (sx, base_y - 190 * s)],
                  fill=(18, 8, 38), width=8)

def ridge(draw, y, color=(10, 6, 30)):
    pts = [(0, H), (0, y + 40), (140, y), (320, y + 55), (520, y - 10),
           (W, y + 45), (W, H)]
    draw.polygon(pts, fill=color)

# ---------------------------------------------------------------- scenes
def frame(i):
    t = i / FPS
    img = SKY.copy()
    # slow breathing of the whole sky
    img = Image.blend(img, Image.new("RGB", (W, H), (8, 4, 24)),
                      0.06 + 0.04 * math.sin(t * 0.5))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # stars
    for x, y, r, p in zip(STAR_X, STAR_Y, STAR_R, STAR_P):
        a = 120 + int(110 * math.sin(t * 2 + p))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, max(0, a)))
    shot = int(t // 6)  # six 6-second shots
    if shot == 0:  # A: traveller on the ridge, sigil ring in the sky
        sigil(d, W // 2, 330, 150 + 12 * math.sin(t), (150, 240, 255), t)
        chrome_pyramid(d, 120, 1080, 150, 170, t)
        chrome_pyramid(d, 610, 1100, 190, 210, t)
        ridge(d, 1060)
        traveller(d, W // 2, 1065, 1.0, t)
    elif shot == 1:  # B: chrome gate, traveller walks through
        glow_circle(d, W // 2, 560, 260, (255, 120, 220), 6)
        glow_circle(d, W // 2, 560, 200, (150, 240, 255), 4)
        chrome_pyramid(d, 150, 1150, 170, 230, t)
        chrome_pyramid(d, 570, 1150, 170, 230, t)
        ridge(d, 1120)
        traveller(d, W // 2 + 60 * math.sin(t * 0.8), 1120, 0.85, t)
    elif shot == 2:  # C: crystal field, the glowing orb
        for cx, cw, ch in [(120, 90, 260), (260, 70, 190), (480, 110, 300),
                           (620, 80, 220)]:
            d.polygon([(cx - cw // 2, 1150), (cx, 1150 - ch),
                       (cx + cw // 2, 1150)], fill=(90, 220, 230))
            d.line([(cx, 1150 - ch), (cx - cw // 2, 1150)],
                   fill=(255, 255, 255), width=2)
        sigil(d, W // 2, 420, 110, (255, 180, 120), t, spokes=6)
        orb_r = 46 + 8 * math.sin(t * 2)
        d.ellipse([W // 2 - orb_r, 640 - orb_r, W // 2 + orb_r, 640 + orb_r],
                  fill=(255, 240, 180))
        ridge(d, 1150)
        traveller(d, W // 2 - 90, 1150, 0.9, t, arm_up=True)
    elif shot == 3:  # D: traveller holds the orb aloft
        sigil(d, W // 2, 300, 170 + 10 * math.sin(t * 1.5), (255, 120, 220), t)
        chrome_pyramid(d, 130, 1120, 160, 200, t)
        chrome_pyramid(d, 600, 1120, 160, 200, t)
        ridge(d, 1100)
        traveller(d, W // 2, 1100, 1.05, t, arm_up=True)
        orb_r = 34
        ox, oy = W // 2 + 55, 1100 - 200
        d.ellipse([ox - orb_r, oy - orb_r, ox + orb_r, oy + orb_r],
                  fill=(255, 240, 180))
    elif shot == 4:  # E: cliff vista, giant sigil in the sky
        sigil(d, W // 2, 380, 230 + 14 * math.sin(t * 0.8), (150, 240, 255), t,
              spokes=12)
        chrome_pyramid(d, 110, 1180, 200, 260, t)
        chrome_pyramid(d, 610, 1180, 200, 260, t)
        ridge(d, 1160)
        traveller(d, W // 2, 1160, 0.7, t)
    else:  # F: back on the ridge — the traveller, remembered by the last
        sigil(d, W // 2, 330, 165, (255, 200, 120), t)
        glow_circle(d, W // 2, 330, 195, (255, 200, 120), 3)
        chrome_pyramid(d, 120, 1080, 150, 170, t)
        chrome_pyramid(d, 610, 1100, 190, 210, t)
        ridge(d, 1060)
        traveller(d, W // 2, 1065, 1.0, t, arm_up=True)
    # glow pass: blur a copy of the overlay and composite both
    glow = ov.filter(ImageFilter.GaussianBlur(6))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    img = Image.alpha_composite(img, ov)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def make_pad(path):
    """Slow synth-pad chords: Am9 - Fmaj7 - Cmaj7 - G6, 9s each."""
    sr = 44100
    chords = [
        [110.00, 164.81, 196.00, 246.94, 261.63],   # A2 E3 G3 B3 C4
        [87.31, 174.61, 220.00, 261.63, 329.63],    # F2 F3 A3 C4 E4
        [130.81, 196.00, 246.94, 329.63, 392.00],   # C3 G3 B3 E4 G4
        [98.00, 196.00, 246.94, 293.66, 369.99],    # G2 G3 B3 D4 F#4
    ]
    total = sr * DUR
    sig = np.zeros(total)
    n = np.arange(sr * 9)
    env = np.minimum(1.0, n / (sr * 2.5)) * np.minimum(1.0, (sr * 9 - n) / (sr * 2.5))
    env = env ** 1.5
    for ci, chord in enumerate(chords):
        seg = np.zeros(sr * 9)
        for f in chord:
            seg += 0.16 * np.sin(2 * np.pi * f * n / sr)
            seg += 0.07 * np.sin(2 * np.pi * f * 1.005 * n / sr)  # detune shimmer
            seg += 0.05 * np.sin(2 * np.pi * f * 2 * n / sr)
        seg *= env * (0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * n / sr))
        sig[ci * sr * 9:(ci + 1) * sr * 9] += seg
    # simple echo for space
    echo = np.zeros_like(sig)
    delay = int(sr * 0.31)
    echo[delay:] = sig[:-delay] * 0.28
    sig = sig + echo
    sig = sig / np.max(np.abs(sig)) * 0.55
    stereo = np.stack([sig, sig], axis=1)
    pcm = (stereo * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

# ---------------------------------------------------------------- main
def main():
    os.makedirs(FRAMES_DIR, exist_ok=True)
    for i in range(NFRAMES):
        frame(i).save(os.path.join(FRAMES_DIR, f"frame{i:04d}.png"))
        if i % 120 == 0:
            print(f"frame {i}/{NFRAMES}")
    make_pad(os.path.join(OUT, "pad.wav"))
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-framerate", str(FPS),
        "-i", os.path.join(FRAMES_DIR, "frame%04d.png"),
        "-i", os.path.join(OUT, "pad.wav"),
        "-vf", "scale=1080:1920:flags=lanczos",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k", "-shortest",
        os.path.join(OUT, "video.mp4"),
    ], check=True)
    print("video.mp4 written")

if __name__ == "__main__":
    main()
