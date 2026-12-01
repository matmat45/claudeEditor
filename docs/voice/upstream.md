# Upstream guidance (TTS script and RVC)

Problems are cheaper to prevent than to repair. Offer these to the user when relevant; they own the upstream tools.

## Gemini TTS script
- **Spacing between items needs punctuation in the script.** "فلوس ولا كود بنكي ولا تدخل لشي رابط" came out as one
  unbroken phrase; editing cannot open gaps that are not there. Use commas or `<short pause>` where items must be heard
  one by one.
- **Words that run together** (no dip at all, e.g. "فتيليفونهم غير"): if a beat is wanted there, put a comma in the line
  and regenerate it; the splice-in is cleaner than a faded pause.
- **`<short pause>` works** (three tags gave real 0.8–1.6 s beats).
- **Directed pace is followed loosely**: "slow, deliberate" blocks came out at baseline speed. Expect to re-pace; do not
  rely on direction alone for timing.
- **Numbers**: digits are read in MSA (fine for news-style Darija); write them out if a reading sounds off.
- **Phrase-final devoicing** (whispered last syllables) is a TTS habit; harmless now that the aligner protects words.

## RVC v2
- **`protect`** (default 0.33; lower = more protection, 0.5 = off) controls how much breaths and voiceless consonants are
  left unconverted. Lower values avoid robotic/metallic breaths and hums (seen as artifacts in r5/r7).
- Output sample rate follows the model (40k here). Everything above 12 kHz is invented when the TTS is 24 kHz.
- A breath detector/remover upstream is optional now that breaths are removed reliably; if wanted, `respiro-en`
  (Hugging Face, a breath detector from TTS breath-detection research) could be tested against the user's marks
  (loads a pickle: load safely).

## Takes and files
- One continuous take per voiceover is fine; per-line clips would make pacing an assembly job (also fine).
- Keep the transcription export with the take (it gives the coarse block windows for the aligner).
