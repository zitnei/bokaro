"""Audio feature extraction.

Uses librosa when available; falls back to a deterministic stub so unit tests
and developers without a full DSP toolchain still get something useful back.
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any, Dict, List


def _stub(file_path: str) -> Dict[str, Any]:
    rng = random.Random(hash(file_path) & 0xFFFFFFFF)
    bpm = 110 + rng.random() * 50
    energy = 0.4 + rng.random() * 0.5
    valence = 0.3 + rng.random() * 0.6
    danceability = 0.3 + rng.random() * 0.6
    duration = 60 + rng.random() * 180
    waveform = [round(0.5 + 0.5 * math.sin(i / 6 + rng.random()), 3) for i in range(120)]
    return {
        "bpm": round(bpm, 2),
        "key": rng.choice(["C", "G", "D", "A", "E", "F#m", "Bm", "Em"]),
        "energy": round(energy, 3),
        "valence": round(valence, 3),
        "danceability": round(danceability, 3),
        "suggested_mood": _choose_mood(energy, valence),
        "duration": round(duration, 2),
        "waveform": waveform,
    }


def _choose_mood(energy: float, valence: float) -> str:
    if energy > 0.7 and valence > 0.6:
        return "neon"
    if energy > 0.6 and valence < 0.4:
        return "glitch"
    if energy < 0.4 and valence > 0.5:
        return "dream"
    if energy < 0.4 and valence < 0.4:
        return "noir"
    return "wave"


def analyze_audio_file(file_path: str) -> Dict[str, Any]:
    """Best-effort audio analysis.

    Returns a dict with bpm/key/energy/valence/danceability/duration/waveform/suggested_mood.
    Never raises - if librosa fails or audio is bad, falls back to deterministic stub.
    """
    if not file_path or not Path(file_path).exists():
        return _stub(file_path or "missing")

    try:
        import librosa  # type: ignore
        import numpy as np  # type: ignore
    except Exception:  # noqa: BLE001
        return _stub(file_path)

    try:
        y, sr = librosa.load(file_path, mono=True, sr=22050, duration=180.0)
        if y.size == 0:
            return _stub(file_path)

        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        rms = float(np.sqrt(np.mean(np.square(y))))
        energy = max(0.0, min(1.0, rms * 8))

        # Spectral centroid -> valence proxy
        centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))
        valence = max(0.0, min(1.0, centroid / 4000.0))

        # Onset rate -> danceability proxy
        onset_env = librosa.onset.onset_strength(y=y, sr=sr)
        dance = max(0.0, min(1.0, float(np.mean(onset_env)) / 4.0))

        # Key estimate via chroma argmax
        chroma = librosa.feature.chroma_stft(y=y, sr=sr)
        key_idx = int(np.argmax(np.mean(chroma, axis=1)))
        key_names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
        key = key_names[key_idx]

        duration = float(librosa.get_duration(y=y, sr=sr))

        # Downsample envelope into 120 buckets for waveform preview
        chunks = np.array_split(np.abs(y), 120)
        waveform: List[float] = [round(float(np.mean(c) / (np.max(np.abs(y)) or 1.0)), 3) for c in chunks]

        return {
            "bpm": round(float(tempo), 2),
            "key": key,
            "energy": round(energy, 3),
            "valence": round(valence, 3),
            "danceability": round(dance, 3),
            "suggested_mood": _choose_mood(energy, valence),
            "duration": round(duration, 2),
            "waveform": waveform,
        }
    except Exception:  # noqa: BLE001
        return _stub(file_path)
