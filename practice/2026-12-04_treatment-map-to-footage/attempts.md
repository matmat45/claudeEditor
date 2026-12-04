# Attempts

## 1 (2026-12-04): two treatments beside round 17, shown blind (key.json)
Built with `editor/moves.py` in `reel.py` (an engine for `editor/engine.py`): 672 frames of both versions in 132 s on this
machine (the ledger), the platforms' map drawn from one 3600 px atlas plate.
- **B (good)**: a push-through out of the tents into the map at Ksar El Kebir (zoom blur, a lift of light at the join); a
  top-down glide on the cinematic ease, motion blur (5 samples); the twelve lights ignite north to south (a warm core
  with an overshoot, a ring that opens and fades, a glow); a push-through into Safi's souk.
- **C (best now)**: a whip upward out of the tents (11 frames, blurred by its own speed) into an aerial camera: the map in
  perspective (pitch 69 → 62, yaw 192 → 214), haze beyond the subject, depth of field; it flies the coast Ksar → Rabat →
  Casablanca → Safi without stopping while the platforms rise as pillars of light with pools on the ground; over Safi it
  pitches down and dives (in_expo, 8 samples of motion blur) and the dive becomes a push-through into the souk.
- **Both**: the souk is two real shots, the wide street (294.98-297.28) then the broken pottery (297.48-299.38), a cut
  on motion, instead of one shot slowed to 0.58 (round 17 stuttered); in-points clear of the source's cuts (round 17's
  294.4 caught the cut at 294.75: the reporter flash); the logos and caption bands cropped out; round 17's own narration
  and score under all three, a quiet rush of air designed under each move (all three at -14.3 LUFS).
- **The screen** (`python -m editor tells`): round 17's slice 1 tell (the flash at 1:09), B 0, C 0.
- **The watch-back** (one pass: stills, then strips of each transition) fixed three things before the user saw it: the
  lights were too faint and white (now warm, bigger, glowing), both push-throughs blew out to white (the bloom in
  `moves.push_through` is now a lift of light, for every future use), C's flight eased out too early and looked parked
  (now it keeps travelling, lower and turning).
- **Still weak, said plainly**: B's rings read a little like an interface; C's nearest pillars are bright stripes when
  they pass close; each push-through's join is one chaotic frame (as in most push-throughs). The map is a tilted plate,
  not real 3D terrain: mountains do not rise (backlog `craft.moves-toolkit`).
- Sent: `practice/.cache/treatment-map-to-footage/treatment_reel.mp4` (44 s: 1 = round 17, then 2 and 3 blind) and Drive
  `Studio/practice/2026-12-04_treatment-map-to-footage/`. Waiting for the user's words: which feels like a pro editor's,
  and what is still off.
