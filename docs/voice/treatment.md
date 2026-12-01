# Voice treatment: methods and thresholds

What the take needs after Gemini TTS → RVC v2, how `pacer` does it, and why each threshold has its value.
Measured on Ma-Indar (mono 40 kHz from an RVC 40k model).

## What a Gemini TTS → RVC take looks like
- Clean (no room noise), even level (loudness range ~4.5 LU), −19 LUFS, peaks ~−1 dBFS.
- **Floor**: −69 dBFS with a faint pitched buzz (lines around 126–166 Hz) — RVC, not a room.
- **Top end is synthetic**: Gemini renders at 24 kHz → nothing real above 12 kHz; RVC invents 12–20 kHz (a ~5 dB step at
  12 kHz, HF tracks the speech envelope). Reads as grainy "AI air".
- **Sub-bass**: 50–100 Hz ~13 dB above the 1–2 kHz band.
- **Inhales**: loud for breaths (peaks −29 to −46 dB), 0.15–0.4 s, often starting as the word fades (no silence between);
  some come out pitched/metallic or as a faint hum after RVC.
- **Whispered phrase endings**: the TTS devoices the last syllable of many phrases (الحقيقي، فالخريطة، كارط، الصفقة).
  Unvoiced, −30 to −40 dB, not hissy: acoustically like this voice's inhales.
- **Clicks**: ~35 digital clicks per 10 min in quiet context (0.5 ms spikes ~60 dB above the floor) plus ticks/blips.
- **Coarticulated word pairs**: some word boundaries have no dip at all (quietest point −30 dB).

## Word timestamps: what to trust for what
- **Gemini transcript export** (AI Studio JSON, `pacer transcript` → `data/words.tsv`): word times at 0.1 s resolution,
  with transcription errors (wrong words, not wrong pronunciation) and word ends that stretch over breaths and whispered
  endings. Good for: the pause map (`pacer analyze`: gaps < −40 dB ≥ 150 ms, 5 ms hop) and the coarse block windows
  (script ↔ transcript matched with difflib). **Never good enough to cut on**: four whispered endings were clipped
  when cleaning trusted it (r6, lesson 8), and a 0.1 s rounding once looked like a 4-sample shift over 362 s (lesson 16).
- **Forced alignment** of the *script* (not the transcript) inside each block window gives the word spans every cut,
  fade and clean must respect (below). The script is the truth for the words; the audio is the truth for the times.
- **Every edit lands in silence at a real word boundary**: renders log exact sample positions; `pacer check` verifies
  every word is copied sample-exact (or through PSOLA) after each render.

## Forced alignment (`pacer align`)
Meta MMS aligner (torchaudio `MMS_FA`, romanised with `uroman`), per script block with the transcript's block window.
Numbers become a wildcard token. Score < 0.5 = low confidence. Word spans are trimmed of silent edges ≥ 100 ms (`s_ac`,
`e_ac`). Validated: the word before every user-marked inhale ends before the inhale (7/7); it covers all 4 whispered
endings. Stop closures inside words measured ≤ 110 ms (median 20 ms, p95 70 ms).

## Pause cleaning (`pacer prepare` → `clean.py`)
Everything between words that is not part of a word is faded to silence (20 ms cosine ramps); the chain lays one
continuous room tone under the whole track. Removes inhales, ticks, blips, buzz and hum in one rule.
- **After the voice** (first 0.3 s): an event stays with the word if peak > −27.5 dB, or 4–9 kHz hiss > 0.45 in any 40 ms
  slice (> −40 dB), or peak > −31 dB and the word ends in a fricative letter (سشصزثذفحخهجظعغ), or it is < 80 ms after a
  stop letter (تطكقبدءأ). Short quiet blips (< 120 ms) are skipped; the first inhale-like event ends protection (40 ms
  release kept). Calibration: user inhale marks peaked −29 to −46 dB; word-final consonants −19 to −29 dB.
- **Before the next voice**: walk back over contiguous sound (crossing ≤ 60 ms closures next to loud blocks, cap 0.4 s);
  if that reaches real silence, protect from there + 20 ms; otherwise 180 ms (breathy/fricative first letter) or 70 ms.
- **Word guard** (overrides): reliable words −60/+80 ms; wildcard and low-confidence words: voiced core ± 120 ms.
- **Hard checks**: nothing louder than −27.5 dB attenuated; no guarded word touched.
- Result on Ma-Indar: 215 zones, 89 s cleaned; user marks 67–88 % cleaned (the rest is protected word edges).

### How inhales were solved (history, so nobody repeats it)
1. r1–r3: a breath detector took any unvoiced sound after a word as a breath and also caught word-final fricatives (س
   ث ش ح خ) → level + per-slice hiss + script-letter rules (lesson 4). Blind test r3: inhales **removed entirely** won
   over −6/−12 dB and as-is.
2. r5: the user marked inhales the detector missed (louder, starting as the word fades) and blips a noise gate opened
   on leftovers → calibrate on the user's marks (−29..−46 dB peaks), remove the gate, clean whole pauses (lessons 5, 7).
3. r6: whispered phrase endings sound like inhales and were cleaned → forced alignment + word guard (lesson 8);
   r6b: alignment edges and number wildcards blocked valid edits → trim silent edges, voiced core ± 120 ms (lesson 9).
4. r7: a fixed onset guard kept a hum → follow the real onset (lesson 10).
Outcome: the user accepted "a few inhales remaining". Upstream tools (Respiro-en + VAD) assessed in `docs/voice/upstream.md`.

## Clicks (`clean.py: clicks, prep`)
Detector: 2 ms blocks of the 4 kHz high-passed signal; peak > −55 dB, context < −50 dB, peak ≥ 20× context median.
Clicks inside cleaned pauses vanish; clicks next to speech get a 4 ms low-pass (2.5 kHz) replacement with 1 ms
crossfades. After processing, click-like events left are stop-consonant bursts (verify against the take).

## Stretch (only on the user's request per voice)
PSOLA via Praat `Lengthen (overlap-add)`, 70–300 Hz, applied per phrase (so pauses inside a block keep their paced
lengths), 5 ms fade-in / 15 ms fade-out per piece, **seeded per phrase** (Praat is random in unvoiced parts otherwise).
Factors used: 1.05–1.08. User ranking: PSOLA ≥ WSOLA ≫ Rubber Band R3; ffmpeg's rubberband filter (R2) is metallic.
Metrics (harmonics-to-noise, inter-harmonic energy) rated R3 clean: they cannot pick the winner.

## Voice chain (`chain.py`, user pick C)
HPF 75 Hz · presence +1 dB @ 4.5 kHz · high shelf −3 dB @ 12 kHz · de-ess · 2:1 compression · even-harmonic saturation
(~0.85 % THD at −6 dBFS) · continuous room tone −66 dBFS · 48 kHz / 24-bit · loudness matched to the paced render
(−19.4 LUFS). No gate (a gate chattered on tails and turned inhale leftovers into blips). No booth reflections (A lost).
Narration stays dry on purpose: realism comes from the recording chain, not from a room.
The final mix loudness target is decided with the score (YouTube ≈ −14 LUFS integrated).

## What treatment cannot fix
Prosody, rhythm and sameness of the performance — fix upstream (`docs/voice/upstream.md`).
