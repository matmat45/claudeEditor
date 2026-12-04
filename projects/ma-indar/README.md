# ما-إنذار (Ma-Indar)

Faceless investigative explainer in Moroccan Darija about Morocco's cell-broadcast emergency alerts. 74 directed blocks in
10 scenes. Take: Gemini TTS → RVC v2 (40k), one continuous file, 10:31.86 mono 40 kHz.

**Status (2026-12-03):** voice done (**v9** session). The opening minute (0:00–1:21.7) is in review on the video desk
(round 5: picture r7 with an original score composed in code). The six old score sketches (r9–r14) were set aside; the
score is now written to the picture (`score/`). The user's idea (2026-12-03, borrowing ready-made skills and tools) is
built; round 5's notes are next. Checkpoint: `project.json → status`.

Video Review Desk: https://claude.ai/artifact/GMdftcNEwT1hqabwQDzHHv · Audio Review Desk:
https://claude.ai/artifact/4gdXJD8e6a27nzUsp7vqHm (both private to the user). Drive: see `project.json`.


**Next:** read the notes on desk round 14 (the whole video) and rebuild only the scenes with notes
(`plan_full_video.md` step 7); the score after the picture.
## Files
| path | what |
|---|---|
| `project.json` | Drive ids (take, script, transcript export, folders, previews), desk URL, status |
| `script/m-indar_directed.md` | the directed TTS script (blocks, styles, listener map) |
| `data/words.tsv` | Gemini transcript words (0.1 s) |
| `data/map.json` | pause map: 225 gaps, block boundaries |
| `data/words_aligned.json` | forced alignment of all 1,484 script words |
| `data/clicks.json`, `clean_zones.json`, `declick.json` | cleaning record |
| `edits/edits_v1..v9.json` | decision lists (history; formats evolved, see below) |
| `renders/paced_v9.log.json` | current render log (copy map); v8 and `renders/history/` older logs |
| `rounds/` | Review Desk state, feedback export (r5–r8), blind tests and chat feedback (r1–r4) |
| `session/` | the voice session package (v9): the picture stage's input |
| `picture/` | plates specs per version (`minute_r5..r7.json`, `test_r4.json`), the asset list with sources and licences (`assets.json`; since 2026-12-02 every clip and photo has a Drive copy in `work/assets/`, fetched on a new machine by `python -m editor kit ma-indar`), stills r2–r3, the v1 cut (round 1, rejected; its engine was retired on 2026-12-02) |
| `rounds/video/` | video desk rounds: round files, notes and ratings per round, shot lists, Hydrogen QA passes (`qa/`) |
| `research/` | research jobs sent to Antigravity and their answers (footage, type, textures, QA) |
| (not kept) | score plans, palettes and sketch logs were left in the re-pacer repo, which the user chose to delete (2026-12-03); lessons in `docs/sound/score-attempts-2026.md`, sketch audio in Drive (`project.json → archive`) |

## History (what each round taught)
| round | version | what changed | user feedback |
|---|---|---|---|
| r1 | v1 | +0.1–0.5 s on 35 pauses, R2 stretch on 4 blocks | stretches metallic; pauses unnoticed except the opener |
| r2 | v2 | contrast redesign: 104 decisions, scene breaks 2.5–4 s; stretch blind test | PSOLA (B); "some feel a bit draggy … music" |
| r3 | v3/v4 | PSOLA back; inhale level blind test | inhales removed (B) |
| r4 | v5 | voice realism chain blind test | chain C |
| — | — | Review Desk built (scrub, zoom, notes, ratings) | "UI is great" + asked for scrub/zoom |
| r5 | v5 | first desk round | 10 inhales, 8 artifacts, a cut word (تفكر), remove 8.6, 2.1→2.2 too long |
| r6 | v6 | pause cleaner, no gate, de-click, 8.6 removed | 4 whispered word endings clipped |
| r7 | v7 | forced alignment + word guard | pauses around "حي ولا عمالة", 7.7 rushed, a hum, 3 ratings |
| r8 | v8 | onset rule, new pauses, faded 7.7 beat | signed off; 8.3→8.4 too long |
| r9 | v9 + score sketch 1 | 8.3→8.4 2.0 s; score plan + two palettes on 0:00–2:14 | no pick: "it does sound cheap"; a constant track fatigues, music should pace and reset attention (refs: James Jani, Johnny Harris, Sam Ellis) |
| r10 | v9 + score sketch 2 | 5 cues with drop-outs and transitions, 66 % music; A electronic vs B hybrid organic (blind) | rejected, no pick: "full of awkward frantic cuts ... top creators never completely cut the music so much" |
| r11 | v9 + score sketch 3 | one continuous composed score (7 overlapping sections, theme, plan-set dynamics, thinning under key lines); A vs B blind | rejected, both: "that drone becomes annoying ... does not feel premium at all ... maybe you approaching this incorrectly" → research, change of approach proposed |
| r12 | a new score, the investigative pulse (desk round 12) | the genre the user picked: a plucked clock (VCSL kalimba, mbira), VSCO pizzicato bass, a muted frame drum heartbeat, shaker, toms, concert bass drum hits, reversed piano swells, piano for the grief (`score/ma_indar_r12.py`, story sheet in its docstring). The clock stops only at the quake and restarts on "no longer enough". Rendered 4.5 dB under r7, mixed at −14.5 dB (r7: −19) | rejected (chat): "try something else, this clock one is annoying, and does not feel premium" (lesson 64) |
| r13 | a new score, atmospheric (desk round 13) | the user's pick after r12: bowed vibraphone, bowed psaltery, wine glasses (VCSL), low strings very soft, close quiet piano, hits (bass drum, gong −5, low piano, sub), reversed swells, an ocean-drum wash under the quake; a beat only in the build and the planning; new motif A-D-E (`score/ma_indar_r13.py`). −17.8 LUFS rendered, mixed at −17.6 dB | parked by the user before listening: "we will comeback to score later" |
| r14 | the whole video, draft 1 (desk round 14) | 0:00–11:21 as one draft, no score: the opening minute as r9 (its score left out), then scenes 2b–10 from one shot table (`picture/full_table.py` → `full_spec.py` → `full_s*.json`), footage found by six Hydrogen jobs and picked on contact sheets, made shots in code (`picture/full_shots.py`: the Casablanca broadcast explainer on OpenStreetMap, the calendar, four disaster zones, the settings screen), each scene built on Colab and joined (`editor.join`). One placeholder (Canada 2020); the Casablanca drone shot carries a watermark | (awaiting notes) |
| r12 | v9 + score sketch 4 | real tracks (Scott Buckley, CC BY) retargeted to the story: thinking/feeling map, beat splice, fader rider, 20 dB under voice | "other than this orchestra stuff, it feels too classic for me" |
| r13 | v9 + score sketch 5 | modern beats and electronic ambient (Broke For Free, Zabriskie, Kai Engel; CC BY) retargeted | one note: hook "too distracting" |
| r14 | v9 + score sketch 6 | calmer hook, blind A/B (Tumult vs Zabriskie) | no pick: score moved to the editing phase; voice-only session v9 delivered |

## Picture rounds (video desk: rounds/video/)
| round | version | what changed | the user's verdict |
|---|---|---|---|
| r1 | picture v1, 0:00–1:22 | first pass: 22 shots from the research folder (clippings, Ministry demo, maps, counters); voice v9 + the real alert tone; no music or effects yet | rejected whole, no notes: "looks amateurish, no premium taste at all ... just scrap this try" |
| r2 | six direction stills (no render) | after studying reference set 1: real headlines rebuilt, the official alert rebuilt, real-terrain 3D Atlas at night, Wikimedia epicentre photo in an archive frame, home timeline | "it does actually feel cheap, the font of arabic feels cheap ... composition does not have texture or feel alive, images are flat and boring"; 3D too slow to iterate, parked |
| r3 | three re-treated stills + type sheet | real footage found by Antigravity (2M bulletin, CCTV of the quake), generated textures, photo as a print on a lit desk, 8 OFL display faces on the same frame; craft rules `docs/picture-craft.md` | "close, but not quite": real textures not generated, effects in code, the wooden desk is a cliché; Alexandria for now |
| r4 | 15 s moving test (desk round 2) | 0:37.6–0:52.6: CCTV of the quake, Talat photo with depth parallax, rescue (rescuers' voices, channel music removed), drone over the village (wind in code); finish in code (`editor/finish.py`), Alexandria; Hydrogen QA'd the sound | "I cant decide how I feel for short clip like this ... not enough for me to feel the flow": build the whole minute |
| r5 | the whole opening minute, draft (desk round 3) | 0:00–1:21.7, 23 plates: Polisario footage + 13-day counter, official MA-INDAR demo, NASA night maps of Africa and Morocco (outline in code), Guelmim/Tata photos with depth moves, Safi witness footage, 2M bulletin, Ourika, the r4 test, Nassif's quote over the dam, relief tents, 7.6 bn / 12 counters, Safi souk, Ksar El Kebir drone, the alert in hand; voice ducks every other sound; coded alert tone; 960×540 built on a Colab T4 in ~2 min; Hydrogen QA twice (`rounds/video/qa/`) | Ministry clips "ugly" (remaster the alert, no clutter); map "frantic, not seamless", look wrong; 0:40 date on the title, layout wrong; add a music draft |
| r6 | opening minute with round 3 applied + music draft (desk round 4) | alert remastered in code over the night map, one 8.6 s pull-back Morocco → Africa, cinematic night grade, right-aligned Arabic title blocks, credits bottom-left; score: Chris Zabriskie (CC BY 3.0) ×3, ducked; Colab outage → local CPU fallback added | counters and slide text "PowerPoint ... cliche"; stock music "off and abrupt", no freedom; the silence before the quake "does not hit the emotion"; music route: "compose yourself with code ... without ai generation" |
| r7 | no PowerPoint + an original score in code (desk round 5) | counters, title slide and typed quote removed; alert card holds the name; score composed to the picture on a tempo map (12 sections), VSCO 2 CE strings + Salamander grand, motif D-F-E-A, rendered on the Studio (`score/`); Hydrogen QA ×3 (`rounds/video/qa/`) | score "too classic" (2nd time → modern palette); Africa map "too dark and not clear", wants a premium animation that shows the idea; the alert only fades; show who Nassif is; place the 12 platforms on the map (`rounds/video/notes_r5.json`; replies posted with the plan) |
| r8 | stills for the new direction (desk round 6) | the user's answers (2026-12-03): classic is fine where a scene calls for it, the point is overall quality; no phone notification on a 16:9 frame, no annoying tone; one map language per video; "use the best" picture of Nassif. Built: `editor/reliefmap.py` (relief globe, two looks, blind A/B, key `rounds/video/round6_key.json`); the alert drawn by light over Morocco, held, laid onto Rabat as the rings' source; Nassif on his MAP interview photo with name and role (`picture/stills_r8.py`). Name: the user keeps نصيف ("other outlets use نصيف, and its also pronounced like that in the audio"; lesson 55); press also writes ناصف and calls him a governor (عامل), the voice says والي, the card shows his post without the rank. The 12 platforms' sites are not published beyond Ameur (Salé) for Rabat-Salé-Kénitra (searched 2026-12-03) | map: atlas (blind pick); "i cant judge with stills" (the alert in motion next); name نصيف; Nassif's still must not "look boring stock pic" |
| r8 motion | the four changed shots in motion, spliced into the r7 minute (desk round 7) | atlas map (blind pick); the alert traced by light, swept in right to left, held, tipped onto Rabat as the rings' source, one 7.2 s pull-back to Africa; Nassif (نصيف) in depth (CPU depth map, `editor/depth.py`) with a rack focus and the role then name built on the words; 12 lights on the Morocco map at the regional capitals (Ameur, Salé for RSK); the closing alert drawn again; r7 mix with the beep notched (−19/−27 dB); `picture/r8_shots.py`, ~5 min on 4 CPU cores | it felt off: the rest of the minute was re-compressed from the desk copy (lesson 56); "you should always make sure everything is ready for me" → rebuild through the plates pipeline |
| r8 build | the minute rebuilt from the originals (desk round 8) | `picture/minute_r8.json`: the four r8 shots as plates without a second finish (the spec's final grain and vignette apply once), alert cards, night-map credits and the alert tone removed at the source; Colab had no GPU free (T4, L4, A100 timed out) so the same build ran on this machine (~13 min); desk preview CRF 23 from a high-quality master (70 MB) | (waiting) |
| r8 kept | after the user's "I thought it would make sure everything is ready" (lesson 57) | round 8's four shots (`picture/r8_shots.py`, assets `r8_*`, `made_by`) and Nassif's photo kept in the project's Drive work folder, so a fresh machine rebuilds the minute at once (`python -m editor ready ma-indar`, then `kit`); builds now race Colab and this machine's CPU |
| r8 streamed | round 8 republished as a streamed desk (plays in about 2.5 s instead of loading 72.7 MB; lesson 58) | in chat the user judged Nassif's 2.5D a bad result: round 9 rebuilds it layered (cut-out, filled background, layers moved apart; backlog `picture.layered-2p5d`) |
| r9 | Nassif three ways, blind (desk round 9) | the round 8 desk note at 0:59 ("double hands and double head ... utilize better models ... dont default to 2.5D"): the same minute three times, only Nassif's shot changed, built on Colab T4s by `colab/still_motion_job.py` and `picture/r9_shots.py`: (a) Apple's SHARP, the photo as 3D Gaussians and a real camera slide with a focus pull from its depth; (b) layered: BiRefNet cut-out, LaMa fill, Depth Anything V2 Large, him as one rigid layer; (c) no depth, an editor's two frames cut on his name. Key `rounds/video/round9_key.json`. A first job lost its SHARP renders to a late install failure (lesson 60) | picked 1 = SHARP ("a little background blur which added depth"); the cut-in on a still rejected ("no emotional beat ... that requires such cut") |
| r10 | the modern score, blind (desk round 10) | r7's composition kept (sections, motif, harmony, hits: not criticised); its sound rebuilt from recordings in two palettes (`score/ma_indar_r10.py`): A felt piano + frozen piano + metal, no drums; B the same harmony over a marimba/log-drum pulse with a low bass-drum heartbeat. No string sound left. Three blind Hydrogen passes preferred B (95/70/90 %); their claims checked before acting (string clouds read as synth strings: replaced; pads wall: removed). Both levelled to r7's section contour (`score/fader.py`, H, I −2 dB, J −3 dB); the r9a picture reused (`--reuse-picture`, 15 s instead of a GPU build). Desk: 1 = B, 2 = A | both rejected (chat): "ok, I listened to both, its bad, even the previous one was better. its not contextual at all, it didnt match the story, the visuals vibe. its truly a bad one. i think the method was at fault, trusting a model to hear for you? that was a big mistake" (lessons 61, 62) |
| r11 | the score re-spotted to the story (desk round 11) | r7's score as the base; a story sheet per scene in `score/ma_indar_r11.py`'s docstring: a reversed swell into the alert card, the 3.5 s room after "coincidence, or something they hide?" given to the music (the war pulse returns under the motif, ending on a tritone), no trailer run into the quake (a reversed swell, the ground draws breath), the lament without its romantic violin doubling, a low accent on "the slap that woke the state", swells into the platforms map and each flood. Same loudness as r7 (−16.5 vs −16.4 LUFS). About 7½ min from the user's go to the desk. Track 2: the earlier score, labelled | rejected (chat): "Well, i expected you to make something new, q new more fitting genre, I didn't expect you to just recycle the older one because I just said that its better than the bad stuff you created earlier" (lesson 63) |

## Decision-list format history
- v1: `gaps` as `[after, before, target, kind, why]` pairs + `stretch` list (old renderer, not runnable with `pacer`).
- v2–v3: `edits` with `{"gap": id, "target": s}` and `{"t": time}` (v3 adds `stretch`).
- v6+: `{"at": t, "confirmed": true}` replaces `t`, adds `cut`; v8 adds `"fade"`; `removed_blocks` documents cuts.
`pacer render` runs v6 and later.
