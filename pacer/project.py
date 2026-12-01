"""Project layout and shared audio features.

projects/<name>/
  project.json        source refs (Drive ids), script path, review desk URL, current version
  script/             the directed TTS script (.md) and the Gemini transcript export
  data/               analysis results (text/JSON, committed): words.tsv, map.json, words_aligned.json, clicks.json,
                      clean_zones.json, declick.json
  edits/              decision lists edits_vN.json (committed, the creative record)
  renders/            render logs *.log.json (committed); audio *.wav (git-ignored, regenerable)
  rounds/             review feedback exports, round metadata (committed)
  session/            the editor-agent session package (JSON committed; audio lives in Drive)
  .cache/             source audio + numeric caches (git-ignored)
"""
import json, os, functools
import numpy as np, soundfile as sf

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = 0.005  # analysis hop (s)


class Project:
    def __init__(self, name):
        self.name = name
        self.root = os.path.join(REPO, 'projects', name)
        self.meta = json.load(open(self.p('project.json')))
        os.makedirs(self.p('.cache'), exist_ok=True)

    def p(self, *parts):
        return os.path.join(self.root, *parts)

    # ---- files ----
    @property
    def source_path(self):
        return self.p('.cache', 'source.wav')

    @property
    def script_path(self):
        return self.p(self.meta['script'])

    def data(self, name):
        return self.p('data', name)

    def load(self, name):
        return json.load(open(self.data(name)))

    def save(self, name, obj, indent=0):
        json.dump(obj, open(self.data(name), 'w'), ensure_ascii=False, indent=indent)

    def cache(self, name):
        return self.p('.cache', name)

    def render(self, name):
        return self.p('renders', name)

    # ---- audio ----
    @functools.lru_cache(None)
    def take(self):
        """original take as float64 (never modified)"""
        if not os.path.exists(self.source_path):
            raise FileNotFoundError(f"{self.source_path} missing: run `python -m pacer fetch {self.name}`")
        y, sr = sf.read(self.source_path)
        return y.astype(np.float64), sr

    @functools.lru_cache(None)
    def db(self):
        """frame level (dB) of the original take, 20 ms window, 5 ms hop"""
        import librosa
        y, sr = self.take()
        return 20 * np.log10(librosa.feature.rms(y=y, frame_length=int(sr * .02), hop_length=int(sr * H))[0] + 1e-9)

    @functools.lru_cache(None)
    def voiced(self):
        """per-frame voicing (Praat autocorrelation pitch, 70-350 Hz), cached"""
        c = self.cache('voiced.npy')
        if os.path.exists(c):
            return np.load(c)
        import parselmouth
        y, sr = self.take()
        p = parselmouth.Sound(y, sr).to_pitch_ac(time_step=H, pitch_floor=70, pitch_ceiling=350)
        f0 = p.selected_array['frequency']
        v = np.zeros(len(self.db()), bool)
        for t, f in zip(p.xs(), f0):
            k = int(round(t / H))
            if f > 0 and k < len(v):
                v[k] = True
        np.save(c, v)
        return v

    def transcript_words(self):
        """Gemini transcript words: [(start, end, word)] (0.1 s resolution; used only for coarse block windows and letters)"""
        W = [l.rstrip('\n').split('\t') for l in open(self.data('words.tsv'), encoding='utf-8')]
        return [(float(a), float(b), w) for a, b, w in W]
