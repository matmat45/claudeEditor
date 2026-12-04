# Lessons: mistakes and the rules they produced

Each entry: what happened, how it was found, the rule now in force (and where it lives in code). Newest at the bottom.
Never delete an entry; if a rule changes, add a new entry that supersedes it.

1–27 come from the voice and score work (the re-pacer repo, merged here on 2026-12-01). Lessons 17, 19, 22 and 24 name
code in the score engine, which was not carried over (it stays in the archived repo); their rules still apply to any
music work. 28 onwards: picture, desks and tooling.

## Voice and score (Ma-Indar, rounds 1–14)
1. **ffmpeg time-stretch is metallic on voice** (r1, user: "metallic, slightly robotic"). ffmpeg's `rubberband` filter only
   offers the old R2 engine. → Stretch with PSOLA (`render.py`). Blind test decided the method.
2. **Small pause changes are inaudible** (r1: +0.1–0.5 s on 0.3–0.8 s baselines went unnoticed). → Design with contrast
   (`docs/voice/pacing.md` §1).
3. **Measurements cannot pick the winner** (r2: R3 measured clean, user found it "clearly the worst"). → Metrics screen,
   blind tests decide.
4. **Breath detector vs word endings** (r3): a detector that took any unvoiced sound after a word as a breath caught
   word-final fricatives (س ث ش ح خ). → Peak level and per-slice hiss separate them (consonants −19..−29 dB, hissy).
5. **Partial inhale removal + a noise gate = blips** (r5: two "artifacts" were inhale leftovers the gate opened on).
   → Clean whole pauses; no gate in the chain.
6. **The "quietest dip" fallback cut a word** (r5: the ك closure inside تفكر was quieter than the real word boundary).
   → Stop closures are as quiet as pauses. Use the dip at the word boundary; edits inside word spans need ≥ 150 ms of
   silence (`render.py` word guard).
7. **Inhale rules calibrated on assumptions, not on this voice** (r5: inhales here peak −29..−46 dB and start as the word
   fades). → Calibrate on the user's marks; keep their marks as test cases (`projects/ma-indar/rounds/`).
8. **Whispered phrase endings were cleaned as inhales** (r6: الحقيقي، فالخريطة، كارط، الصفقة clipped). Sound alone cannot
   separate them; the transcript's 0.1 s word ends stretch over breaths. → Forced alignment + word guard (`align.py`,
   `clean.py`). Integrity check after every render (`checks.py`).
9. **Alignment edges swallow pauses** (r6b: number wildcards and low-confidence words spanned pauses; the guard blocked valid
   edits). → Trim silent edges ≥ 100 ms; wildcard/low-confidence words protect only their voiced core ± 120 ms.
10. **A fixed onset guard protected a hum** (r7: 180 ms before a fricative-initial word kept a faint noise). → Follow the
    real onset: walk back to silence, protect from there + 20 ms (`clean.py`).
11. **Some word pairs have no gap at all** (r7, 7.7). A pause there needs fades through speech. → Ask for a comma in the
    TTS line (`docs/voice/upstream.md`); `"fade"` inserts only on request, flagged for listening.
12. **"Voiced but outside aligned words" is not a breath cue** — around number wildcards it is speech. Not used.
13. **A click detector also fires on stop-consonant bursts** (ب release, ك burst, ف onset). → Before calling an event an
    artifact, look at the original take.
14. **Praat PSOLA is random in unvoiced stretches** (repo verification: two runs differ by up to 0.55). → Seed Praat per
    phrase (`render.py`); renders are now deterministic and the repo reproduces every other sample of v8 bit-exactly.
15. **Ambiguous UI words** (desk: "Longer" read as "it is longer than it should be"). → Labels describe what is heard.
16. **Check your own measuring code** — a rounding offset (0.1 ms = 4 samples) once made 362 s of audio "differ"; an
    empty-string membership test once turned every word into a sentence end. → Sanity-check surprising numbers before
    reporting them.
17. **Score levels: RMS lies when one palette has a sub** (score sketch 1, before the user listened). RMS-matched beds were
    4 dB apart in perceived midrange. → Calibrate music on K-weighted 1 s levels (`pacer/score/render.py: mix`).
18. **Unfair A/B by accident**: matched under speech but 3.5 dB apart in the music rooms. → Match every moment the user
    will compare, not only the average.
19. **Synth note tails cut mid-sound click/thump** (FM bell at 37 %, boom at 10 % of their level). → Any audible tail is
    faded when placed.
20. **Wall-to-wall underscore fatigues** (r9, user: "a constant track might cause fatigue ... it should serve as pacing and
    attention reset"). Sketch 1 ran one continuous bed for 2:14. → Spot the score as cues with a job each; leave dry
    stretches; drop music out before key lines; change colour at chapter turns; put sound design on the turns
    (`docs/sound/score-attempts-2026.md` → Spotting).
21. **Acoustic instruments modelled from oscillators sound cheap** (r9: "it does sound cheap"; worst on strings, piano,
    pizz built from saws and sine partials). → Acoustic sounds come from recordings (sampled notes played by our code);
    synthesis is for synth-native sounds, using studio-grade engines rather than home-made numpy oscillators.
22. **A sampler that transposes the wrong way only sounds right on its recorded notes** (sketch 2, before the user
    listened: viola +401 cents, violin −199; the first spot checks happened to be on key centres). → Measure every
    instrument across its range off the key centres (`pacer/score/library.py: check_tuning`, run by `pacer libs`).
23. **A wrong argument type sent Drive uploads to the root of My Drive** (sketch 2: `mkdir` returned a dict, `upload`
    put it in `parents`; Drive ignored it). Moved into the output folder at once, verified by listing it. → `mkdir` returns
    the id, `upload` refuses anything but a folder id string; always list the target folder after an upload.
24. **Level-match by plan, not by palette gains** (sketch 2: the same event gains gave A transitions 9–18 dB louder than
    B). → Cue and event levels are set from the plan against a fixed reference; palettes only balance inside a cue
    (`pacer/score/cues.py`). Extends lesson 18.
25. **Overcorrection: one sentence of feedback turned into a mechanism** (r10). From "a constant track might cause
    fatigue ... attention reset" (r9) sketch 2 made five hard stops and two dry stretches (17 s and 22 s) in 2:17, a
    third of the excerpt with no music. User: "full of awkward frantic cuts ... top creators never completely cut the
    music so much, its only done rarely when its truly required". My measurements showed every stop and silence; I read
    them as the plan working, because the plan was the error. → Read feedback as a direction and keep what was not
    criticised (the user objected to sameness, never to music being present). When a new plan departs sharply from the
    last round, describe its shape to the user in a few lines before rendering. Spotting rules rewritten
    (`docs/sound/score-attempts-2026.md`).
26. **Three sketches synthesised every note from scratch and none sounded premium** (r9 "cheap", r10 "frantic", r11
    "does not feel premium at all"; the user: "maybe you approaching this incorrectly"). Measured on sketch 3: a drone
    layer under 126 of 137 s; less than 1 % of the music's energy above 2 kHz (dark and dull, no air or detail); A 71 %
    below 250 Hz, B 29 % in the muddy 250–500 Hz band; music 16 dB under the voice where a vendor guide recommends
    20–25 dB; no groove at all. Research (r11) shows the channels the user admires use professionally produced music
    (Johnny Harris: Musicbed; Vox: library tracks searched by composer, a coherent playlist per video) and put the craft
    into spotting and editing. → Do not compete with professional producers note by note. Get the music from a
    professional-grade source (library tracks with stems, or AI generation driven by our spotting plan) and keep in code
    what code does well: spotting, editing to the voice, transitions, sound design, mix, the session package. Never hold
    a drone or pedal under a whole passage; keep air above 2 kHz; keep 250–500 Hz and 1–4 kHz clear.
27. **Scoring without the picture** (r9–r14, six sketches, none accepted). The user's conclusion: "maybe it was a
    mistake doing it without looking at the visuals", and stock tracks "wont be easy to seamlessly adjust when the
    visuals dictate it". → Score after (or with) the picture; this repo delivers the voice session plus a music brief
    (`music/BRIEF.md`) until the user says otherwise. Re-pacing, cleaning and treatment are unaffected.

## Picture, desks and tooling
28. **A capped flex column squeezes its children** (desk build, browser test before publishing: with a long shot list the
   side panel's tab bar shrank to 20 px and the tabs could not be clicked). → Children of capped flex columns get
   `flex-shrink:0`; the tab bar is sticky inside the panel.
29. **Overlays on the picture hide what the user judges** (desk build: the paused-time label covered the corner of the
   frame). → Nothing is drawn on the picture except the user's own marks; time and frame live in the transport bar.
30. **Local previews lie about text encoding** (desk build: `python -m http.server` serves no charset, so "·" showed as
   "Â·"). The published artifact adds the charset. → For local browser checks, prepend `<meta charset="utf-8">` to the
   served copy only.
31. **An export that drops ids** (round 0 feedback: `ArtifactData list` with `out_dir` writes each note's data to
   `<id>.json` without the id inside; the first `notes_r0.json` I saved had no ids, so replies could not have been
   addressed). Caught before replying. → Save exports as `[{id, data, version}]`, rebuilding the id from the file name
   (`docs/desks.md`, skill step 1).
32. **A one-shot selection and a one-frame drawing model** (round 0, user: "it have to be a perfect selection on the first
   try"; "what if one note needs to have multiple frames annotated?"). → Everything set on the timeline stays adjustable
   (edge handles); a note holds marks on any number of frames (`draws`).
33. **An unquoted heredoc ran backticks as commands** (repo merge, 2026-12-01: a Python script passed through
    `<<EOF` lost every backtick-quoted path, which bash tried to execute; all were plain paths, so nothing ran, but two
    docs were written without them). Seen in the command output at once; restored from git and redone. → Quote heredocs
    that carry code or Markdown (`<<'EOF'`) and pass values through environment variables.
34. **A retry loop that could not see failures, and tags the proxy refuses** (2026-12-01). `git push … | tail -1 && break`
    took `tail`'s exit status, so a failed push looked like success and the follow-up steps ran on nothing (a pull
    request with no commits, HTTP 422; nothing changed on GitHub). The failing push carried a tag: in Claude cloud the
    proxy cuts off tag pushes ("unexpected disconnect") and refuses the API's tag endpoints (HTTP 403). → Test the
    command's own exit status (`if git push …; then …`); restore points are commit ids in `project.json →
    restore_points`, not tags.
35. **Wikimedia refuses this cloud machine** (Ma-Indar picture v1, 2026-12-01): the Commons API, original files,
    standard thumbnails and the Openverse image proxy all answered 429 ("robot policy") after the first one or two
    requests, and the policy wants a contact address in the User-Agent, which must not carry the user's details. One photo
    of eight arrived. → Do not plan a cut around Commons downloads from a cloud session: use the research folder's files,
    fetch Commons from the user's own machine or the Antigravity CLI, or use a keyed API (Pexels, Pixabay). Missing photos
    get a stand-in that is named on the desk (round 1: the "relief comes after" shot).
36. **Highlight boxes read off a scaled zoom were a word off** (picture v1 draft, before the user saw it): coordinates
    estimated from a downscaled screenshot put three marker sweeps on the neighbouring words (e.g. "التعبئة العامة
    لمواجهة" instead of "تُعلن حالة التعبئة العامة"). Seen in the draft frames. → `python -m editor checkmarks <p> --ver vN`
    draws every box on its crop at full resolution; check it before rendering.
37. **Two desks, one state file** (picture v1): the audio desk and the video desk both wrote
    `rounds/desk_review.json` and `.cache/desk/`, so a video round would have overwritten Ma-Indar's audio desk state.
    Caught before building. → The video desk lives in `rounds/video/` and `.cache/video_desk/`.
38. **Dashed outlines from a non-scaling stroke** (picture v1 draft): `vector-effect: non-scaling-stroke` makes Chrome
    read `stroke-dasharray` in screen pixels, so a `pathLength`-based draw-on rendered as dashes. → Draw-on paths use a
    stroke width in map units (`motion/src/map.tsx`).
39. **A whole picture direction built without a reference was rejected as amateurish** (Ma-Indar video r1, 2026-12-01).
    The user: "the entire thing is bad, looks amateurish, no premium taste at all, i couldn't leave any note". I built a
    look from my reading of "Johnny Harris" plus the research screenshots, with every element drawn in code (flat
    clippings, vector maps, plain type on a dark board, a CSS TV), and showed it as 82 finished seconds. Nothing in it had
    been measured against a real premium edit, and the user had approved no direction. Same failure shape as the six
    score sketches (lessons 26–27): synthesising what professionals craft, and judging it by my own checks. → No picture
    direction without references the user supplied, studied frame by frame (`add-reference`); before rendering a
    sequence, show the direction as a few stills or a 5–10 s test next to the reference frames and get a yes; premium
    material (real footage, real 3D/compositing, licensed or generated imagery) over code-drawn stand-ins.
40. **Direction stills with real material still read as cheap** (Ma-Indar picture r2, 2026-12-01). Six stills used the
    real headlines, the official alert, Wikimedia epicentre photos and a real-terrain 3D render, each beside its
    reference frame. The user: "it does actually feel cheap, the font of arabic feels cheap, its just default, the overall
    composition does not have texture or feel alive, images are flat and boring". What I copied from the references was
    their *layout logic* (rebuilt headline, archive frame, home timeline) and not their *surface*: the references all
    carry texture (paper grain, halation, film gate, depth of field, light, shadow, layered cut-outs) and a typeface with
    character; mine were flat vector layers on a flat matte in a UI sans (IBM Plex Sans Arabic) that reads as a default.
    And the 3D place shot cost ~13 min per frame on the 4-core Studio: too slow to iterate on. → Before stills: choose
    the Arabic typeface deliberately (researched, compared side by side, not the first free UI face); every frame gets
    surface (texture, light, depth, a camera that moves) and every photo gets a treatment (cut-out and parallax, print,
    duotone, lit object on a surface), compared against the reference *at full size*, not as a thumbnail. Iteration
    speed is part of the choice of tool: a look we cannot iterate in minutes is not for this round.
41. **Generated textures and a stock set-up read as cheap shortcuts** (Ma-Indar picture r3, 2026-12-01). I generated
    the paper, grain, dust, light leak and a walnut desk with Antigravity and laid them on as overlays, and staged the
    photo as a print on that desk. The user: "close, but not quite ... image generation is not ideal for this ... light
    leaks, you wont have control to create good effects, stuff that can be done with code ... do it in code and dont be
    lazy. the brown wooden desk, its cliche, other stuff too." → Effects that code can do are built in code
    (procedural, seeded, animatable: `docs/picture-craft.md` → Surface); surfaces come from real scans; avoid stock
    staging. Ask before reaching for a ready-made: is this the lazy version of something I can build?
42. **Iterating at 1080p on a CPU made a 15-second test take ~38 minutes** (Ma-Indar picture r4, 2026-12-01). The film
    finish ran per frame in numpy on the Studio's processor (~0.8 s a 1080p frame, two passes), every fix meant a full
    3–6 minute rebuild, and the desk preview was made twice. The user: "what took so long to create only these few
    seconds ?" then "you should not render 1080p for preview ... utilize what we have to the fullest, for a fast
    workflow ... we cant continue like this, it will take days at this pace". → Previews are 960×540 drafts; heavy
    per-frame work runs on a Colab GPU (`editor/plates.py --draft --gpu`, `editor/colab_gpu.py`), measured at 1 min 43 s
    for the same test with 9 s of GPU work; machines are stopped after every job. Before a new pipeline, ask how long
    one iteration will take and make that number small first.
43. **Official footage made the opening look cheap, and a fast zoom over a tinted map read as frantic** (Ma-Indar video
    round 3, 2026-12-02). I used the Ministry's own MA-INDAR demo (a blue slide, an iPhone home screen with badges) and a
    2.9 s zoom-out from 2.3× over NASA's purple-blue Black Marble with a hard yellow outline. The user: "dont use any
    official clips from the ministery, they dont use good editors or fund good aesthetics, its ugly ... remastering that
    ma-indar message, will still look like original but just better with no clutter"; "this feels frantic, not
    seamless, the aesthetics of the map does not feel right". And at 0:40 the date kicker sat on the title's descenders:
    "the yellow text is over the white one. and the overall layout feels wrong". → Institutional material is rebuilt,
    not shown: keep its words and structure, set it in our type, without device chrome (`motion/src/plates.tsx` →
    Alert). Big camera moves get time (a pull-back ≈ 8 s, not 3) and run under the text beats as one shot rather than as
    separate cuts. Satellite imagery is graded to the film (near-black land, warm lights), never left in its source tint.
    Title blocks: one block, aligned to the reading direction (Arabic → right), kicker above with a clear gap. Hydrogen
    QA invented two problems this round (a rotated label, a burned-in timestamp): check its claims on the frame.
44. **Counting numbers, title slides and typed quotes read as PowerPoint; a hard music stop read as dead air** (Ma-Indar
    video round 4, 2026-12-02). Four counters (13 days, 2960, 7.6 billion, 12) and slide-like text in one minute: "no
    powerpoint presentation cliches please ... you did a lot of powerpoint stuff in it". The stock music stopped 0.6 s
    before the quake over a quiet bed: "the sudden silence feels weird ... it does not hit the emotion" (Hydrogen had
    called it an impact: a model's ear is not the user's). → On-screen text only where the picture cannot say it
    (place and date, a name); never animate a number the narrator says; a drop is short and earned by a build, and a tail
    or pedal carries it. Stock tracks are retired for this channel: scores are composed to the picture.
45. **Every rebuild re-uploaded the previous build's result** (found 2026-12-02 while testing the warm GPU window). The
    job packer in `editor/colab_gpu.py` skipped the `out/` folder but not `out.tar`, the downloaded result (37 MB in
    `minute_r7_draft/job`), so each rebuild sent 49 MB instead of about 12 MB. That pushed the r6 and r7 builds onto
    the slower Drive route (over `BIG_MB`) and cost about 25 s each time. The ledger showed `job_upload_mb` at 45-54
    for every build, and I did not ask why a few changed labels needed 50 MB. → A job package holds only inputs
    (`out.tar` is excluded). Read the ledger's sizes as well as its times: a number that does not match the work is a
    bug.
46. **A public link kept the Studio awake for an hour** (inbox scout, 2026-12-02). The scout leaves after 15 idle minutes
    so the Studio can sleep, but every request reset that clock: the desk's own polling of notes (every 1.5 s) and any
    request without the key (scanners find public addresses). Found by checking the Studio's status every 10 minutes
    for an hour after the change, instead of trusting it. → Only the user's own actions count as activity (requests
    with the key, not polling; `editor/scout.py → _touch`). A cost-saving change is verified on the real machine over
    its real idle window. An open IDE tab keeps a Lightning Studio awake too: close it once the link is copied.
47. **The Drive READ ME fell behind the folder it describes** (found by the user, 2026-12-02). `bridge/` (2026-12-01)
    and the "Inbox scout link" doc (2026-12-02) were added to `Studio/` while the READ ME stayed as written by hand
    once. The Drive layout section of `docs/environment.md` had the same gaps. → The layout has one source,
    `editor/studio_layout.py`. The READ ME is generated from it; the doctor and the setup checklist compare it with
    Drive at every session start; `selftest` checks the environment doc against it. Wider rule: a fact needed in two
    places is generated from one of them, or the pair gets a check (`docs/health.md` → the ratchet).
48. **An answer given in chat never reached the user's guide** (found by the user, 2026-12-02). Asked how slips are
    caught and whether complexity would break the brain, I explained the five layers in chat and recorded the question
    in the profile, but `GUIDE.md` (the user's own reference, which the rules say every user-visible change updates)
    stayed silent on it. The user: "you sliped when i asked about these issues and didnt update the guide ... the issue
    is if it happened for something critical related to actual code, creativity, pipelines". The cause: the rule named
    changes the user would *notice*, not answers the user *asked for*; and nothing mechanical linked a recorded question
    to its answer. Wider: the next agent reads only the repo, so whatever is said only in a conversation (an answer, an
    explanation, a promise) is lost to it. → A question about how the brain works is recorded in the profile as
    "asked", with the guide section that answers it; `selftest` fails when the pointer is missing or the section does
    not exist. `python -m editor checkpoint` runs before every merge: the full `selftest`, the docs that describe each
    changed file (update or confirm), and five closeout questions, the first being "said in chat → in the brain?". The
    same day, the new shape checks (`docs/health.md` → growing without spaghetti) found nine older problems on their
    first run: three 3D tools no doc pointed to (and, behind them, a library entry claiming the 3D place was "not yet
    tried"), the default bible keeping copies of the first channel's notes, the Drive READ ME missing from the guide, a
    skill the guide gave no phrase for, and `requirements.txt` missing from `AGENTS.md`.
49. **A check passed only because this machine had run things before** (found 2026-12-02, running `selftest` in a
    fresh copy before turning on GitHub's check). `practice/README.md` names `practice/.cache/`, a cache folder git
    ignores. It existed in this container, so `selftest` passed here; on GitHub, or on any new machine, it would have
    failed. → A path git ignores is not expected to exist (`editor/selftest.py` → `_ignored`). Wider: a check proves
    itself in a fresh checkout, and GitHub's `brain health` run now gives every change one (`.github/workflows/health.yml`).
50. **The guide promised phrases that no agent doc explained** (found 2026-12-02, checking the brain from the user's
    side). "start the scout", "here's a tutorial" and "something feels off about …" were in the guide's phrase table, but
    no skill or doc told an agent what to do with them: a fresh agent, Antigravity above all, would have improvised. The
    checks ran one way only, from the agents' phrases to the guide. → Both ways now: every phrase in GUIDE §11 must
    appear in an agent doc or skill (`selftest` → `check_guide`). The three now have their homes: `docs/inbox.md`, the
    `practice` skill, `docs/health.md` → the ratchet. The same look made starting the scout simpler for the user: one
    phrase in chat instead of a terminal command on the Studio (that stays as the way without a chat).
51. **A template held one project's data** (found 2026-12-02, same check). `pacer/templates/music_brief.md`, a hand-off
    note for the separate editing agent of the two-repo days, carried Ma-Indar's own spotting map (its ten scenes, its
    times). `pacer session` copied it into every voice session by default, so the next video's package would have
    described Ma-Indar. It also repeated rules whose home is `docs/sound/`. → Retired: the sound stage reads
    `docs/sound/scoring-in-code.md` (now with its spotting step) and the channel bible; Ma-Indar's map stays in its own
    session. Rule: a file that a command copies into every project holds nothing from one project; project data lives in
    the project. No mechanical check can tell a project's data from a general rule, so this one is for the deep review's
    reading. One sentence escaped the fix: `docs/sound/score-attempts-2026.md` still said each voice session carries a
    music brief (found and fixed 2026-12-03, while rewording the old repo's mentions).
52. **The READ ME promised what nothing did** (found 2026-12-02, answering the user's "where I put my audio, and word
    level transcript and direction script"). Two promises had nothing behind them. (1) A new video's folder filled from
    the inbox: the READ ME and the guide called `input/` the user's, `docs/inbox.md` sent project input there, but no
    command made a video's folders or moved anything, and `voiceover-intake` asked where the files were instead; reading
    "input", the user thought they had to put files there themselves. (2) The bridge, "cleared afterwards": nothing
    cleared it. In two days 86 transfer copies (335 MB) and 884 command files piled up, and three of Ma-Indar's news
    clips were in Drive only as such copies (four more only on the Studio's disk). No check saw it: the docs agreed with
    each other, and none was traced to what does the work. → `python -m editor.studio_layout project` makes a video's
    folders and files the hand-over (inbox items moved, other files linked), and `voiceover-intake` runs it.
    `bridge.get`/`put` delete their copy once used; `bridge.prune` clears older leftovers once a session (first run: 965
    files, 251 MB), after the clips, the rescue voices and three photos were filed in `work/assets/` (md5-checked;
    `assets.json` points to them, `editor/kit.py` fetches them on a new machine). Each Studio item in
    `editor/studio_layout.py` names what keeps its promise (`kept_by`), and `selftest` fails when that is gone. Wider: a
    promise to the user names what keeps it; the deep review traces the guide's promises (skill `deep-review`, step 6).
    The same reading found one word with two meanings in the guide, "Studio" (the Lightning machine and the Drive
    folder): it now says "Lightning Studio" for the machine.
53. **A conversation summary blurred facts that then went into the brain** (found 2026-12-03, when the user asked
    whether the automatic summary of a long session had harmed the work). Mid-task, the session's context was
    summarised, and work continued from the summary. The repo, the user's words (identical, character for character)
    and every commit and date checked out. Two facts did not. (1) Blender MCP: the summary's "GPL-3.0 badge" and
    "telemetry on by default" went into `library/sources.json`; its files say a GPL-3.0 LICENSE plus a LICENSE-MIT,
    and by default only an anonymous usage record (your content only on opt-in), all of it off with
    `DISABLE_TELEMETRY=true`. (2) A search had found no official skill creator for Antigravity and called that
    unverified; after the summary it was written, in two docs and to the user, as "Antigravity has no official one".
    → Facts about an outside source (licence, version, behaviour) are written from the source itself at the version
    used, never from memory or a summary (`library/README.md` → sources); "not found" is written as not found, with
    its date. After a summary, re-check at their source the facts you are about to write.
    Addendum, the same day: the user remembered better. Antigravity does ship skill creation, inside the product rather
    than as a published library: the built-in skill `agy-customizations` (on the Studio:
    `~/.gemini/antigravity-cli/builtin/skills/`) and the `/learn` command (antigravity.google/docs). Both searches had
    looked for a skill named "skill-creator", not for the capability, and neither opened the maker's own docs or the
    installed tool, which sat on the Studio all along. → Before saying a tool lacks something, read the maker's own docs
    for the capability and, when we have it installed, look in the tool itself. Reading that guide also gave a check:
    Antigravity cuts a rule file at 24,000 bytes, so `selftest` now keeps `AGENTS.md` under it (20,498 bytes today).
54. **A recorded taste rule was softened into an open question** (found 2026-12-03, video round 5 notes: "the score
    does feel a bit too classic for this"). Since audio r12 the profile said "Not orchestral ... modern sound world
    first". The r7 score was still strings and grand piano, "written small and close", and the bible turned the rule
    into "open question, watch it in round 5". The user spent a note on something already known. → A recorded "no"
    stays a "no" until the user reverses it; a re-interpretation that keeps the rejected colour (here: a smaller
    orchestra) needs the user's yes before it is built, as a blind A/B or a question. Before scoring, the brief lists
    the profile's score rules verbatim (rule 8, the brief).
    Addendum, the same day: the fix over-corrected. The desk reply called "not classic" "a rule for this channel";
    the user: "i dont mean i will never use classic stuff ... the idea is the overall quality". → The rule is about
    fit and quality, recorded as such (bible → sound); a note about one piece is not a genre ban (lesson 25).
55. **A spelling "fact" overrode the user's script** (found 2026-12-03, video round 6). Three outlets wrote the
    official's name ناصف, so the desk, the README and the card changed the script's نصيف and called it a fix. The user:
    "its نصيف not ناصف. cause also other outlets use نصيف, and its also pronounced like that in the audio". Press
    spellings of Arabic names vary; the narrator's audio is the user's. → When sources disagree on a name, keep the
    script's spelling (it matches the voice) and mention the variants once; only a clear error (wrong person, wrong
    post) is changed, and then with the user.
56. **A preview built on a compressed copy, without saying so** (found 2026-12-03, video round 7). The session had no
    Drive or Colab sign-in, so the four new shots were spliced into the r7 *desk copy* (already 960×540 at CRF 25) and
    the whole minute was encoded again. The desk said "the rest is r7", not "re-compressed". The user felt it ("that's
    why it felt off ... I was wondering why") and lost time guessing: "you should always make sure everything is ready
    for me. you confused me". → Every desk round is built from the sources through the real pipeline; a missing sign-in
    is asked for at the start of the task, before building (session start, step 4), never worked around with a
    degraded copy. Anything that limits what the user sees or hears (a draft size, an old mix, a re-encode) is said
    plainly in the round's asks, in words the user can act on. `r8_shots.py` no longer splices.
    Addendum, rebuilding it the same day, three more gaps that would have cost the user time, each now a check: the kit
    did not restore depth maps, a renamed photo or the score (it now remakes depth maps on the CPU and the asset list
    carries the others; `editor.plates` names every missing file before a machine starts); the desk reused a cached
    preview when only its quality changed (the quality is now in the cache name); a `colab exec` hung 20 min without
    starting the job (`colab_gpu._exec_started` checks at 2 min and sends it again).
57. **A new chat used what it had instead of making things ready; Colab was asked once per GPU** (found 2026-12-03,
    the user, the chat after video rounds 5–8: "I thought it would make sure everything is ready, but it didnt" and "i
    cant weight an hour just to preview one minute"). What went wrong, in that chat's own record:
    - It deferred the Drive and Colab sign-ins ("asking you for two sign-ins would have held things up"; GUIDE §2 even
      said Colab comes back by itself and Drive asks "only when needed"), then built round 7 on a desk copy (lesson 56).
    - Round 8, rebuilt properly, took 53 minutes: 11 of sign-ins in the middle of the work (the doctor waited 3.5 min
      on a sleeping Studio for the Colab copy); a `colab exec` that never started, unnoticed for 20 min (the agent
      waited in 10-minute blocks with no expected time); then T4, L4 and A100 asked one after the other for 3, 2 and
      1.5 min, all refused (Colab's 503s are usually brief), and only then 6 min on the CPU.
    - The hang check added that day could never fire (it took the watchdog's /content/.lease, written as soon as a
      machine is taken, as a sign of life). My first replacement, a second exec, waited behind a running job, so a long
      job would have looked unstarted and been sent twice: found by testing on a machine, before it shipped.
    - The kit stopped at the first refused download (a news site's 403 for Nassif's photo, never kept in Drive), and
      round 8's own shots existed only on that chat's machine: the next chat could not have rebuilt the minute.
    → Checks, not intentions. `python -m editor ready` is the first command of a working chat and prints every missing
    sign-in link at once, for the first reply. `editor round` refuses a video without a build stamp (or a written
    `made` line) and shows the user how each round was made. Builds ask for T4 and L4 side by side from their first
    second, again and again, while this machine's CPU starts the same job; the first finished wins (`colab_gpu.Ask`,
    `plates.race`), with a progress line every 30 s. A job that never starts is caught in about a minute through the
    machine's file list. The kit carries on past a refused download, makes our own shots (`made_by`), and `kit --keep`
    puts what we made or fetched into Drive. Measured after: the one-minute draft in 2 min 46 s with a T4 refused once,
    2 min 28 s on a warm T4.
58. **The desk made the user wait for the whole video before it played** (found 2026-12-03, the user's screenshot of
    round 8: "Loading the video... 28.0 of 72.7 MB"; "imagine how annoying that would be when I continue adding the
    rest, and having to wait for entire thing to start my review"). The page fetched every byte-split part, joined them
    and only then played: about 30 s for one minute at 20 Mbit/s, and a whole video would not even fit an artifact.
    → The desk streams (`media.stream`, `review-desk/video.html`): 4 s fragmented-MP4 segments in Media Source, playing
    after the first (2.5 s), a jump loading its own segment first (1.8 s), memory kept bounded on long videos, and a
    per-round byte budget. Two traps found on the way, both now in the code: a B-frame offset and AAC priming moved
    every frame (by 2 frames, then by 21 ms: a parked desk showed the frame before), so there are no B-frames and the
    sound is shifted instead; and artifacts serve files by extension, so segments are `.mp4`, not `.m4s` (a playlist,
    `.m3u8`, cannot be published at all). Checked in the real artifact viewer, not only a local copy.
59. **Checks done frame by frame, and a shortcut tool where the user would see it** (found 2026-12-03, the user after
    rounds 7–8). The chat of those rounds re-checked frames over and over for fine detail: "slow and burns quota ... the
    AI vision is not that perfect, cause sometimes it get stuck, or even make a good result bad. that why the desk for".
    And Nassif's 2.5D used the smallest depth model on a CPU, one image warped: "the depth map it used to create 2.5D
    for nassif image gave bad result", though the library already named the layered pipeline. → Before a desk round,
    `python -m editor qc` (automatic checks, about 10 s) and one look at one contact sheet of what changed; frame-exact
    looks only for the user's marks and in practice drills, where imitating a look pixel by pixel is the point. Tools
    are chosen by the result (AGENTS.md → extending the toolbox): the best one the licence allows, on a GPU when it
    needs one; each technique's library card records where it fails (`technique.photo-depth-parallax` → avoid people
    close-up; backlog `picture.layered-2p5d`).
    Addendum, the same day: the fix over-reached. It wrote "the best tool whose licence allows YouTube" into the rules
    and marked models "not for YouTube". The user: "most tools out there wit non commercial use do have a yearly revenu
    cap and or mean to not profit from the model like building a saas from, but allow using it in content creation even
    on youtube, everyone does it. this rule you backed in might become a bottleneck or detrimental to quality results
    when hit with complex walls that only specific tooling can solve". → A tool's licence is read and noted in one
    line, never a veto on quality; `borrow adopt --install` runs a tool from its source under any licence (only copying
    its files into the repo needs a free licence). Assets that appear in the video (footage, music, fonts) keep their
    own rule: source, licence and credit (AGENTS.md → hard rules).
60. **A GPU job threw away finished work because its last step failed** (found 2026-12-03, video round 9). The first
    `colab/still_motion_job.py` rendered both SHARP moves for Nassif (after gsplat compiled its CUDA kernels for 782 s
    on a T4), then failed installing the layers' libraries (`simple-lama-inpainting` pins an old pillow that does not
    build on Colab's Python 3.13). The job exited 1, `run_job` raised before downloading, the machine was stopped, and
    about 20 minutes of GPU work were lost. Two setup slips in the same session: `setup.sh` never installed
    `lightning-sdk`, and `ready` only recognised Google's sign-in links, so the Studio's sign-in silently failed.
    → A job's independent parts run on their own (`part()` in `still_motion_job.py`: a failure is recorded in
    `timing.json`, the rest still comes back); independent parts go to separate machines in parallel; a slow one-time
    build (gsplat's kernels) comes back with the results and goes up with the next job. `setup.sh` installs
    `lightning-sdk`, `doctor` checks it on a cloud machine, and `ready` reads Lightning's link too.
61. **A model asked to listen, and a round that took 50 minutes for it** (found 2026-12-03, the user after video round
    10). Round 10's score was composed and rendered in about 15 minutes; then three Hydrogen listening passes, the
    rework they drove and scripts written to check their claims (onsets, transients, spectra) took about 23 more. Its
    ears were wrong as often as right (a marimba called a celesta, pads where none played, highs that measured
    0.01 %). The user: "hydrogen doesn't actually hear like a human does, its not reliable ... top tier ai models ...
    can plan and compose good stuff, and finetune with feedback. but relying on a model for hearing is a bad approach.
    the hearing verdict is me. this took too long". → No model listening passes on music or sound, by any agent.
    A score is composed with craft and taste in one pass, rendered, checked only for objective faults a number settles
    (clipping, loudness against the target, the voice pocket, nothing playing past the picture), and published. The
    user's ears tune it, round by round.
62. **"Too classic" answered with new timbres on the old score, written to the cut list** (found 2026-12-03, video
    round 10). Both modern palettes kept r7's composition and only re-voiced it (felt piano, frozen piano, marimba,
    gong), darkened with filters; the effort went into processing, levelling and checks, not into the story. The
    user: "its bad, even the previous one was better. its not contextual at all, it didnt match the story, the visuals
    vibe". The bible already said the point was "the overall quality", not a genre (lesson 25 again: a mechanism, not
    the direction). → A cue starts from a story spotting sheet: for each scene, what we see, what the narrator says,
    what the viewer should feel, and what the music does (enters, holds, lifts, turns, steps back). The music is
    written from that sheet; the sound world is chosen per scene to serve it, never swapped in wholesale.
63. **"The previous one was better" read as "do more of the previous one"** (found 2026-12-03, video round 11). After
    round 10 was rejected, round 11 reworked r7's score scene by scene instead of writing anything new. The user: "i
    expected you to make something new, q new more fitting genre, I didn't expect you to just recycle the older one
    because I just said that its better than the bad stuff you created earlier". A comparison between two rejected
    things is not an approval (lesson 25 a third time). → After a rejection, the next version is new work aimed at what
    the user asked for in the first place; an earlier version is a base only when the user says so. When the direction
    itself is open (a genre, a channel's sound), the user picks it at the fork, in one question, before the build
    (round 12: the investigative pulse, picked over a modern Moroccan palette).
64. **A genre shipped against a rejection already on record** (found 2026-12-03, video round 12). The investigative
    pulse rests on a steady ostinato under the voice; the music brief already held "a constant track becomes boring
    after a while and paradoxically distracting" and a busy beat "too distracting". The risk was named in the chat and
    shipped anyway. The user: "this clock one is annoying, and does not feel premium". → When a genre's core goes
    against a recorded rejection, say so at the fork, with the user's words, before they pick; a pick does not cancel
    the rejection.
65. **Six research agents on a four-core Studio, and the reports kept only to the end** (found 2026-12-04, the whole
    video's footage research). Six `agy` jobs plus their downloads and ffmpeg saturated the Studio; its bridge stopped
    answering for 35 minutes, and the restart that brought it back lost all six written reports (the downloads
    survived on disk). The shots were then picked from contact sheets. → `editor/agy_research.py` caps the jobs at the
    machine's cores minus one (default 3); give a job 25 minutes, not 50, and poll the bridge sparingly (Drive's
    per-minute quota also ran out from polling).
66. **A compilation instead of an explanation** (found 2026-12-04, video round 14, the whole video). Each sentence got
    its own clip, a cut every 3–4 s, most of them b-roll that only illustrated a word ("Eid night" → a crowd, "Ukraine"
    → a street). The ideas were never shown working; the viewer reoriented at every cut. The user: "too much
    disconnect, cuts, unrelated b rolls ... looks like amateur compilation, not well thought well paced video". The
    pace rule ("a visual change every 1.5–3 s") was met with cuts, when it means change inside a shot. → A video is
    planned as a visual spine first (one world the camera travels, one phone, the ideas drawn as they are said); a clip
    goes in only for proof or weight, held 5–8 s, entering from its place in the world. The shot table checks it:
    footage windows per minute and the share of time that explains (`projects/ma-indar/picture/r15_spec.py` → `spine_report`).
67. **Three hours for a round, most of it waiting on this machine's CPU** (found 2026-12-04, the user after round 16:
    "why this took so long?"). Round 15's world rendered on 4 CPU cores (~0.8 s a frame, ~40 min a pass), scene after
    scene, while Colab and the Studio sat idle; two full passes were thrown away for faults one still per beat would have
    shown. → Before any batch render, a still sweep: one frame per beat on one sheet (round 17 caught the timeline's
    broken camera this way, before rendering). Render only what changed; spread scenes across machines (backlog
    `picture.render-across-machines`).
68. **Effects applied to everything, and one stage overused** (found 2026-12-04, video round 16 notes). Grain and glow
    went on every frame by default ("makes the video look low res ... my eyes feel a fatigue"); footage sat in framed
    windows over a map that never left ("goofy", "using map as background all this time, its distracting"); a timeline
    was text on a blurred map ("like a powerpoint"); maps zoomed past their source's sharpness ("blurry"); a sliver fill
    judged on screen size made lakes flicker. → Every effect is chosen for a shot, never global (the clean finish: no
    grain; local contrast and a light sharpen); footage plays full frame, entering through its place only when the place
    matters; diagrams and timelines get a clean stage; a map never zooms past its source (R ≤ 4500 for Natural Earth);
    map masks are judged in real, not screen, size (editor/reliefmap.py).
69. **A look change rebuilt the whole film, and the round's time was misreported** (found 2026-12-04, the user after
    round 17: "why this is taking so long, just these few fixes took almost two hours ?"). The session log shows 53 min
    from the notes to the merge: ~9 min reading notes and writing code, ~35 min waiting on renders, ~9 min joining,
    publishing and merging; I had reported "about 1 h 45 min". Two thirds of the wait was dropping the grain from scenes
    4-10, which changed nothing but the final finish yet rebuilt every plate (scene 7 fell back to this CPU for 24 min).
    → Times reported to the user come from the session log, never an estimate. A finish-only change re-runs the finish
    over the kept picture (backlog `picture.finish-only-pass`), never a full rebuild.
70. **The slow route by default** (found 2026-12-04, the user after lesson 69: "its seems you default to chose the
    slowest routes, you have access to more powerful machines like colab's instances ... yet you leaving me painfully
    waiting each time"). Three rounds rendered the world on this machine's 4 cores while Colab had 645 units and
    machines in seconds; the fix sat in the backlog as an idea since round 15. A profile then showed half of every map
    frame was waste: all ~8,600 country outlines converted and projected one by one, four times a frame, visible or
    not. → Before a long render, profile one frame and fix the waste (the map: 0.68 → 0.19 s a frame, the same pixels);
    long renders go to the farm (`python -m editor.farm`; `r15_world.py render` uses it by default, `--here` for a
    check); a speed item of impact 3 is due (`python -m editor improve`, the checkpoint lists it) and is built before
    the next round on its path, not filed. Round 17's world: ~10 min before, 5.6 min after the profile alone, 3.3 min
    on the farm (lesson 71).
71. **A settled point built again, wrong** (found 2026-12-04, the user: "The refusal of colab is in most cases just
    temporary, especially for l4, t4 and cpu only machines, one refusal is not final. I thought this point was settled
    in the Brain?"). It was: `colab_gpu.Ask` asks again and again (their words of 2026-12-03, lesson 57). The new farm
    asked once per machine with its own `colab new`; one 503 was then reported as "Colab refused every kind all day",
    while the asker's own logs that morning showed T4s after 1 to 8 tries, and scene 7's slow build was no refusal (a T4
    came at once; its run never delivered, and nothing recorded why). The farm also released unnamed machines, which
    the brain forbids (`strays`: they may be the user's). Through `Ask`, three machines came on the first try in 9-11 s
    and round 17's world took 200 s. → One asker: `selftest` fails any other code that asks Colab for a machine; a
    refusal is reported as tries and wait, never as an outage, with the asker's log as evidence; no tool releases a
    machine it did not name; a build records what its GPU side did (`gpu_run`, `gpu_err` in the build stamp).
72. **Speed rules that lived in one engine** (found 2026-12-04, the user: "did you update the brain to never do these
    mistakes? I dont mean for just this project but for all future project, to always figure out the fastest render
    and build route ... for every project, even practice drills, studying from reffrenceses, libraries ... I don't want
    to wait an hour or so for few preview minuets, that's insane ... this should work also for pure antigravity").
    Lessons 70-71 fixed one engine: its loop, its farm hooks, its caches. Three older shot modules, the drills and any
    future engine each carried a render loop of their own, and nothing measured a new engine before it ran. → One
    machinery for every frame drawn in code (`editor/engine.py`): a project writes `frame()` and a few hooks and gets a
    profile with suspects, a time budget (2 min + 1.5 x the picture) that refuses a slow render without a written
    reason, the fastest route (here or the farm) and a chunk cache (one label changed: 250 of 336 frames rendered
    again). `docs/speed.md` is the guide for every agent and every kind of work; AGENTS rule 7, the workflow, the
    practice and library guides and five skills point to it; `selftest` refuses a new render loop of its own.

73. **The brain was written for agents that remember it, and nothing made them** (found 2026-12-04, the user after the
    Desk-check chat: "the AI often goes against the brain, it does not consult it or improve or anything ... should I
    always include in a prompt and every message/reply to look at the brain?"). Lessons 57, 64, 70, 71 and 72 were each
    a rule the brain already held. That chat's requests carried 360-640k tokens of context, so `AGENTS.md` was a very
    long way back, and the repo had no hook for either agent (the Gemini cold read said so too).
    → The brain is pushed, not pulled. Hooks in both agents (`editor/brain.py`; `.claude/settings.json`,
    `.agents/hooks.json`) put the state and the rules in front of the agent at the start of a chat and after a compaction,
    add `brief` (the lessons, the channel's Don'ts, library entries and skills matched to the message) to every message,
    and ask for `checkpoint` once before a turn that changed files ends. `ready` leaves a stamp the hooks read.
    `selftest` fails when a hook is missing. Tested end to end in Claude, and in Antigravity on the Studio for its start and
    message hooks (its end-of-turn fix only on the hook itself: lesson 84's review). The user never has to mention it.
74. **"Every version is kept" was promised and not done since round 8** (found 2026-12-04, deep review; GUIDE §9, the Drive
    READ ME). The skill step said "upload the render ... when there is one": rounds 9-17 were never uploaded,
    `project.json → desks.video.rounds` said 9 at round 17, and the chats that built them are gone. → `editor round` starts
    the upload by itself (`editor/storage.py → keep`; `rounds/video/kept.json`), sets the counter, and `checkpoint` says
    when a round's render is missing. The gap for rounds 9-17 is recorded as lost, not papered over.
75. **A guard nobody had seen fire** (found 2026-12-04). The orphan-doc check could never flag a doc directly under `docs/`
    (the folder's name was always in `AGENTS.md`); a `python -m editor …` line in a module docstring or a library entry was
    never checked (`editor/bridge.py` said `python -m editor bridge`; a retired tool stood "proven"); six backlog items had
    the wrong types, so `improve --for` never matched them. → `editor/review.py` plants each guarded fault in a scratch
    copy and `selftest` must object (11 canaries, run by GitHub too); each deep review's findings are lines in
    `improve/findings.jsonl` with their guard and a command that proves it, and a finding that comes back is `recur`red:
    its class was not closed.
76. **One agent per project was prose, and almost everything was shared** (found 2026-12-04, the user: "I never thought
    about working with multiple projects at same time"). Nothing stopped two chats on one project; `AGENTS.md → Current
    state` was a dated file every checkpoint had to edit; `ready` took the newest project even when another agent held it;
    `session-start` told an agent to merge any branch ahead of `main` (another agent's unfinished work); `colab_gpu sweep`
    and the doctor's advice would stop another chat's machines. → claims (`editor/claims.py`), where a project stands said
    once (`status`), union merges for the logs, lesson numbers checked, a merge rule that excludes held projects, and a
    sweep that stops only what this chat started.
77. **The Studio kept everything** (found 2026-12-04, the user: "its storage gets larger, which costs money even when
    idle"). 31 GB in its home: Antigravity's history of our jobs 7.6 GB, growing 0.7 GB a day; a Blender nobody had touched
    in 598 days; reference videos; score renders. The docs said Drive `work/` is "cleaned when it is done" and nothing did
    it (while the picture kit rebuilds from it). → `editor/storage.py` (keep / auto / ask rules, a report, `--clean` only
    when the user says so) and `close <p>` for a finished project; `work/` is kept.
78. **`ready` skipped Colab and the Studio for the project in picture work** (found 2026-12-04, the Gemini cold read).
    `needs()` read the first word of the stage text; "desk round 17" was not in its list, so the first command of every
    chat asked only for Drive. → Anything not plainly voice work needs Colab too, and `selftest` checks it for each
    project in work. The same read found a stale `kit_missing` (it looked only at `minute_*` specs).
79. **A round's notes could not leave the page they were written on** (the user, 2026-12-04: "what if I go to pure
    antigravity to continue?"). Notes on a claude.ai desk live in that page's database, readable only by Claude; the
    documented ways were "paste them" or "enter them again". → "Notes to go" on both desks, and `python -m editor desk
    import` (`docs/desks.md`); the other direction was already git.
80. **The handbook said the repo is private; it is public** (found 2026-12-04, minutes after the merge, by reading the
    fact from GitHub while answering the user's sign-in question). The sentence came from an assumption, in the one page
    the user was going to believe without checking. A public repo also means the user's unpublished script and notes are
    readable by anyone (no keys or emails: scanned, files and history). → A fact about an outside system (visibility, a
    price, a limit, a menu name) is read from that system before it is written, or the page says it was not checked.
    `python -m editor doctor` now prints the repo's visibility live, `selftest` refuses a setup page that states it (canary
    `outside-fact`), and the page is true either way. Whether it stays public is the user's call (F-0033).
81. **Notes closed as tickets while the cut kept fading: the machinery did process, not craft** (found 2026-12-04, the
    user: "I noticed its lazy, I dont mean writing code lazy, its taste lazy"). Their notes say it round after round: r5
    "it just have this fading transitions, sure there must be a better way to do it", r7 "you can use any good method you
    can think off", r16 "there must be a pro way to make it better", "solve this kind of problems in any other shots".
    Causes: each note was fixed at its timestamp and its class never swept (round 17 rebuilt 0:00-2:55 and waited for
    their word before the rest); the engine's transition words were `fade_in` and `fade_out`, and the library held no
    moves, so "immersive" retrieved nothing (a library card needed two of the user's literal words, and synonyms made a
    short ask look long); lesson 59's "never frame-by-frame, the user's eyes find the rest" grew into "do not judge your
    own work"; the skills sent "make it immersive" to `practice` and `borrow`, which need a reference; the bible's picture
    language read "not decided", only Don'ts to aim away from. → `docs/direction.md` (hear the feeling, sweep the class,
    treat instead of default, sketch what is new, build the move, screen the tells) with a dictionary of the user's own
    words; 14 `craft.*` cards; `python -m editor tells` inside `qc` (plain dissolves, dead holds, constant-speed moves,
    soft zooms, flicker, frantic bursts: measured on small frames, no frame-by-frame); the brief indexes the dictionary
    rows and the short-ask gate counts the ask's own words; rules 2 and 8 reworded (craft is the editor's, forks the
    user's); a positive picture language drafted in the bible for the user's verdict. Guards: `selftest` plants each
    tell and each dictionary phrase (canaries `tells-detector`, `direction-words`).
82. **Two projects touched on one day were ordered by directory order, and a checkout that fell behind main was never
    noticed** (found 2026-12-04, the user's questions: "check desk, how would it know which?", "every change or update to
    the machinery ... enforce it for both"). `ready` took the first project with the newest date, `claims` sorted by
    name: two pickers, one coin toss; "check the desk" read no desk. The start-of-chat text said nothing of main moving
    on, so a persistent clone (Antigravity) worked with old rules. → one order everywhere (`claims.rank`: date, last git
    change, name); `docs/desks.md` says which desk "check the desk" means; `brain.behind_note` fetches and says how far
    behind; `selftest` proves both on throwaway repos (canaries `project-order`, `stale-checkout`).
83. **The machinery made a careful technician of a creative model** (found 2026-12-04, Opus at max looking at round
    17's frames after the user's "taste lazy" note; lesson 81 had found part of it). The three minutes rebuilt on the
    round 16 notes carry 17 stock tells (9 plain dissolves, 4 constant-speed moves, 2 bursts, 2 flashes); the platforms
    shot the user called boring became footage folding into a feathered blob over a top-down map, labels fading in, the
    souk growing out of a blob and cut 0.4 s later. The same model makes something cool in a bare chat; here, at every
    turn, it was told to be careful and fast and never to judge its own work:
    - the start of every chat printed only process (sign-ins, claims, checkpoints, speed), nothing of the editor's stance;
    - `docs/workflow.md` said after a build "fix only clear errors ... and let the user's notes direct anything finer"
      (lesson 59, a ban on frame-by-frame fault-hunting, read as a ban on polish);
    - the bible held a growing list of Don'ts and no do's: the dissolve, which breaks none of them, was the safe answer;
    - the engines had one ease, no camera with depth, no motion blur, no light: every move scaled or faded a flat picture;
    - lessons 67-72 pushed every round to the quickest build, and nothing said speed never comes out of the look;
    - no step set a video's direction before cutting; the look was the channel's, and lesson 81's fix drafted a fixed
      channel "picture language" that the user then rejected ("each video might command unique style").
    → The editor's stance opens every chat (`editor/brain.py` → `EDITOR`; `AGENTS.md`); each video opens with its own
    direction (`docs/direction.md` → 1, `docs/workflow.md` → 0); a watch-back pass before every desk and one proposal per
    round; "instead of" pairs for the Don'ts; `editor/moves.py` (eases, a camera with pitch, haze and depth of field,
    motion blur, push-through, whip, glow); the tell `flash`; speed only from machines and renders (rule 7).
84. **A deep review and five follow-ups ran on Sonnet, and nothing said so** (found 2026-12-04, the user: "I didnt notice
    that sonnet 5.5 was the model doing this ... the machinery deep review and improvements is opus 5.5 max's job not
    sonnet"). The chat was opened with Sonnet selected: 1,244 replies from 13:55 to 20:16, pull requests #75-#80. Its
    engineering held up on review (selftest, the scoreboard, the hooks, the claims, Antigravity's own hook docs); its
    judgment calls slipped: lesson 85's storage rule, "taste works by design" as the answer to the user's taste question,
    a fixed picture language for the channel, "should practice drills and looks stay?". The hooks receive the model
    (Claude Code: `model` at the start, `effort` as `{"level": ...}` in every hook; Antigravity: `modelName`) and never
    said it. → Every chat's first reply names its model and effort (the start-of-chat hook prints it, with a warning when
    it is not Opus at high or max); a deep review or a change to the brain asked of another model is flagged before work
    starts (`brain.heavy_note`); `AGENTS.md` → models and effort; `selftest` proves both (canary `model-guard`).
85. **The Studio's tidy-up would have deleted the studies of the user's references** (found 2026-12-04, reviewing pull
    request #75). `editor/storage.py` removed `~/work/hydro` after 7 days and `~/work/study` after 14, "the moments are
    in references/", while the reference cards only point at those files: Hydrogen's 318 "must study" moments and the
    contact sheets of reference set 1, the brain's main evidence of the user's taste, one `ready` away from going (from
    2026-12-08). → Both are `keep` until archived to Drive (backlog `storage.archive-reference-studies`); `selftest`
    refuses an automatic rule over any Studio path a reference or drill names; only the videos themselves, which come
    back from their link, may go (canary `reference-studies`).
