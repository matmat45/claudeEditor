"""Voice chain (user's blind pick "C", round 4; gate removed in round 6).

1 no gate: pauses arrive cleaned by clean.py (a gate chattered on word tails and turned inhale leftovers into blips)
2 HPF 75 Hz (12 dB/oct) + presence +1 dB @ 4.5 kHz + high shelf -3 dB @ 12 kHz (Gemini TTS is 24 kHz: everything above
  12 kHz is RVC-invented "air") + de-ess + gentle 2:1 compression
3 subtle even-harmonic saturation, 2x oversampled (~0.85 % THD at -6 dBFS, < 0.1 % at speech level)
4 [optional booth: faint early reflections, -22 dB; rejected by the user in favour of a dry chain]
5 one continuous room tone under everything (pink-ish, slight low rumble, -66 dBFS RMS)
6 48 kHz / 24-bit, loudness matched to the input render
Parameters are recorded in CHAIN below and copied into the session package.
"""
import json, os, subprocess, tempfile
import numpy as np, soundfile as sf

CHAIN = dict(
    ffmpeg="highpass=f=75:poles=2,equalizer=f=4500:t=q:w=0.8:g=1,highshelf=f=12000:g=-3,deesser=i=0.35:m=0.5:f=0.5,"
           "acompressor=threshold=-24dB:ratio=2:attack=12:release=160:makeup=1.6",
    saturation=dict(k=0.6, bias=0.05, oversample=2),
    booth=None,
    room_tone=dict(level_dbfs=-66, seed=11, shape="1/sqrt(f) * (1 + 1.5/(1+(f/120)^2)) * 1/(1+(f/9000)^4)"),
    out=dict(sr=48000, subtype='PCM_24', loudness='match input'),
)


def chain(inp, outp, booth=False):
    from scipy.signal import resample_poly, butter, sosfilt
    import pyloudnorm as pyln
    y, sr = sf.read(inp)
    with tempfile.TemporaryDirectory() as td:
        a, b = os.path.join(td, 'in.wav'), os.path.join(td, 'eq.wav')
        sf.write(a, y, sr, subtype='FLOAT')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a, '-af', CHAIN['ffmpeg'], '-c:a', 'pcm_f32le', b], check=True)
        y, _ = sf.read(b)
    u = resample_poly(y, 2, 1); k = CHAIN['saturation']['k']; bb = CHAIN['saturation']['bias']
    s = (np.tanh(k * (u + bb)) - np.tanh(k * bb)) / k; y = resample_poly(s, 1, 2)[:len(y)]
    if booth:
        rng = np.random.default_rng(3); L = int(0.2 * sr); ir = np.zeros(L)
        for d, gn in [(2.1, .30), (3.4, .24), (4.9, .20), (6.6, .15), (8.3, .12), (10.7, .09), (13.9, .07)]:
            ir[int(d / 1000 * sr)] += gn * rng.choice([-1, 1])
        t = np.arange(L) / sr; tail = rng.standard_normal(L) * np.exp(-6.9 * t / 0.12) * 0.05; tail[:int(.012 * sr)] = 0; ir += tail
        ir = sosfilt(butter(2, 6000, 'low', fs=sr, output='sos'), ir)
        wet = np.convolve(y, ir)[:len(y)]; wet *= np.sqrt(np.mean(y ** 2) / np.mean(wet ** 2)) * 10 ** (-22 / 20); y = y + wet
    rng = np.random.default_rng(CHAIN['room_tone']['seed']); n = len(y)
    w = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / sr); f[0] = 1
    shape = 1 / np.sqrt(f) * (1 + 1.5 / (1 + (f / 120) ** 2)) * (1 / (1 + (f / 9000) ** 4)); rt = np.fft.irfft(w * shape, n)
    rt *= 10 ** (CHAIN['room_tone']['level_dbfs'] / 20) / np.sqrt(np.mean(rt ** 2)); y = y + rt
    from math import gcd
    g = gcd(48000, sr)
    y48 = resample_poly(y, 48000 // g, sr // g)
    y0, _ = sf.read(inp); tgt = pyln.Meter(sr).integrated_loudness(y0); m = pyln.Meter(48000)
    y48 = y48 * 10 ** ((tgt - m.integrated_loudness(y48)) / 20)
    sf.write(outp, np.clip(y48, -1, 1), 48000, subtype='PCM_24')
    return outp
