# Managing Viewer Attention, Reducing Eye Fatigue, and Optimizing Documentary Frames for Mobile Phones

> **Methodology & Verification Note:** Every quantitative figure below is tagged as **`[Measured]`** (peer-reviewed eye-tracking, vision science, or corpus studies), **`[Standard / Spec]`** (published broadcast/streaming/accessibility specifications), or **`[Rule of Thumb]`** (editorial, cinematography, or motion-design practice). Because this environment has no video-playback/browser tool and shell commands were disabled, I could not directly watch the YouTube videos listed below to extract intra-video timestamps; only verified video URLs, titles, and structural details returned by web search are included.

---

## 1. The Mobile Viewing Geometry Baseline

Optimizing for phones starts with how the device sits in front of the viewer's eyes:

* **Viewing distance `[Measured]`:** Habitual smartphone viewing distance averages **30–36 cm (~12–14 in)** (asymptomatic users average ~35 cm; users reporting Digital Eye Strain hold phones closer at ~30 cm; Ramteke & Satgunam, 2023). For fine text or dense detail, distance collapses to **18–25 cm (7–10 in)**, spiking accommodation and vergence fatigue.
* **Screen field of view `[Measured]`:** At ~30 cm, a 6–7 inch phone (~6.5–7 cm wide) subtends roughly **10°–20° of horizontal visual angle**.
* **Foveal bottleneck `[Measured]`:** High-acuity human vision (the fovea) covers **< 2°** (inner 1°–2°) of the visual field. Viewers alternate between **200–500 ms fixations** (typically ~300 ms) and **15–50 ms saccades** (eye jumps during which visual sensitivity drops via saccadic suppression; Smith, 2012).

---

## 2. Eye-Trace, Attention Mapping, and Focus Jump Distance Across Cuts

### Walter Murch's Rule of Six
In *In the Blink of an Eye*, Walter Murch ranks six criteria for evaluating a cut from most to least important:
1. **Emotion**
2. **Story**
3. **Rhythm**
4. **Eye-trace** (*"the concern with the location and movement of the audience's focus of interest within the frame"*)
5. **Two-dimensional plane of the screen** (planarity / 180° screen-direction grammar)
6. **Three-dimensional space of action** (physical spatial continuity)

> **Correction on the famous percentages `[Rule of Thumb]`:** The internet meme numbers (**51% Emotion, 23% Story, 10% Rhythm, 7% Eye-trace, 5% 2D plane, 4% 3D space**) do **not** appear in Murch's book; they are online shorthand illustrating his priority hierarchy.

### Keeping the Focal Point Where the Eye Already Is ("Edit Blindness")
* **Attentional synchrony `[Measured]`:** Eye-tracking research by Tim J. Smith, John M. Henderson, and Parag K. Mital shows that motion transients, luminance contrast, and human faces pull nearly all viewers' gaze to the same spot at the same time (*attentional synchrony*). Cutting while the eye is anchored—or during a viewer's natural saccade/blink—triggers **edit blindness**, hiding the spatial discontinuity of the cut.
* **Center-framing / "Crosshairs" `[Rule of Thumb / Production Case]`:** On *Mad Max: Fury Road* (120 minutes, ~2,700 cuts, action ASL **~1.8 s**), director George Miller had operators keep the subject dead-center ("crosshairs on her nose") so editor Margaret Sixel could cut rapidly without forcing the audience's eyes to hunt across the frame. On a small phone screen, keeping successive focal anchors in the **same central zone** prevents "ping-ponging."

### How Far the Focus Point May Jump Between Shots
* **Reorientation cost `[Measured]`:** After a cut changes the focal location, the viewer's first reorienting saccade takes **~150–250 ms** to initiate, **~15–50 ms** to execute, and **~200–500 ms** to fixate and parse. An unguided jump across a frame therefore burns **~350–750 ms** of cognitive/oculomotor time—nearly half of a 1.5-second documentary shot.
* **No hard pixel/degree cap in editing `[Rule of Thumb]`:** Film grammar does not enforce a strict "% of screen width" limit. Instead, editors prevent jarring jumps by:
  * **Spatial overlap / regional anchoring:** Placing Shot B's subject where Shot A's subject (or gaze/motion vector) ended.
  * **Guiding vectors:** Using a look, gesture, moving vehicle, or animated line to lead the eye across the frame *before* cutting to that destination.
* **Crossing the eye on purpose `[Rule of Thumb]`:** Deliberately violating eye-trace (jumping from bottom-left to top-right, or breaking the 180° plane—rooted in Sergei Eisenstein's *montage of collision*) forces an abrupt oculomotor reset. Documentary editors reserve this intentionally for moments of **shock, panic, betrayal, or cognitive dissonance**—never as an accidental byproduct of careless B-roll assembly.

---

## 3. Motivated Transitions vs. Frantic Cutting

Modern YouTube documentaries (Johnny Harris, Vox, Kurzgesagt, Fern, NEO) stay energetic without feeling chaotic by **motivating** every transition visually or narratively:

| Technique | Mechanism & Documentary Use | Typical Timing / Specs |
| :--- | :--- | :--- |
| **Text / Object Match Cut** *(Johnny Harris, Vox)* | Background photos/maps/clips swap while a typographic anchor or masked subject stays locked at identical screen coordinates. Keeps eye-trace motionless while conveying rapid passage of evidence. | Cut on vocal beat/syllable; graphics often stepped to **12 fps** ("on twos" in a 24 fps timeline) for a tactile paper look **`[Rule of Thumb]`**. |
| **Shape / Color Match Cut** *(Kurzgesagt, NEO)* | Morphing or hard-cutting between two conceptually linked objects sharing geometry or hue (e.g., spinning coin → radar dish → planet). | Continuous motion curve across the cut **`[Rule of Thumb]`**. |
| **Whip Pan (Swish Pan)** | High-velocity directional blur bridging locations or timeline leaps. Peak velocity lands directly on the cut with Easy Ease / exponential curves. | **4 frames** (ultra-fast snap), **6 frames** (24 fps sweet spot), **8–12 frames** (softer/cinematic) **`[Rule of Thumb]`**. |
| **Push / 3D Z-Space Camera Fly** *(Fern, NEO, Kurzgesagt)* | Instead of cutting flatly between scenes, elements sit in 3D space (After Effects / Blender) and the camera tracks, tilts, or pushes through layers/maps. | Continuous eased motion; maintains spatial mental map **`[Rule of Thumb]`**. |
| **Light-Wipes / Leaks** | Film burn or light streak sweeps across the frame for chapter shifts or archival transitions. Overuse feels arbitrary unless tonally motivated. | Brief transition overlap; avoid blinding peak-white flashes **`[Rule of Thumb]`**. |
| **Morph Cut** | Optical-flow interpolation smoothing talking-head jump cuts when removing filler ("ums"/pauses) without cutting away to B-roll. | Short micro-blends inside stationary interview frames **`[Rule of Thumb]`**. |

---

## 4. Average Shot Length (ASL) and Information Density

* **Historical benchmark `[Measured]`:** James E. Cutting's corpus research (*Movies on Our Minds*) shows Hollywood ASL declined from **~10–12 seconds** (1930s) and **6–10+ seconds** (1930–1960) to **~2–2.5 seconds** in modern popular/action films (and **~4–7 seconds** in prestige dramas).
* **Clutter & shot scale dictate hold time `[Measured]`:** Cutting and Armstrong found that filmmakers systematically hold shots **longer** when faces are smaller/farther away or when background visual clutter is high, and cut **faster** on low-clutter close-ups.
* **YouTube documentary ASL `[Rule of Thumb]`:**
  * Channels like **Johnny Harris, Vox, Kurzgesagt, Fern, and NEO** typically average **1.5–3 seconds** between visual changes (a fresh visual beat roughly every sentence or **~20 words**), mixed with occasional **5–10+ second** breathing-room shots (wide landscapes, direct-to-camera explanation).
* **Voiceover pacing (WPM) vs. ASL `[Rule of Thumb]`:**
  * **120–130 WPM:** Complex/data-heavy explanations (needs longer ASL or progressive visual reveals).
  * **~150 WPM:** Conversational YouTube documentary standard.
  * **170–200 WPM:** High-energy/dense segments—combining >170 WPM with <1.5 s ASL and busy graphics causes rapid viewer fatigue on mobile.

---

## 5. On-Screen Text: Reading Speed & Minimum Phone Font Sizes

### Reading Speed & Dwell Time
* **Baseline adult reading speed `[Measured]`:** **200–250 WPM (~3.3–4.2 words/sec)** for silent text alone—which must be scaled **down** when viewers simultaneously listen to narration and parse visuals.
* **Industry caption/subtitle rates `[Standard / Spec]`:**
  * **Netflix:** Maximum **20 characters per second (CPS)** for adult content (comfort ceiling often **15–17 CPS**), **17 CPS** for children; max **42 characters/line**, max **2 lines**; minimum cue duration **5/6 s (~833 ms)**, max **7 s**.
  * **BBC:** **160–180 WPM (~15 CPS, ~0.33–0.375 s/word)**; max **37 characters/line** (broadcast), **68% of frame width** (16:9 online), or **90% width (~25 chars, up to 3 lines)** in 9:16 vertical.
* **Motion-graphic cards & lower thirds `[Rule of Thumb]`:**
  * **Lower thirds (2–7 words):** **2–3 seconds** static hold. Apply the **"Double-Read Test"**: you should be able to read it comfortably once with a beat to spare, *not* twice.
  * **Title cards / intertitles (3–5 words):** Minimum **3–4 seconds** to absorb the context switch.
  * **Minimum single-line flash floor:** Never under **1 second** (excluding in/out animation time—do not let a 0.5 s slide-in eat into reading time).

### Minimum Text Sizes on a Phone (Share of Frame Height)
Never size video type in fixed web pixels (e.g., 16 px); size relative to **frame height**:
* **BBC EBU-TT-D / Subtitle Spec `[Standard / Spec]`:** **6.67% to 8% of active video height** per line in 16:9 (~86 px line height on 1080p); **3.75% of render area height** in 9:16 vertical.
* **Mobile documentary & social motion design `[Rule of Thumb]`:** Target **5% to 10% (1/20 to 1/10) of total frame height** for body/caption text:
  * On **1920×1080 (16:9):** Minimum **44–54 px** cap/line height.
  * On **1080×1920 (9:16):** Minimum **52–60+ px** (avoid dropping below **40–50 px** because aggressive platform re-encoding blurs thin strokes). Pair with bold sans-serif weights and dark drop-shadows/backing boxes.

---

## 6. Safe Areas for YouTube on Mobile

### YouTube Shorts (Vertical 9:16 — 1080 × 1920 px)
* **Google official vertical ad layout `[Standard / Spec]`:**
  * **Top margin:** **288 px (~15–20%)** (search, back, top nav).
  * **Bottom margin:** **672 px (~35%)** (@handle, Subscribe, 2-line title, spinning audio icon).
  * **Right margin:** **192 px (~10–18%)** (Like, Dislike, Comment, Share, Remix rail).
  * **Left margin:** **48 px (~4–5%)** edge buffer.
* **Organic Shorts UI & caption box `[Rule of Thumb]`:** Bottom UI actively covers **~380–510 px (20–27%)**, top UI covers **~250–380 px (13–20%)**, right rail covers **~120–140 px**. Keep all critical text and captions inside a central **~900 × 1160 px** (up to **900 × 1350 px**) box—never in the bottom third or right column.

### YouTube Long-Form on Mobile (Horizontal 16:9 — 1920 × 1080 px)
* **Portrait/in-feed player `[Rule of Thumb]`:** Avoid the **bottom-right corner (~60 × 40 px)** where the timestamp/duration pill sits; closed captions anchor in the **lower-middle** region.
* **Tap-to-reveal player UI `[Rule of Thumb]`:** Bottom scrubber/controls occupy **~15–20%** of frame height; top title/cast bar occupies **~10–15%**.
* **Screen-edge & notch buffer `[Standard / Spec + Rule of Thumb]`:** Keep text/graphics inside a **5–10% inner margin** (BBC validator enforces **5%–95%** layout bounds) to avoid clipping by rounded phone corners, camera punch-holes, and OS gesture bars, especially when users pinch-to-zoom to fill 19:9/20:9 displays.
* **End Screens (`[Standard / Spec]`, videos ≥ 25 s, final 5–20 s):** Video/playlist cards occupy **615 × 345 px** (scaling up to **~862 × 485 px**); subscribe circles are **294×294 to 300×300 px**. End screens render in the iOS/Android YouTube app (not mobile web except iPad) and can collide with lower-middle mobile captions, so keep the bottom half visually clean during the final 20 seconds.

---

## 7. Number of Elements per Frame & Cognitive Load

* **Cognitive limits `[Measured]`:** Under Richard Mayer's *Cognitive Theory of Multimedia Learning*, working memory has strict dual-channel limits:
  * **Coherence Principle** (cut decorative/non-essential visuals, music, and clutter): median transfer-test effect size **$d \approx 0.90–1.11$**.
  * **Modality Principle** (spoken narration + clean graphics instead of graphics + dense on-screen text): **$d \approx 0.84–1.13$**.
  * **Signaling Principle** (visual cues like highlighter sweeps, red circles, arrows, zooms): **$d \approx 0.60–0.74$**.
  * **Spatial & Temporal Contiguity:** Place labels directly next to graphic features rather than in distant legends, and animate them *only* on the exact word spoken (progressive disclosure).
* **Mobile element budget `[Rule of Thumb]`:**
  * **3 elements:** Maximum focus / cleanest mobile readability (hero subject + one label/callout + clean background).
  * **4 elements:** Balanced standard (stagger arrivals by **50–100 ms** so the eye processes one at a time).
  * **5 elements:** Hard ceiling for mobile frames. Follow the **"Rule of One Active Vector"**: even with 4–5 static/ambient layers on screen, only **one** primary element should move rapidly or draw peak contrast at any given instant.

---

## 8. Contrast and Luminance Jumps Between Cuts (Flash Fatigue)

* **Why phones amplify flash fatigue `[Measured]`:** Modern OLED/AMOLED phone displays reach **1,000–2,000+ nits** peak brightness and frequently use **PWM (Pulse-Width Modulation) dimming** at low brightness. When viewers watch in dark rooms, hard cuts from dark archival footage to stark white slides force violent constriction of the *sphincter pupillae* muscle, compounding eye ache and PWM flicker strain.
* **Safety & fatigue thresholds `[Standard / Spec]` (ITU-R BT.1702 & WCAG 2.3.1):**
  * **Frequency & area:** Never exceed **3 flashes (6 opposing luminance changes) in any 1-second period** across **> 25% of screen area / 10° visual cone**.
  * **Luminance jump limit:** When the darker frame is **< 160 cd/m²**, an opposing transition of **≥ 20 cd/m²** constitutes a potentially harmful flash. Above **160 cd/m²** (HDR), Michelson contrast $(L_{\text{high}} - L_{\text{low}}) / (L_{\text{high}} + L_{\text{low}}) > \mathbf{1/17}$ triggers failure.
  * **Saturated reds:** Rapid transitions to/from heavily saturated red are restricted independently of luminance due to heightened cortical sensitivity.
* **Editorial fixes `[Measured + Rule of Thumb]`:**
  * Follow Cutting's observation **`[Measured]`** that modern films lower global mean luminance (dark/matte backgrounds like Kurzgesagt's deep navy or Johnny Harris's warm paper tones) while spotlighting subjects locally—avoiding blinding full-screen white backgrounds.
  * Soften extreme dark-to-bright transitions with **2–3 frame** cross-dissolves or temporal luminance limiters, and desaturate intense reds/neons in rapid montages **`[Rule of Thumb]`**.

---

## 9. Camera Motion Speeds: Calm vs. Nauseating

* **The 7-Second Pan Rule `[Rule of Thumb]`:** Popularized in ASC / RED cinematography guidelines for **24 fps** (41.7 ms/frame, 180° shutter = 1/48s or 1/50s): a horizontal pan should take **at least 7 seconds** for a vertical edge/object to travel one full frame width.
  * **The nausea/judder zone (1–5 seconds per frame width):** Medium-fast pans at 24 fps cause high-contrast vertical lines to strobe/judder even with 180° motion blur, breaking smooth-pursuit eye tracking.
  * **Bypassing the zone:** Either slow down (**≥ 7 s/width**), snap all the way into a **4–8 frame whip pan** so blur hides frame steps, or deliver at **60 fps** (though 60 fps loses traditional film cadence).
* **Vection & mobile motion sickness `[Measured]`:** Rapid sweeping pans, shaky handheld footage, or aggressive Z-axis zooms viewed at **~30 cm** fill central vision and create **Visually Induced Motion Sickness (VIMS)**—a mismatch between visual *vection* and a stationary inner ear (compounded when watching in moving vehicles).
* **Tripod IBIS warning `[Rule of Thumb]`:** Disable In-Body Image Stabilization on locked/fluid-head tripod pans so sensor correction doesn't fight head inertia and inject micro-stutter.

---

## 10. How Sound Eases Transitions

Audio bridges visual cuts before the eye finishes relocating, smoothing attention shifts on small screens:

* **J-Cuts (audio leads) & L-Cuts (video leads) `[Rule of Thumb]`:**
  * **Micro-timing (3–12 frames / ~0.1–0.5 s):** Masks speech splices ("frankenbites") and jump cuts invisibly inside interviews.
  * **Standard narrative overlap (12–36 frames / ~0.5–1.5 s):** Lets incoming B-roll sound prime curiosity (J-cut) or lets a poignant line linger over a reaction/archival photo (L-cut).
  * **Macro-timing (2–5+ seconds):** Bridges geographical or chapter shifts with environmental ambience.
* **Room tone `[Rule of Thumb]`:** Always layer a continuous ambient room-tone bed underneath chopped documentary dialogue to prevent "digital black" dropouts between spliced phrases.
* **Audio crossfades `[Rule of Thumb]`:** Apply **1–2 frame (~10–20 ms)** constant-power crossfades at every dialogue edit to eliminate digital clicks/pops; use multi-frame/multi-second crossfades when blending disparate location ambiences.
* **Risers & micro-SFX `[Rule of Thumb]`:** Use **2–4 second** ascending tonal/noise risers paired with macro J-cuts—cutting sharply at the riser's peak—for chapter pivots, and pair motion-graphic reveals (cards, map zooms, highlights) with subtle tactile UI clicks, paper rustles, or soft whooshes so movement feels physically grounded.

---

## 11. Sources, Books, Papers, Specs, and Video Breakdowns

### Books & Peer-Reviewed Studies
* **Walter Murch**, *In the Blink of an Eye: A Perspective on Film Editing* (2nd ed., 2001) — Source of the Rule of Six and Eye-Trace priority hierarchy.
* **James E. Cutting**, *Movies on Our Minds: The Evolution of Cinematic Engagement* (Oxford University Press, 2021) & Cutting & Armstrong (*Facial expression, size, and clutter*) — Empirical data on ASL decline, motion, global luminance darkening, and clutter vs. shot duration.
* **Tim J. Smith**, *"The Attentional Theory of Cinematic Continuity"* (2012, *Projections*); **Smith & Henderson** (2008) on *Edit Blindness*; **Mital, Smith, Hill, & Henderson** (2011) / **Smith & Mital** (2013) on *Attentional Synchrony*, saccades, and fixations.
* **Richard E. Mayer**, *Multimedia Learning* (Cognitive Theory of Multimedia Learning: Coherence, Signaling, Modality, Redundancy, Spatial/Temporal Contiguity effect sizes).
* **Ramteke & Satgunam** (2023) — Clinical measurements of smartphone viewing distance (**30 cm vs. 35 cm**) and Digital Eye Strain.

### Published Industry Specifications
* **ITU-R BT.1702** & **W3C WCAG 2.3.1** — Photosensitive flash thresholds (3 flashes/s, >25% area, 20 cd/m² rule, 1/17 HDR Michelson contrast, saturated red limits).
* **Netflix Timed Text Style Guide (English)** — 20 CPS adult / 17 CPS kids, 42 chars/line, 2 lines max, 833 ms–7 s duration.
* **BBC Subtitle Guidelines (EBU-TT-D / Online)** — 160–180 WPM, 6.67%–8% frame height (16:9), 3.75% height / 90% width (9:16), 5%–95% safe area bounds.
* **Google Vertical Video Ad Specs & YouTube Help (End Screens)** — 1080×1920 Shorts margin pixels (288 top / 672 bottom / 192 right / 48 left) and 5–20 s end-screen bounding boxes.
* **RED Digital Cinema / ASC Guidelines** — 7-Second Pan Rule for 24 fps judder prevention.

### YouTube Talks, Interviews & Breakdowns (Verified URLs)
*(As noted above, timestamps inside these videos could not be directly viewed in this session; only verified titles and URLs from search results are provided.)*

* **Every Frame a Painting** — *How Does an Editor Think and Feel?* (editing rhythm, Murch/Schoonmaker/Kahn): [https://www.youtube.com/watch?v=3Q3eITC01Fg](https://www.youtube.com/watch?v=3Q3eITC01Fg)
* **StudioBinder** — *How to Use Walter Murch's Eye Trace to "Direct the Eye" with Cinematic Editing*: [https://www.youtube.com/watch?v=xUK64UkTmW0](https://www.youtube.com/watch?v=xUK64UkTmW0)
* **Web of Stories** — *Walter Murch – Life Stories of Remarkable People* (interview series on editing & Rule of Six): [https://www.youtube.com/watch?v=uVRai9yGX90](https://www.youtube.com/watch?v=uVRai9yGX90)
* **Cut to the Point** — *Editing with an Eye-trace in Mind: Is the Rule of Six Incorrect?*: [https://www.youtube.com/watch?v=09uI6aQmOvI](https://www.youtube.com/watch?v=09uI6aQmOvI)
* **This Guy Edits** — *In the Blink of an Eye – Walter Murch's Editing Theory Tested*: [https://www.youtube.com/watch?v=6-NsHq1KxIc](https://www.youtube.com/watch?v=6-NsHq1KxIc)
* **Johnny Harris** — *How I Make My Maps* (GEOlayers, After Effects, map pacing & visual storytelling): [https://www.youtube.com/watch?v=Vw8DuIoEdZg](https://www.youtube.com/watch?v=Vw8DuIoEdZg)
* **Johnny Harris / Vox editing reference** — [https://www.youtube.com/watch?v=GsojLuJpe_0](https://www.youtube.com/watch?v=GsojLuJpe_0)
* **Phil Edwards (Vox Almanac)** — *How I made my graphics less bad (and what I learned)*: [https://www.youtube.com/watch?v=0wiz-h3ZU_I](https://www.youtube.com/watch?v=0wiz-h3ZU_I)
* **Kurzgesagt – In a Nutshell** — *How to Make a Kurzgesagt Video in 1200 Hours* (`00:00` intro; covers research, scripting, illustration/storyboarding, narration, animation, and custom sound design): [https://www.youtube.com/watch?v=uFk0mgljtns](https://www.youtube.com/watch?v=uFk0mgljtns)
* **Patrizia Mosca (Kurzgesagt) at Internetdagarna 2018** — *How Kurzgesagt videos are made*: [https://www.youtube.com/watch?v=XW98953h0V4](https://www.youtube.com/watch?v=XW98953h0V4)
* **Fern / Hoog / Simplicissimus / NEO ecosystem:** Fern is produced jointly by the German/Dutch teams behind *Simplicissimus* and *Hoog*; third-party Blender, After Effects, and DaVinci Resolve Fusion breakdowns (e.g., TomsProject, Lucas Edits, VaneMotion, Hishaam Ahmed) cover their Z-space 3D camera moves, moody low-luminance color palettes, and map/node graphics.
