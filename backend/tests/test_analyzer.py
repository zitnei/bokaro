"""Audio analyzer fallback tests."""

from app.services.audio_analyzer import analyze_audio_file


def test_analyze_missing_file_returns_stub():
    res = analyze_audio_file("/no/such/file.mp3")
    for k in ("bpm", "key", "energy", "valence", "danceability", "suggested_mood", "duration", "waveform"):
        assert k in res
    assert isinstance(res["waveform"], list) and len(res["waveform"]) == 120
