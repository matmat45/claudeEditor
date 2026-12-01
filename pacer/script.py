"""Script and transcript parsing.

The directed script is the markdown the user feeds Gemini TTS: blocks like

    **2.4 · B**
    > style: <direction>
    ```
    <Darija text>
    ```

The transcript is an AI Studio export (Gemini transcription) with word-level timestamps (0.1 s resolution).
"""
import re, json

BLOCK_RE = re.compile(r"\*\*(\d+\.\d+) · (\w)\*\*\n> style: (.*?)\n```\n(.*?)\n```", re.S)


def parse_blocks(md):
    """[(block_id, style_family, style_text, spoken_text)]"""
    return BLOCK_RE.findall(md)


def scenes_from_md(md):
    """[(scene_number, title)] from '## Scene N: Title' headings"""
    return [(int(n), t.strip()) for n, t in re.findall(r"^## Scene (\d+): (.+)$", md, re.M)]


def norm(w):
    """loose Arabic normalisation for matching script <-> transcript"""
    w = re.sub(r'[ً-ْـ]', '', w)
    w = re.sub(r'[إأآا]', 'ا', w)
    w = w.replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
    return re.sub(r'[^\w]', '', w)


def toks(s):
    return [norm(x) for x in s.replace('<short pause>', ' ').replace('-', ' ').split() if norm(x)]


def letters(w):
    """only Arabic letters (drops punctuation such as ، ؟ and digits)"""
    return re.sub(r'[^ء-ي]', '', w)


def gemini_export_words(path):
    """AI Studio prompt export (list-shaped JSON) -> [(start, end, word)].
    The transcription response sits at [13][0][1][29][0][22][2] as [word, [s, ns], [s, ns]]."""
    d = json.load(open(path, encoding='utf-8'))
    ws = d[13][0][1][29][0][22][2]

    def t(x):
        if not x:
            return 0.0
        s = float(x[0]) if len(x) > 0 and x[0] else 0.0
        n = x[1] if len(x) > 1 and x[1] else 0
        return s + n / 1e9
    return [(t(w[1]), t(w[2]), w[0]) for w in ws]


def write_words_tsv(words, path):
    with open(path, 'w', encoding='utf-8') as f:
        for a, b, w in words:
            f.write(f"{a:.3f}\t{b:.3f}\t{w}\n")
