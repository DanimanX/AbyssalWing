"""Render VGM register streams offline with Game Music Emu 0.6.4."""
import ctypes as ct
import ctypes.util
import os
from pathlib import Path
import struct

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
SR = 44100
lib = ct.CDLL(os.environ.get("GME_LIBRARY") or ctypes.util.find_library("gme") or "libgme.so")
ptr = ct.c_void_p
for name, args in {
    "gme_open_data": [ct.c_char_p, ct.c_long, ct.POINTER(ptr), ct.c_int],
    "gme_start_track": [ptr, ct.c_int],
    "gme_play": [ptr, ct.c_int, ptr],
    "gme_ignore_silence": [ptr, ct.c_int],
    "gme_set_autoload_playback_limit": [ptr, ct.c_int],
    "gme_delete": [ptr],
}.items():
    func = getattr(lib, name)
    func.argtypes = args
    func.restype = ct.c_char_p if name in ("gme_open_data", "gme_start_track", "gme_play") else None


def check(err):
    if err:
        raise RuntimeError(err.decode())


def render(data):
    samples, _, loop = struct.unpack_from("<III", data, 24)
    if data[:4] != b"Vgm " or not 0 < samples <= 240*SR or loop > samples:
        raise ValueError("Invalid VGM duration or header")
    emu = ptr()
    check(lib.gme_open_data(data, len(data), ct.byref(emu), SR))
    try:
        lib.gme_ignore_silence(emu, 1)
        lib.gme_set_autoload_playback_limit(emu, 0)
        check(lib.gme_start_track(emu, 0))
        pcm = np.empty((samples, 2), dtype=np.int16)
        for i in range(0, samples, SR):
            block = pcm[i:i+SR]
            check(lib.gme_play(emu, block.size, block.ctypes.data))
        return pcm.mean(axis=1)/32768
    finally:
        lib.gme_delete(emu)


def master(audio, path, boost=1.45, loop_start=0):
    # Gentle low shelf and band-limit before 2:1 decimation.
    n = 1 << (len(audio)-1).bit_length()
    f = np.fft.rfftfreq(n, 1/SR)
    response = (1 + (boost-1)/(1+(f/195)**4)) * np.clip((10600-f)/2500, 0, 1)
    response *= np.clip((f-22)/16, 0, 1)
    sig = np.fft.irfft(np.fft.rfft(audio, n)*response, n)[:len(audio):2]
    rms = np.sqrt(np.mean(sig**2))
    if rms < 1e-5:
        raise ValueError(f"Empty render: {path}")
    sig = .84*np.tanh(sig*(.36/rms))
    fade = np.linspace(0, 1, 90)
    sig[:90] *= fade
    if loop_start > 0:
        i = round(loop_start*SR/2)
        sig[-90:] += fade*(sig[i]-sig[-1])
    else:
        sig[-90:] *= fade[::-1]
    # Vorbis can overshoot on strong square-wave transients. Check the
    # decoded samples and trim the source only when the peak needs headroom.
    for _ in range(4):
        sf.write(path, np.clip(sig, -.89, .89), SR//2, subtype="VORBIS")
        peak = np.max(np.abs(sf.read(path, dtype="float32")[0]))
        if peak <= .95:
            return
        sig *= .86/peak
    raise RuntimeError(f"Unable to limit decoded peak: {path}")
