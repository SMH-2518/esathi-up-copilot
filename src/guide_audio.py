"""Local speech synthesis for browsers without a compatible voice.

The native synthesizer is process-global. Each bounded request runs in a
short-lived child, with plain UTF-8 on stdin and no transcript on disk.
"""
import ctypes as c
from concurrent.futures import Future
from hashlib import sha256
import io
import subprocess
import sys
import threading
import wave
from pathlib import Path

VOICES = {"en": "en", "hi": "hi", "bho": "hi", "awa": "hi", "ur": "ur"}
_slots = threading.BoundedSemaphore(2)
_pending = {}
_lock = threading.Lock()


def render_chunk(text, lang):
    # Only simultaneous identical requests share a worker. No completed audio or
    # prompt survives in the map, including when synthesis fails.
    key = (lang, sha256(text.encode()).digest())
    with _lock:
        job = _pending.get(key)
        owner = job is None
        if owner:
            job = _pending[key] = Future()
    if not owner:
        return job.result(timeout=8)
    try:
        data = _render(text, lang)
        job.set_result(data)
        return data
    except Exception as exc:
        job.set_exception(exc)
        raise
    finally:
        with _lock:
            _pending.pop(key, None)


def _render(text, lang):
    if not _slots.acquire(timeout=1.2):
        raise TimeoutError("Speech busy")
    try:
        result = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), VOICES[lang]],
            input=text.encode("utf-8"), capture_output=True, timeout=6, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if not result.stdout.startswith(b"RIFF") or len(result.stdout) < 100:
            raise ValueError("No speech")
        return result.stdout
    finally:
        _slots.release()


def _synthesize(text, voice):
    from espeakng_loader import get_data_path, load_library

    engine = load_library()
    # AUDIO_OUTPUT_SYNCHRONOUS and espeakINITIALIZE_DONT_EXIT.
    rate = engine.espeak_Initialize(2, 0, str(Path(get_data_path()).parent).encode(), 0x8000)
    if rate <= 0 or engine.espeak_SetVoiceByName(voice.encode()) != 0:
        raise RuntimeError("Voice unavailable")
    samples = bytearray()

    @c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_int, c.c_void_p)
    def collect(data, count, events):
        if data and count > 0:
            if len(samples) + count * 2 > rate * 2 * 55:
                return 1
            samples.extend(c.string_at(data, count * 2))
        return 0

    engine.espeak_SetSynthCallback(collect)
    engine.espeak_SetParameter(1, 152, 0)
    engine.espeak_Synth.argtypes = [c.c_char_p, c.c_size_t, c.c_uint, c.c_int, c.c_uint,
                                   c.c_uint, c.c_void_p, c.c_void_p]
    # espeakCHARS_UTF8 only. No SSML, embedded phonemes or external audio.
    if engine.espeak_Synth(text, len(text) + 1, 0, 1, 0, 1, None, None) != 0 or not samples:
        raise RuntimeError("Synthesis failed")
    audio = io.BytesIO()
    with wave.open(audio, "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", ""))
        wav.writeframes(samples)
    return audio.getvalue()


if __name__ == "__main__":
    sys.stdout.buffer.write(_synthesize(sys.stdin.buffer.read(1200), sys.argv[1]))
