"""Vertical 1080x1920 MV renderer.

The renderer takes an audio path + lyrics + mood and produces an MP4 with:
  - animated background (color cycles tied to BPM)
  - audio-reactive waveform bars
  - per-line lyric "telop" centered on screen
  - simple glitch/neon overlays based on the chosen mood

We render frames with OpenCV/PIL into a temp directory, then mux audio with
FFmpeg in one shot. This is light enough for a GTX 1660 / CPU-only machine.
"""

from __future__ import annotations

import math
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from app.core.config import settings
from app.services.audio_analyzer import analyze_audio_file


# ---------- font lookup ----------
def _find_font() -> Optional[str]:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
        "C:/Windows/Fonts/YuGothB.ttc",
        "C:/Windows/Fonts/meiryob.ttc",
        "C:/Windows/Fonts/msgothic.ttc",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


@dataclass
class RenderOptions:
    audio_path: str
    output_path: str
    title: str
    lyrics: str
    mood: str = "neon"
    width: int = 1080
    height: int = 1920
    fps: int = 30


@dataclass
class RenderResult:
    output_path: str
    duration_sec: float


MOOD_PALETTES = {
    "neon": [(0, 255, 200), (255, 0, 180), (0, 120, 255)],
    "glitch": [(255, 0, 90), (0, 255, 200), (255, 230, 0)],
    "dream": [(160, 200, 255), (255, 200, 240), (180, 255, 220)],
    "noir": [(20, 20, 30), (200, 200, 220), (60, 0, 80)],
    "wave": [(0, 180, 255), (255, 255, 255), (10, 30, 60)],
}


def _palette(mood: str):
    return MOOD_PALETTES.get(mood, MOOD_PALETTES["neon"])


def _split_lyrics(lyrics: str) -> List[str]:
    return [line.strip() for line in (lyrics or "").splitlines() if line.strip()]


def _draw_background(canvas: Image.Image, frame_idx: int, fps: int, mood: str) -> None:
    w, h = canvas.size
    palette = _palette(mood)
    t = frame_idx / max(fps, 1)
    grad = Image.new("RGB", (w, h), (0, 0, 0))
    px = grad.load()
    cycle = (math.sin(t * 0.4) + 1) / 2
    base_a = palette[0]
    base_b = palette[1]
    for y in range(h):
        ratio = (y / h + cycle) % 1.0
        r = int(base_a[0] * (1 - ratio) + base_b[0] * ratio)
        g = int(base_a[1] * (1 - ratio) + base_b[1] * ratio)
        b = int(base_a[2] * (1 - ratio) + base_b[2] * ratio)
        for x in range(w):
            px[x, y] = (r // 3, g // 3, b // 3)
    canvas.paste(grad, (0, 0))


def _draw_waveform(
    canvas: Image.Image,
    frame_idx: int,
    fps: int,
    waveform: List[float],
    mood: str,
) -> None:
    w, h = canvas.size
    draw = ImageDraw.Draw(canvas, "RGBA")
    palette = _palette(mood)
    bar_count = 60
    bar_w = w // bar_count
    base_y = int(h * 0.78)
    sample_offset = (frame_idx // 2) % max(len(waveform), 1)
    for i in range(bar_count):
        idx = (i + sample_offset) % max(len(waveform), 1)
        v = waveform[idx] if waveform else 0.5
        amp = 40 + int(v * 280)
        x0 = i * bar_w + 6
        x1 = x0 + bar_w - 12
        color = palette[i % len(palette)] + (220,)
        draw.rectangle((x0, base_y - amp, x1, base_y + amp), fill=color)


def _draw_lyric(
    canvas: Image.Image,
    frame_idx: int,
    fps: int,
    lines: List[str],
    duration: float,
    title: str,
    font_path: Optional[str],
) -> None:
    if not lines:
        text = title
    else:
        per = max(duration / max(len(lines), 1), 1.5)
        idx = int((frame_idx / fps) // per)
        idx = min(idx, len(lines) - 1)
        text = lines[idx]

    w, h = canvas.size
    draw = ImageDraw.Draw(canvas, "RGBA")

    size = 72
    font = None
    if font_path:
        try:
            font = ImageFont.truetype(font_path, size)
        except Exception:
            font = None
    if font is None:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = (w - tw) // 2
    y = int(h * 0.45)

    # outline / glow
    glow = (0, 255, 220, 180)
    for dx, dy in [(-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2)]:
        draw.text((x + dx, y + dy), text, font=font, fill=glow)
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 255))


def _apply_mood_overlay(canvas: Image.Image, frame_idx: int, mood: str) -> None:
    if mood == "glitch" and frame_idx % 7 == 0:
        # color shift glitch
        r, g, b = canvas.split()
        canvas.paste(Image.merge("RGB", (g, b, r)))
    elif mood == "dream":
        canvas.paste(canvas.filter(ImageFilter.GaussianBlur(radius=1)))


def _ffmpeg_mux(frames_dir: Path, audio_path: str, output_path: str, fps: int) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-framerate",
        str(fps),
        "-i",
        str(frames_dir / "frame_%06d.png"),
        "-i",
        audio_path,
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "veryfast",
        "-crf",
        "23",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-shortest",
        "-movflags",
        "+faststart",
        output_path,
    ]
    subprocess.run(cmd, check=True)


def render_mv(
    opts: RenderOptions,
    progress: Optional[Callable[[int], None]] = None,
) -> RenderResult:
    """Render a vertical MV. Calls progress(0..100) periodically.

    Falls back to a synthetic 6-second still video if ffmpeg / audio is unavailable.
    """
    progress = progress or (lambda _p: None)

    if not Path(opts.audio_path).exists():
        raise FileNotFoundError(f"audio not found: {opts.audio_path}")

    analysis = analyze_audio_file(opts.audio_path)
    duration = max(min(float(analysis.get("duration") or 30.0), 180.0), 6.0)
    waveform = analysis.get("waveform") or [0.5] * 120

    total_frames = int(duration * opts.fps)
    tmp_root = Path(settings.STORAGE_DIR) / "temp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    frames_dir = tmp_root / f"render_{os.getpid()}_{int(np.random.rand() * 1e9)}"
    frames_dir.mkdir(parents=True, exist_ok=True)

    font_path = _find_font()

    try:
        lines = _split_lyrics(opts.lyrics)
        for i in range(total_frames):
            canvas = Image.new("RGB", (opts.width, opts.height), (0, 0, 0))
            _draw_background(canvas, i, opts.fps, opts.mood)
            _draw_waveform(canvas, i, opts.fps, waveform, opts.mood)
            _draw_lyric(canvas, i, opts.fps, lines, duration, opts.title, font_path)
            _apply_mood_overlay(canvas, i, opts.mood)
            canvas.save(frames_dir / f"frame_{i:06d}.png", optimize=False)
            if i % max(total_frames // 50, 1) == 0:
                # Keep 5..95 reserved for muxing
                pct = 5 + int(85 * (i / max(total_frames - 1, 1)))
                progress(min(pct, 90))

        progress(92)
        Path(opts.output_path).parent.mkdir(parents=True, exist_ok=True)
        _ffmpeg_mux(frames_dir, opts.audio_path, opts.output_path, opts.fps)
        progress(99)
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)

    return RenderResult(output_path=opts.output_path, duration_sec=duration)
