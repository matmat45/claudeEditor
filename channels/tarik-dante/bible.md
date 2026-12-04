# Tarik Dante — style bible

inherits: studio craft (`docs/`). First channel: nothing to inherit from another channel yet; everything below is
provisional until a Tarik Dante video confirms it.

1. **Identity**: Tarik Dante. Faceless investigative documentaries and explainers (NEO, Fern, Imperial; James Jani, Johnny Harris, Sam
   Ellis for sound). First project: Ma-Indar, Moroccan Darija, Morocco's emergency alert system.
2. **Voice and pacing**: Gemini TTS + RVC v2; `docs/voice/pacing.md` (brisk baseline, contrast at turns, scene turns
   2.5–4 s held for the score).
3. **Picture language** (drafted 2026-12-04 from the user's own words, for their verdict; provisional): calm, premium,
   effortless. The viewer travels through *space*: each scene is one coherent place filmed by a moving camera (depth,
   light on the ground), never a flat slide; footage full frame, entering through its place; change inside the shot; type
   belongs to the place; effects chosen per shot; sound moves with the picture. Topic-specific every time (`library/README.md`).
   Test clip (desk-test r0, blind): a fade-in from black beat a hard cut with a slide; a long hold worked when something
   kept moving in it, a slow abstract drift did not. REJECTED (Ma-Indar v1, r1, "amateurish, no premium taste at all"):
   night desk with printed clippings, amber/red alert accents, point-of-view border maps, numbers as events, cuts on the
   word (`docs/picture.md`). Lean: Johnny Harris, "but thats what the video will dictate" (2026-12-01); reference set 1
   (`references/picture/2026-12-01_set-1.md`): look made for the subject, real material carries the film, one idea
   followed through, fast/slow contrast, sound cut with picture. r2 stills "feel cheap": default Arabic type, flat
   compositions, flat photos; kept: real headlines, the official alert, real epicentre photos. 3D place shots parked.
   r3 stills (2026-12-01) "close, but not quite": real footage + surface + one focus point is the right road. Display
   face: **Alexandria** (OFL, provisional, the user: "looks nice, for now at least"). Surfaces from real scanned
   textures; grain, halation, leaks, weave, vignette built in code.
   **Where the look stands after video rounds 2–5** (Ma-Indar, 2026-12-01/02; provisional until the user approves a
   minute):
   - real footage and photos carry the film, each plate finished in code;
   - photos move, but not by default in 2.5D: the method suits the moment and the tool is the strongest (History, r8);
     a person is never one warped image;
   - institutional material is remastered in our type: the alert card keeps the official words, without device chrome
     or badges;
   - maps: REJECTED in r7 (desk round 5), the graded night maps: "too dark and not clear. and does not communicate the
     idea". A map must make its sentence's point visible (Africa: Morocco first; the 12 platforms: where they are).
     Chosen blind (r8 stills, 2026-12-03): the **atlas relief globe** (`editor/reliefmap.py`, style `atlas`);
   - **one map language per video** (2026-12-03: "we dont want a Frankenstein map, it should respect same aesthetic as
     the one showed in beginning"): every map in a video shares the first map's look (terrain, palette, lines, type,
     markers); a map that has to show more (places, routes) adds to that look, never switches it;
   - an element that only fades in and out reads as lazy (r7: "it just have this fading transitions"): give it an
     entrance that belongs to it. Not a phone notification sliding in: "on an horizontal video [it] does not feel
     right" (2026-12-03). The frame is 16:9, so device metaphors do not fit;
   - when the narrator quotes someone, show who (r7: "a viewer would likely want to see [who] said the quote"): a real
     picture with name and role, never the name alone over b-roll;
   - big camera moves get time: one 8.6 s pull-back instead of a 2.9 s zoom;
   - Arabic text is right-aligned in Alexandria, with a strong shadow and a soft scrim over bright footage, never a box;
   - source credits are small, bottom-left;
   - on-screen text only says what the picture cannot (a place and date, a name and role).
3b. **Viewing (2026-12-01)**: the viewer's attention map, small phone screens, low eye fatigue, no frantic cuts,
   effortless understanding. **Explain, don't compile** (r14: "uses clips when necessary and explains using animation"):
   one visual spine (a world, the phone), ideas drawn as said; footage for proof or weight only (lesson 66), full frame;
   effects chosen per shot, never global: no grain on everything (r16: "low res ... fatigue"; lesson 68).
4. **Sound**: designed with the picture. Premium and modern; thinking music under information, feeling music only where
   earned; no constant bed, no drone, no frantic stops; sound candy at turns (`docs/sound/score-attempts-2026.md`;
   spotting: `docs/sound/scoring-in-code.md`).
   - **Genre** (the user's pick, 2026-12-03, provisional): atmospheric and cinematic (`docs/sound/scoring-in-code.md`).
   - **Every sound but the narrator ducks under the voice.** Each plate's own sound is used (J/L). Rooms and beds are
     quiet and low-passed.
   - **Scores are composed in code to the picture** (round 4, the user: "you try composing yourself with code ...
     without ai generation music for now ... a premium way must exist"). Stock tracks are retired: "it does not offer
     freedom for a true contextual premium experience. it feels off and abrubt".
   - **The palette serves the overall quality and the story** (2026-12-03: "the idea is the overall quality"): strings
     and grand piano "too classic" twice; processed timbres on an old score "not contextual" (r10); a classical colour
     only where a scene calls for it, the brief says why.
   - **No sound that announces itself unless the script does** (2026-12-03): no alert tone the narration never
     introduces ("distracting", "annoy the viewer"); designed sound under the moment, ducked, carries it.
5. **Structure**: from the script (the user writes it with a listener map).
6. **References**: set 1 (7 videos, 2026-12-01): Long Haul, Johnny Harris ×3, Moon, Sam Ellis, Hoog (`references/picture/`).
7. **Don'ts**: counting numbers, title slides and typed quotes ("PowerPoint", video r4); animating a number the narrator
   says (r4); official clips shown as they are (r3: "they dont use good editors or fund good aesthetics, its ugly");
   fast zooms over a tinted satellite map (r3: "frantic, not seamless"); a kicker or date touching a title (r3); stock
   music tracks (r4); a silence before an impact with nothing carrying it (r4: "the sudden silence feels weird and
   frantic"); anything that looks templated; a UI sans as the Arabic display face (r2: "the font of arabic feels cheap, its just default"); generated images for textures or light effects, and stock overlay packs for effects code can do (r3); the brown wooden desk and other stock-doc clichés (photo-print-on-desk, polaroids, generic dust-and-scratches, cork boards with string) (r3); flat layers on a flat matte with no surface or light (r2); the v1 look (code-drawn screenshots on a desk, flat vector maps, big plain numbers, a TV drawn in CSS) — amateurish; music synthesised from scratch; music that stops abruptly; a score re-voiced in processed timbres instead of written to the story (video r10: "not contextual at all").
## History
Records, not instructions.

**Evidence log**: 2026-12-01 channel named by the user; bible started from the studio defaults; Ma-Indar is its first video.
   2026-12-01 picture r2 stills: "feel cheap" (type, texture, flat images); 3D parked (lesson 40).
   2026-12-01 picture r3 stills: "close, but not quite": Alexandria, effects in code, no generated textures (lesson 41).
   2026-12-01 r4 test (15 s, desk round 2): too short to judge the flow → build the whole minute.
   2026-12-02 r5 minute (desk round 3): no ministry clips; the map was frantic and its look wrong; the title block
   overlapped (lesson 43).
   2026-12-02 r6 (desk round 4): counters, slide text and typed quotes are "PowerPoint"; stock music "off and abrupt";
   the dead air before the quake (lesson 44). The music route: composed in code.
   2026-12-02 r7 (desk round 5): no PowerPoint; an original score in code (strings and piano).
   2026-12-03 r7 notes: score "too classic" (second time; the user: overall quality, not a genre ban); night maps "too dark and not clear"; the alert's
   fades lazy; show who is quoted; place the 12 platforms on the map. Kept (not criticised): the footage, the finish,
   the type, the remastered alert's words, the pacing of the minute.
   2026-12-03 r10: two modern palettes on r7's composition, both rejected: "its bad, even the previous one was
   better. its not contextual at all, it didnt match the story, the visuals vibe" (lesson 62).
   2026-12-03 r11: r7 re-spotted, rejected as recycled ("i expected you to make something new, q new more fitting
   genre"); the user picked the investigative pulse for round 12.
   2026-12-03 r12: the investigative pulse "annoying, and does not feel premium"; atmospheric picked for r13.
   2026-12-02 audit: this bible had fallen two rounds behind the project; `python -m editor selftest` now flags that.
   2026-12-03 r8 stills (desk round 6): two relief-map looks (blind), the alert drawn by light, Nassif shown.
   2026-12-03 r8 desk note (Nassif at 0:59, one image warped by a small depth model): "double hands and double head ...
   when I say dont make a still picture look boring, I dont mean default to 2.5D. 2.5D has its ideal uses, you can use any
   good method you can think off. I dont mean scrap 2.5D tho". Round 9: three ways blind (SHARP 3D, layered, no depth).
   2026-12-03 r9 blind (Nassif three ways): SHARP picked ("a little background blur which added depth and made the subject
   stand out"); layered close; the editor's cut-in on a still rejected (picture-craft → a cut-in needs a reason).
   2026-12-03 r13: atmospheric score (bowed vibraphone, wine glasses, low strings) chosen after r12's pulse; kept for the whole video.
   2026-12-04 r14 (the whole video, draft 1): "too much disconnect, cuts, unrelated b rolls ... looks like amateur compilation"
   → a visual spine, footage only for proof or weight, held 5-8 s (lesson 66).
   2026-12-04 r15 (the whole video as one animated world): asked for an initial score of the whole video to feel the overall
   experience → r16.
   2026-12-04 r16 (first whole-video score): "the grain ... makes the video look low res ... my eyes feel a fatigue"; footage in
   framed windows over a map that never left "goofy"; a timeline "like a powerpoint" → effects per shot, never global (lesson 68).
   2026-12-04 r17 (0:00-2:55 rebuilt, no grain): the direction awaits the user's notes; the round took too long (lessons 69-72).
