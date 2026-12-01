"""pacer: the voice stage. Re-pacing, cleaning and treatment of an AI voiceover (Gemini TTS -> RVC).

Pipeline (per project, see docs/workflow.md, stage 1):
  fetch -> transcript -> analyze -> align -> prepare (clicks + pause cleaning) -> render -> chain -> check -> round -> session

Everything is non-destructive: the source take is never modified; decisions live as JSON in projects/<name>/,
audio renders are regenerable caches. The voice session (session/) is the picture stage's input.
Scoring was removed from this toolkit (six rejected sketches, docs/sound/score-attempts-2026.md): sound is designed
with the picture now.
"""
__version__ = "0.2.0"
