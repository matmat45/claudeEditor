# Ma-Indar: the plan to finish the whole video (written 2026-12-03)

The user: "create a plan for finishing the rest of entire video ... so I can get full preview of entire one faster".
The score is parked ("we will comeback to score later"). This plan gets the whole video (0:00–11:21) onto the desk
as one draft, then finishes it round by round. Any agent at any effort level follows it step by step; each step names
its files and commands.

## Where we are
- **Voice:** signed off: 681.2 s (11:21), 10 scenes, 73 blocks (`session/timeline/markers.json`, words in
  `words.json`).
- **Picture:** the opening minute (0:00–1:21.7) is built: `picture/minute_r9a.json` (Nassif by SHARP, the user's
  pick). Proven pieces to reuse: footage plates with the finish in code; photos with depth parallax (not for people
  close-up); SHARP for people; relief maps in the atlas look (`r8_shots.py`); the remastered alert card; the type layer
  (place · date, name and role, source credits).
- **Left to make:** 1:21.7–11:21.2, about 10 minutes (scenes 2b–10).

## Rules that apply to every shot (each one is a rejection on record)
- No counters, no number animations, no title slides, no typed quotes ("PowerPoint", r4). Text only for what the picture
  cannot say: a place · date, a name and role, a source credit (`docs/picture-craft.md`).
- Official or institutional clips are remastered, never shown as they are (r3). News excerpts stay short, transformed
  and credited (`picture/assets.json` → publish_checklist).
- No stock-doc clichés (desk, polaroids, cork boards), no generated textures, no fast zooms over maps (r3).
- Maps keep the atlas look of the opening minute (one map language, r6). Night maps were "too dark and not clear" (r5).
- People from a still: SHARP (r9). Places from a still: depth parallax.
- QC: `python -m editor qc` and one contact sheet per scene; no frame-by-frame passes (lesson 59); no model listening
  (lesson 61).

## The picture idea per scene (brief, AGENTS rule 8)
| scene | voice | feeling | the picture |
|---|---|---|---|
| 2b The evidence (1:21.7–2:13.5) | Casablanca plan 26 June 2026 (~2 bn dirhams); Baraka in parliament: bulletins reach 1,503 communes 36 h ahead; Hespress photos of secret tests, 16 and 23 July; the calendar: planned months before MINURSO and the Polisario | solving a case | Casablanca footage; Baraka in parliament (footage or SHARP from a photo); the real Hespress test photos, remastered, with their dates as type; **the calendar as a timeline** drawn in the atlas language (July tests → late October MINURSO → 10 November Polisario), not a slide |
| 3 War or disasters? (2:13.5–2:54.8) | it can be used for war; the ministry to TelQuel; Israel, Ukraine, Taiwan for missiles and drones; it needs radars and shelters; its purpose is disasters | an honest challenge | real footage of alerts in Israel, Ukraine and Taiwan (phones going off, sirens, shelters); radar footage; back to Morocco |
| 4 Why not a normal SMS? (2:54.8–4:17.3) | Eid night or the quake night: everyone calls at once; 61 million lines; SMS goes one to one and chokes; cell broadcast works like a radio from the towers; the authorities draw the zone on the map; every phone there gets it in seconds, no app, internet or GPS; the screen; the siren even on silent | a satisfying reveal | crowds on phones (Eid, the quake night); **one designed explainer**: the atlas map of Casablanca, a zone drawn, the towers in it lighting, every phone in the zone lighting at once; the SMS queue shown the same way (lights waiting one by one), so both read as one idea; the remastered alert card on a real phone (photo or footage of a hand holding one, the card composited) |
| 5 Myths and questions (4:17.3–5:59.4) | old Nokias get it as normal SMS (2 million an hour); scammers like the fake "Narsa" SMS; the golden rule; the rumour (half a million views): your phone rings when off (false); villages with weak signal, no Amazigh yet; no SIM: Android yes, iPhone no; switching alerts off | quick myth then fact | an old phone and a smartphone side by side (real photos or footage); the fake Narsa SMS remastered; the viral rumour video (excerpt, credited); a phone switched off / airplane mode (real footage); a village with one bar of signal; the settings screen recreated in code, honestly labelled |
| 6 The lives at stake (5:59.4–6:38.0) | the UN 2026 report: six times fewer deaths; one day of warning cuts losses by a third; $800 m saves $3–16 bn a year; how many Moroccans would be alive? | weight | early-warning footage from elsewhere (Bangladesh cyclone shelters, Japan, sirens), the UN report's cover remastered; the numbers are said, not animated (no counters) |
| 7 Morocco's disasters, one by one (6:38.0–8:48.8) | Ksar El Kebir 2026 (storms Marta and Leonardo, the dam, 143,000 evacuated); Larache fires 2022 (9,000 ha, 1,100 families); Guelmim 2014 (32 dead), Tata 2024 (11–18); Safi 14 Dec 2025 (37 dead, one hour of rain); earthquakes: Japan gains seconds; after the first shock; the cliffhanger: two advanced countries | case by case, sharpening | the clips already in hand (Ksar El Kebir, Safi, Guelmim and Tata photos); Larache fire footage; Japan's earthquake alert footage; **each case paired with what an alert would have done**: the same atlas zone drawn over the real place, the phones lighting (reusing scene 4's explainer, so it pays off) |
| 8 Hawaii (8:48.8–9:41.1) | 13 Jan 2018, 8:07, every phone: "ballistic missile threat ... this is not a drill"; people abandon cars, hide children in storm drains; there was no missile; one employee mixed a drill with reality; Canada 2020, Britain 2023 | the emotional peak | the real alert screenshot remastered in the alert-card language; archive news footage of that morning; the deadpan drop held on a still; the Canada and Britain cases quick |
| 9 Valencia and transparency (9:41.1–11:04.6) | 29 Oct 2024: ES-Alert existed, warnings since morning, the button pressed at 20:11, 220 dead, the regional president resigned; Morocco: the tests in six prefectures announced 23 Nov without the company; Intersec said on 27 Nov it built it; price and dates unknown; who holds the button? | anger, then open questions | Valencia DANA footage (cars piled in streets); the late ES-Alert on a phone; Mazón's resignation (news excerpt); Intersec's own statement and the Barlamane article remastered as documents with their dates; the button question over the alert card |
| 10 Conclusion (11:04.6–11:21.2) | not a wartime coincidence, a civil system for our slowness; tell me in the comments; a good step for the margins, though late | friendly | the alert card over the atlas Morocco (the opening's image returns), then the villages that need it most |

## Progress
- **2026-12-04: steps 1–6 done.** Desk round 14 holds the whole video (one placeholder: Canada 2020, the clip found was
  another story). How it is made now, one command each:
  - the shot table: `picture/full_table.py` (times on the voice, a key per source, crops, labels);
  - the specs and the desk's shot list: `python projects/ma-indar/picture/full_spec.py` (marked placeholders for keys
    with no file; depth maps made once for photos);
  - made shots: `python projects/ma-indar/picture/full_shots.py [shot]`;
  - a scene: `python -m editor.plates projects/ma-indar/picture/full_s7.json --draft --gpu`;
  - the whole: `python -m editor.join .cache/full_draft/ma_indar_full_rN.mp4 <minute_r14> <full_s2b … full_s10>`.
  - Footage: 1280-wide proxies under `.cache/research/<job>/` (not in git); originals on the Studio
    (`~/work/mi/full/`), for the 1080p final. Research reports were lost to a Studio stall (lesson 65).

## Round 15: one animated world (2026-12-04, after the round 14 verdict; lesson 66)
Round 14 was "an amateur compilation": a clip per sentence. Round 15 rebuilds scenes 2b-9 on a visual spine:
- **The atlas world**: one camera travels it continuously (globe → Morocco → a town → out again); ideas are drawn into it
  as they are said (pins, rings, zones, arcs, the Valencia day line). The opening minute and scene 10 stay as they are.
- **The phone**: one phone drawn in code for everything people receive: the alert (three languages, three levels), the
  old phone's SMS, the real NARSA scam screenshot, switched off, airplane mode, no SIM (Android against iPhone), the
  phone's languages (no Amazigh), Hawaii's alert.
- **Diagrams**: the system with army radars and shelters (scene 3); Hawaii's message list and "Yes", recreated.
- **Footage only for proof or weight**, in windows that open from their place on the map, held 5–10 s, about 20 in
  all (`r15_spec.py → spine_report`: windows per minute and the share of time that explains, per scene).
- Files: `picture/r15_world.py` (the machinery), `r15_beats.py` (the choreography: camera keys and elements on the
  sentence times), `r15_spec.py` (the specs, sounds, desk rows, spine report); the made shots stay in `full_shots.py`
  (the explainer now opens on the calls crossing the city). The round 14 shot table (`full_table.py`) is history.

## The steps, in order
1. **Footage and sources** (about 1 hour, mostly waiting): first read the earlier research log in Drive
   (`YouTube Research/ma-indar/asset_log.csv`) and `research/r3/morocco_footage.md`. Then one Hydrogen job per scene for
   what is missing (`research/jobs_full.json` → `editor/agy_research.py` on the Studio, in parallel), asking for
   watched footage with timestamps, as in r3. Download on the Studio, fetch here. Each asset goes into
   `picture/assets.json` with source, licence and credit. Check each delegated claim on the file (lesson 43).
2. **Shot list** (about 45 min): `rounds/video/shots_full.json`, one shot per visual beat timed to `words.json`
   (about 150 shots, ~4 s each; faster where the voice is a list, held where it lands). Each shot: time, source and
   in-point, the move, any text, and a `why`.
3. **Made shots** (about 2 hours): a `picture/full_shots.py` beside `r8_shots.py`: the calendar timeline (2b), the
   broadcast explainer and the SMS queue (4, reused in 7), the alert on a phone (4, 5, 8), the settings screen (5), the
   remastered documents (2b, 9). People from stills go into one SHARP batch on Colab
   (`python -m editor.still_motion`, several shots per job); places from stills get depth maps in one batch.
4. **Specs and builds** (about 40 min of machine time): one plates spec per scene (`picture/full_s2b.json` …
   `full_s10.json`, each with its `t0` on the voice timeline), each built `--draft --gpu` in parallel where Colab
   allows; then join them with the opening minute into one 11:21 draft (ffmpeg concat; make it a small command,
   `editor.join`, so it is one step next time). No score: voice, each plate's own sound and quiet room tone. The desk
   says the score comes later.
5. **QC**: `editor qc` per scene, one contact sheet each; fix only clear errors (a black or missing shot, a wrong word
   under a text, a broken layout).
6. **Desk round 14: the whole video** at 960×540. About 230 MB at a preview bitrate, so it is published in several
   calls (64 MiB each). Asks: the flow of the whole, the scenes that drag or rush, anything cheap or off, with spots.
7. **Rounds on the notes**, scene by scene: only the scenes with notes are rebuilt (the others are reused).
8. **The score for the whole video**, once the picture is liked: the user's chosen direction from the opening minute's
   rounds, spotted on the full story with the music rooms (`markers.json → music_room`, nine of them).
9. **Final**: 1080p build, mix to −14 LUFS and −1 dBTP, the credits in the description (every CC BY line, the library
   credits), the news excerpts reviewed with the user (`publish_checklist`), upload files to Drive `final/`.

## What to expect
- The first full preview is a draft: some shots will be placeholders where footage was not found (marked as such on
  the desk, never faked).
- About 4–5 hours of work before the first full preview, most of it research, made shots and builds; the user's part is
  one long watch and notes.
- The heaviest new piece is the broadcast explainer (scene 4); everything else reuses what the opening minute proved.
