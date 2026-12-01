> **Research Note:** Per your instructions, no shell commands were run, and because this environment provides web search rather than direct video playback, the techniques, parameters, and timestamps below are synthesized from published tutorials, YouTube chapter indexes, creator interviews, and community technical breakdowns rather than direct frame-by-frame viewing. (For **Long Haul**, web search did not surface a single canonical editing breakdown tied to one channel by that exact name—the phrase also refers broadly to multi-hour "long haul" video essays—so the techniques below reflect the shared Vox/MagnatesMedia/explanatory-doc pipeline used across your reference channels.)

---

# Making Documentary Stills Tactile & Alive: Reference Playbook

Across **Johnny Harris**, **Sam Ellis** (*Vox Atlas* / *Search Party*), **James Jani**, **Moon**, **Fern**, **Hoog**, and **NEO**, still images stop feeling "flat and boring" because they are treated as **physical objects photographed by a real camera**—separated in Z-space, lit unevenly, shaded with soft contact shadows, printed onto fibrous surfaces, degraded by analog optics, and anchored by tactile foley.

---

## 1. Surface & Print Textures

### 1.1 Paper & Film Textures (Blending & Frame-Stepping)
* **What it looks like:** Archival photos, maps, and clean graphics look printed onto cotton cardstock, newsprint, or aged parchment rather than floating as sterile pixels.
* **Why it reads as premium:** Physical paper grain unifies mismatched sources (stock photos, clean vectors, screenshots) under one shared material surface.
* **How it is built (After Effects):**
  1. Place a high-res scanned paper/grunge layer above your comp (or inside an object pre-comp so the texture moves *with* the cutout).
  2. Set **Blend Mode** to `Multiply` (for dark fibers/creases), `Overlay` or `Soft Light` (to wrap texture into midtones), or use a **Luma Matte** to distress edges and reveals.
  3. To avoid a "frozen wallpaper" look on stills, step the texture every few frames using **Posterize Time** or animate texture position/rotation with a stepped `loopOut()` / random offset.
  4. Use **Displacement Map** driven by a paper or **Fractal Noise** layer so clean lines and typography subtly warp into paper fibers.
* **Typical parameter ranges:**
  * Texture layer **Opacity**: `15%–30%`
  * **Posterize Time**: `8–12 fps` (for stop-motion/paper cadence)
  * **Displacement Map** Max Horizontal/Vertical Displacement: `2–8 px`
* **Sources & timestamps:**
  * *Create Daley — "Edit Like Johnny Harris | Ink Bleed Transitions | VOX Style"* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGMLk5fpED8AW6W_POcTOrZrnYZaDB9hvgn57byQxH1ib0AvUHSj8mUpEOg5PCcUt3Sj1AAG-SWLjd7lt5qpFCWjILKQrWB7fsj1mN5HJ3vqArmIUBunl71Kya4QsvNEzEL)): `3:30` Looping Expression, `15:38` Offsetting Luma Mattes, `17:15` Displacement Map Text, `18:00` Luma Matte / Texture Blend Modes across the Entire Edit.
  * *Manuel Does Motion — "How to Create and Animate Paper in After Effects"* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFOLjTjFJ9gfT_HRxYUgsDZb_HQUXc3jUe3hrS80uM1fIk4utbYPiPIac-e1OAydfAbVcEp9BGhR7LUF_ff19SxV4cx00QOr62Gd7SEjE47_HVlOl5y1R5f6Rb3PHmEzPk9)): `0:00` Animating pre-made paper textures & blend modes, `1:22` Custom paper textures in AE, `5:58` Stop-motion paper-cutout scene.

### 1.2 Overlays (Crumpled Paper, Plastic Wrap, Xerox, UI/HUD, Article Highlights)
* **What it looks like:** Folded creases, glossy plastic highlights, harsh photocopied contrast, technical grid/crosshair HUDs (Moon / NEO), and translucent highlighter strokes sweeping across news clippings (James Jani / Sam Ellis / Johnny Harris).
* **Why it reads as premium:** Creates foreground/midground visual hierarchy and "investigative evidence" storytelling.
* **How it is built (After Effects):**
  * **Crumpled paper / plastic wrap:** Stack scanned overlays set to `Screen` (for bright specular folds/plastic highlights) or `Multiply` (for dark creases).
  * **Article/Text Highlights:** Place a colored **Solid** (yellow/green/red) above a news screenshot, set **Blend Mode** to `Multiply` or `Linear Burn`, and animate a **Mask Path** or **Linear Wipe** synced to the voiceover.
  * **Grid / HUD overlays:** Use **Grid** or shape-layer crosshairs at low opacity behind or over 3D map/data comps.
* **Typical parameter ranges:**
  * Overlay **Opacity**: `10%–35%` (crumpled/plastic), `40%–75%` (highlighter solids on `Multiply`)
  * **Posterize Time** on cycling texture overlays: `6–12 fps`
* **Sources & timestamps:**
  * *Edit Like Search Party | Article Animation (After Effects Tutorial)* ([youtube.com/watch?v=nFPFsIfUV1Y](https://www.youtube.com/watch?v=nFPFsIfUV1Y)) — covers paper/article collage, ink bleeds, typography tracking, lens blur, displacement maps, and roughen edges.
  * *"How to Edit Like Moon" workflow breakdown* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQECp6WyrZrxXghmDBEtEvyJd2ZbbdzuezpFiNo6wm08J9NVZS2vFCKhWq3gVxaQM1UC7H1dKlz_r_w_Sx1lkmaTIdB2bhgathNQ7aegNKmMmL3XawHhZfCba84b6wXfDJCn)): `9:30` Text Presets, Motion Tile, and Grid Overlays.

### 1.3 Print Effects: Halftone, Risograph & Ink Bleed
* **What it looks like:**
  * *Halftone:* Images/shading break into angled CMYK or monochrome dot screens like vintage newspapers or zines.
  * *Risograph:* Overlapping semi-transparent spot inks with slight plate misregistration and toothy paper noise.
  * *Ink Bleed:* Letters and shapes expand organically with rough, capillary edges as if ink soaked into cotton paper.
* **Why it reads as premium:** Signals bespoke editorial design (Vox / Johnny Harris / Fern print callouts) instead of default software shapes.
* **How it is built (After Effects):**
  * **Halftone:** Apply **Color Halftone** or **CC Halftone**; for CMYK print separation, split or separate channels and rotate dot screens so they don't moiré.
  * **Risograph:** Stack 2–3 flat spot-color layers set to `Multiply` or `Linear Burn`, offset individual color layers slightly for misregistration, and top with **Noise** / **Fractal Noise**.
  * **Ink Bleed:** Pre-compose text/graphics → apply **Roughen Edges** → **Gaussian Blur** → **Levels** or **Curves** (crush input black/white sharply to turn blur into blobby organic ink) → optional **Displacement Map** driven by **Fractal Noise**.
* **Typical parameter ranges:**
  * **Halftone Screen Angles:** Cyan `15°`, Magenta `75°`, Yellow `0°`, Black `45°`; Max Radius `4–12 px` (smaller for crisp editorial graphics)
  * **Risograph Misregistration:** `1–3 px` X/Y offset between color plates; grain opacity `10%–20%`
  * **Ink Bleed:** **Roughen Edges** Border `2–5`, Edge Sharpness `0.2–0.4`; **Gaussian Blur** `3–8 px`
* **Sources & timestamps:**
  * *Ben Marriott — "After Effects Print Effect Tutorial | CMYK Color Halftones"* ([youtube.com/watch?v=arjEbQc-anw](https://www.youtube.com/watch?v=arjEbQc-anw)).
  * *Jake in Motion — Halftone breakdown* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGAynFBC2KrCV1_uQvaot1GAg_G-_1YNoWgBXM9uOrCuePusKSeuRGu3Mh143N-O485r1WyFQDhJ9sJcVDD1o_jZeUoUti_V1O2Nh44Q8sukIxWDe6P1IvrwhC4SNs14xS9)): `0:40` Dot pattern generation, `3:09` Dialing in the look, `8:41` Shading with halftones.
  * *Create Daley — "Edit Like Johnny Harris | Ink Bleed Transitions | VOX Style"* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGMLk5fpED8AW6W_POcTOrZrnYZaDB9hvgn57byQxH1ib0AvUHSj8mUpEOg5PCcUt3Sj1AAG-SWLjd7lt5qpFCWjILKQrWB7fsj1mN5HJ3vqArmIUBunl71Kya4QsvNEzEL)): `6:55` Ink Bleed Transition.

---

## 2. Analog Film, Lens & Screen Emulation

### 2.1 Film Gate, Gate Weave & Halation
* **What it looks like:**
  * *Film Gate / Weave:* Archival aspect-ratio framing (e.g., 4:3 / Super 16 rounded gate borders) with microscopic frame jitter as if celluloid is running through a mechanical gate.
  * *Halation:* Warm red-orange halo bleeding around bright windows, lamps, and high-contrast white text.
* **Why it reads as premium:** Breaks the "dead pixel lock" of still photography and emulates photochemical light bounce inside real film emulsion.
* **How it is built (After Effects):** *(Set project to **16-bit per channel** to prevent gradient banding.)*
  * **Gate Weave:** On a top Adjustment Layer, add **Transform** and apply separate X/Y `wiggle()` expressions to Position, plus slight scale-up to hide edge clipping (or use **Dehancer Pro**'s native Gate Weave + Breath).
  * **Native Halation:** Duplicate the comp/footage → set duplicate **Blend Mode** to `Screen` or `Linear Dodge (Add)` → **Extract** or **Levels** (crush blacks so only brightest highlights remain) → **Tint** (map white to `#FF4500` orange-red/crimson) → **Gaussian Blur** or **Fast Box Blur** → lower opacity.
* **Typical parameter ranges:**
  * **Gate Weave Position Expression:** `x = wiggle(12, 0.5)[0]; y = wiggle(3, 0.15)[1]; [x, y]`
  * **Scale compensation:** `101.5%–103%`
  * **Halation Blur Radius:** `30–100 px` (depending on resolution); Layer **Opacity**: `15%–35%`
* **Sources:**
  * *Dehancer Analog Film Breakdown* ([dehancer.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFH1XbwbczwHLiKiA7fyt2nADeEqfCaJGFDD5d5mUNkVfq4C9rqGvPMRHii9noVUJbFY3xtZuWJkHrCrmonW9GAfNxOjDCQGJvCiBiA4Ee17qkMMZEhEjoJT1rdXrKkuYEYTMj1ZSV72ZUyyymJMYrkZ3qQtQ==)) & *Texturelabs Gate Weave Expression Guide* ([texturelabs.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFp8TDSM1BQepKcBPFHkuZLUaKqQSeXbbXg2bvFUijobQyYj3uKSg1KGYZYny-rgyknCLn8iTVZbyaQPzNEIw_l-Pv2swamgOhiMGFQSyYl9-DGP0k8tJCxz9f7h4doHhhoWv8d)).
  * *Halation Native AE Method* ([medium.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEnZon5AHplUy9w6BuRFmv6ZVuqu154r0zixZlPCC5ykyGpYu4xtFs3SswroUy4HqL-SSyGtKqz4sNvQY11Jru_CcD_w_LHzWQtihEfnZX2rlA5IXav525UzTMDdBv9OcyOSGaMu4b7GhBxIApCmdkv2GH79YI2px9bRbg7ycA=)).

### 2.2 Film Grain & Noise Shading
* **What it looks like:** Fine, organic moving silver-halide texture across shadows, midtones, and gradients (and chunky grain shading inside vector illustrations).
* **Why it reads as premium:** Eliminates 8-bit gradient banding on dark backgrounds (James Jani / Moon) and welds composited 3D/2.5D layers into one image.
* **How it is built (After Effects):**
  * **Global Grain:** Top Adjustment Layer with **Add Grain** (Viewing Mode: `Final Output`), **Noise HLS** + **Posterize Time**, **FilmConvert Nitrate** / **Dehancer**, or scanned 16mm/35mm grain footage set to `Overlay` or `Soft Light`.
  * **Grain Shading (vectors/cutouts):** Pre-comp gradients with **Noise** / **Dissolve** / **Fractal Noise** to replace plastic smooth gradients.
* **Typical parameter ranges:**
  * Scanned grain **Opacity**: `20%–40%` on `Overlay` / `Soft Light`
  * **Posterize Time** on procedural grain: `12–24 fps`
* **Sources & timestamps:**
  * *Ben Marriott — "5 Best Ways to Use Noise Creatively in After Effects"* ([youtube.com/watch?v=mq-h5PsvxPE](https://www.youtube.com/watch?v=mq-h5PsvxPE)): `0:41` Film grain & variations, `5:46` Removing color banding with noise, `8:48` Compositing with noise matching, `10:43` Surface textures, `12:06` Grain shading vs flat gradients.

### 2.3 Light Leaks & Film Burns
* **What it looks like:** Warm amber/magenta washes blooming across corners during transitions or lingering gently over stills.
* **Why it reads as premium:** Introduces motivated, organic color warmth and softens hard digital cuts between still frames.
* **How it is built (After Effects):**
  * **Scanned assets:** Drop 16mm/35mm light leak clips above your edit on `Screen` or `Add`.
  * **Procedural:** Create a solid with animated **Fractal Noise** (high contrast, large scale, soft blur) + **Colorama** (warm red/amber/orange palette), set to `Screen` or `Add`.
* **Typical parameter ranges:**
  * **Opacity**: `15%–40%` for subtle ambient warmth on stills; `70%–100%` for full transition film burns.
* **Sources & timestamps:**
  * *Documentary Texture Workflow Breakdown* — Light Leaks & Film Burns with Fractal Noise + Colorama ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFyCmafr21O9iePW2FfbVEzIdUJVP_PKKuK-yLOI6TwxQXdeHLt7KAJgKaeGfBHjVa9rki8ZUZzy3l4FkSA5ojtxJ2yNZpdLt9F0w-huHb-zSbfm-09C0yrCMxXLpEydTOh)).

### 2.4 Dust & Scratches
* **What it looks like:** Sparse hairs, tiny white flecks, and vertical hairline scratches popping intermittently across archival scenes.
* **Why it reads as premium:** Adds tactile age and visual micro-motion on still frames without distracting from narration.
* **How it is built (After Effects):**
  * Composite scanned dust/scratch plates (`Screen`/`Add` for white dust; `Multiply` for black hair/specks) or generate procedural specks using **Fractal Noise** (Contrast `400+`, Brightness `-150` to `-250`, low scale) + **Posterize Time**.
* **Typical parameter ranges:**
  * **Opacity**: `10%–35%`
  * **Posterize Time**: `6–12 fps`
* **Sources:**
  * *After Effects Procedural Dust & Film Damage Setup* ([reddit.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG3JkZhqrjFL_rEXdezb60AjtVKnDyjy81FqDkaCQ8RqrYiR9oXc0mVzX-ozaCqsrYEv23eR1gDPD2CWd3JAvVJMh-FKoXqGR_6pvgojXEeQkMRXYH3hlm6VGW-J6TFbmsJxcibg-QzfH86oDFHYir9OYeRMrpQFSGkNF7XN_Efc5FOX8lnU5pPIIUwrVGnpK08or7FbferlA==)).

### 2.5 Chromatic Aberration (RGB Edge Fringing)
* **What it looks like:** Subtle red/cyan or magenta/green color splitting along high-contrast edges toward the corners of the frame.
* **Why it reads as premium:** Mimics vintage anamorphic or budget documentary lenses; grounds CG/2.5D cutouts in real optics.
* **How it is built (After Effects):**
  * **Method A (3-Layer Split):** Duplicate comp 3× → set all to `Screen` → apply **Shift Channels** to isolate R, G, and B separately → scale Red/Blue slightly or apply **Optics Compensation** (check *Reverse Lens Distortion*) by differing tiny amounts on R and B.
  * **Method B:** **Channel Blur** or **VR Chromatic Aberration** on an Adjustment Layer (mask feathering the center out so only edges fringe).
* **Typical parameter ranges:**
  * Red/Blue channel scale offset: `100.15%–100.5%` (or `1–3 px` edge shift); **Optics Compensation** FOV difference `1–4`
* **Sources:**
  * *Tuts+ Chromatic Aberration in AE* ([tutsplus.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFQtJyXvuDmlmE6l9zhm7whmhz25UHALAKewiwveUlJ-9kycbKAbZ2mie7zUMZMLGTu865S3rHBi5GLBe65I1W00_UEC9ePKd1nnD9Z9ULRk6JyPCbFuxm0NU2BqvUrjWHVo070s-8tWgF1XyY9yQFbAaUqn_2jaTDDjfFmyNIocVTvBjCdPGg_KldD5f--)) & *Jake in Motion — Optics Compensation + CC Lens* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE-VZbEao10_XaAfsio_-30TW7w48ZV4HivGUg-gTGhwW6sRsBlHNbEHgLYi8xI_oUP7akqV5MWABFwicN0otBGjXH3f-sdLMhEdcPr3gDP2CsS-ka0p9FsQlPc_Pbx2nYv)).

### 2.6 Vignettes
* **What it looks like:** Soft, natural light falloff toward the frame corners, pulling the viewer's gaze to the subject.
* **Why it reads as premium:** Gives flat graphics optical falloff and dramatic documentary mood (especially James Jani / Moon / Johnny Harris).
* **How it is built (After Effects):**
  * **Adjustment Layer Method:** Add **Curves** or **Lumetri Color** (pull midtones/highlights down), draw an elliptical mask covering the frame, set mask to **Subtract/Inverted**, and apply a wide feather.
  * **Multiply Solid Method:** Dark warm/cool solid on `Multiply` with inverted feathered elliptical mask.
* **Typical parameter ranges:**
  * Mask Feather: `250–600 px` (on 1080p/4K comps); Darkening exposure/opacity: `15%–35%` (avoid harsh black rings).
* **Sources & timestamps:**
  * *Create Daley — "Edit Like Johnny Harris | VOX Style"* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGMLk5fpED8AW6W_POcTOrZrnYZaDB9hvgn57byQxH1ib0AvUHSj8mUpEOg5PCcUt3Sj1AAG-SWLjd7lt5qpFCWjILKQrWB7fsj1mN5HJ3vqArmIUBunl71Kya4QsvNEzEL)): `11:15` Vignette.

### 2.7 CRT / Retro Screen Looks
* **What it looks like:** Curved glass monitors, glowing horizontal scanlines, visible RGB phosphor subpixels, chromatic bleed, and subtle refresh flicker.
* **Why it reads as premium:** Turns dry web screenshots, tweets, financial charts, or archival TV clips into physical artifacts inside a dark documentary world (Moon / James Jani).
* **How it is built (After Effects):**
  1. **Pixelation:** Apply **Mosaic** (or subpixel RGB **Mosaic** + **Grid**) to break clean HD screenshots into phosphor blocks.
  2. **Scanlines:** Add **Venetian Blinds** (`Direction: 90°`) or **Grid** on an Adjustment Layer set to `Multiply` or `Overlay`.
  3. **Curvature:** Apply **CC Lens** or **Optics Compensation** (*Reverse Lens Distortion* checked) to bow the edges like convex tube glass.
  4. **Phosphor Bloom & Flicker:** Stack **Glow** layers (tight core glow + wide soft bloom) and add a `wiggle()` expression on Brightness/Opacity.
* **Typical parameter ranges:**
  * **Venetian Blinds:** Width `2–4 px`, Transition Completion `30%–50%`, Direction `90°`, layer opacity `15%–35%`
  * **Optics Compensation FOV:** `50–80`
  * **Flicker Expression:** `wiggle(10, 5)` on Opacity or Brightness
* **Sources & timestamps:**
  * *Matt Ashbee — "How To Make CRT Effect In After Effects (No Plugins)"* ([youtube.com/watch?v=8u-1DLyxRuA](https://www.youtube.com/watch?v=8u-1DLyxRuA)): `0:26` Comp setup, `1:58` Mosaic, `2:48` Grid & Vignette, `3:41` CC Lens, `4:49` Glow Layers, `6:44` Flicker Effect.

---

## 3. Depth, Spatial Camera & Lighting on Stills

### 3.1 2.5D Parallax (Photoshop Cutouts + AE 3D Space)
* **What it looks like:** Flat historical photos and illustrations separate into distinct foreground, midground, and sky/background planes that glide past one another as the camera pushes or pans.
* **Why it reads as premium:** Converts static 2D photography into a living 3D diorama (James Jani / Moon / Johnny Harris).
* **How it is built (After Effects + Photoshop):**
  1. In Photoshop, mask/cut out Foreground (subject), Midground, and Background onto separate layers.
  2. Use **Content-Aware Fill** to paint behind removed foreground objects on the background layer so no transparent holes appear during parallax.
  3. Import `.psd` as **Composition – Retain Layer Sizes**, enable the **3D Layer** switch on all layers, and create a `35mm` or `50mm` **Camera** parented to a 3D **Null Object**.
  4. Push Background back (`+Z`), keep Midground near `0`, pull Foreground forward (`-Z`), and inverse-scale each plane so the starting framing matches.
* **Typical parameter ranges:**
  * Focal length: `35mm–50mm`
  * Z-separation (1080p/4K comp): Foreground `-200 to -500`, Midground `0`, Background `+800 to +2500`
* **Sources & timestamps:**
  * *Chris Daley — "How To Animate Archived Photos: Part 1 - The Parallax Effect"* ([youtube.com/watch?v=aWsK9xrKtSQ](https://www.youtube.com/watch?v=aWsK9xrKtSQ)): `0:30` Photo prep in Photoshop, `2:58` Content-Aware Fill & Masking, `4:30` AE Parallax Setup, `6:00` 3D Camera Setup.
  * *The Editors Club — Johnny Harris 3D Parallax Breakdown* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFqdpUn3Z8LD1CPe5xDuyS4TrDh64L9B5E0vioERtx9SEHCFNGS10PNcNa2mZg79BOGlpsx2qquOlpsEcYK4dj_1qGP4QueTG8vukFGdGTwiBG5p-yLcvsjMFcbZO8wjMBF)): `5:29` 3D Motion Graphics with Parallax & Texture Layering.

### 3.2 Depth of Field (DoF) & Rack Focus on 2.5D Layers
* **What it looks like:** Foreground dust/elements and distant backgrounds blur softly while the main subject stays razor sharp—or focus pulls smoothly from foreground to background mid-shot.
* **Why it reads as premium:** Simulates a fast cinema prime lens; directs the viewer's eye exactly where the narration points (Fern / Hoog / James Jani).
* **How it is built (After Effects):**
  1. Select Camera → press `AA` → set **Depth of Field** to `On`.
  2. Link **Focus Distance** to a target 3D layer/Null using Dan Ebberts' focal-plane dot-product expression (prevents off-axis focus drift):
     ```javascript
     target = thisComp.layer("Your Target Layer");
     v = target.toWorld(target.anchorPoint) - toWorld([0, 0, 0]);
     camZ = norm(toWorldVec([0, 0, 1]));
     dot(v, camZ);
     ```
     *(Or `length(toWorld([0, 0, 0]), target.toWorld(target.anchorPoint));` for centered targets.)*
* **Typical parameter ranges:**
  * **Aperture:** `25–80 px` (higher = shallower DoF)
  * **Blur Level:** `70%–130%`
* **Sources & timestamps:**
  * *Chris Daley — "How To Animate Archived Photos: Part 1"* ([youtube.com/watch?v=aWsK9xrKtSQ](https://www.youtube.com/watch?v=aWsK9xrKtSQ)): `8:55` Enabling Depth of Field, `9:50` Rack Focusing, `11:07` Linking Focus Distance to a Null/Layer.
  * *Dan Ebberts / MotionScript Focal-Plane Expression* ([motionscript.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFGilTUsezdpHcZHx0QSXDqZOT0V1lXcxITRI8OwF2M1H3IZ3E0LU-VxOM2BWyR3fZF3rdnHxPb_hBF2-8Mg3speU4pjat1yvf3qvszqkStz2xRugpN7tAp3mCtqTcviBgi95GRK6U4ERCD-MAdqK4=)).

### 3.3 Camera Drift / Handheld Motion on Stills
* **What it looks like:** Instead of sterile linear Ken Burns zooms, stills breathe with slow floating inertia or micro-handheld tremor.
* **Why it reads as premium:** Keeps the frame alive during long voiceover sentences without feeling chaotic.
* **How it is built (After Effects):**
  * Parent your 3D Camera to a **Null Object** for smooth eased push-ins (Value/Speed Graph curves, `Easy Ease F9`).
  * Add a subtle `wiggle()` expression on Camera/Null Position (or a top Adjustment Layer with **Transform** + **Motion Tile** / slight scale-up so edges don't clip).
* **Typical parameter ranges:**
  * Gentle floating drift: `wiggle(0.4, 8)` to `wiggle(0.8, 15)` on 3D Camera/Null
  * Micro-handheld camera feel: `wiggle(6, 3)` to `wiggle(10, 5)` on Position; `wiggle(4, 0.3)` on Z Rotation; scale `102%–105%`
* **Sources & timestamps:**
  * *"How to Edit Like Moon"* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEMxC4vIL38Mic71EwAZFEaAjC3iPJQaSXk6beUu_YCPmd76CixYzZ20QeC7xQOlPhAbAojHRBrAXTyoW3Oj1jPZXmNCtWxrRTJck6mIUCv0f0ZYfLaQcllAIcAepgGrKhR)): `7:11` Null Objects, Velocity Curves, and Smooth Camera Transitions.
  * *Documentary Texture Camera Shake Workflow* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGzymCc4CwuDsgyAvQQ1HWMUh1T0dzUaMyo_UKs9Y6Kyp6scFboMV8Cpo08orxT3IctDTZYuPiZS29PklATwrizmPyiKYfLUpaAIIh4uZFzweKWgO7bdO1kG2I5N3hV2FYL)).

### 3.4 Shadows Under Cut-Outs
* **What it looks like:** Soft, diffused shadows beneath ripped photos, map borders, and floating text cards, making them feel suspended just millimeters above a paper desk.
* **Why it reads as premium:** Without contact/elevation shadows, layered collages look like flat stickers; soft shadows establish physical Z-hierarchy (Sam Ellis / Vox / Johnny Harris).
* **How it is built (After Effects):**
  * **2D Cutout Stack:** Apply **Drop Shadow** to each cutout/document layer with high softness and low-to-medium opacity.
  * **3D Diorama Stack:** Enable **Cast Shadows: On** on 3D layers and add a soft **Spot Light** or **Parallel Light** (`Shadow Diffusion` cranked up).
* **Typical parameter ranges:**
  * **Drop Shadow** Opacity: `35%–60%`; Distance: `10–40 px` (closer layers = smaller distance, higher floating layers = larger); Softness: `30–60+ px`
* **Sources:**
  * *Vox / Sam Ellis Paper Cutout Workflow* ([vox.style](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFySvSTSgVCdZ5jCS_2_slFjAk9JUd-T1jC4vJyo4L7ck9A615os29NWQMFjMjcY0ZoESJsLwq0_mHpBQPsXCh8N4QoV07OiLZHCy88_6P9tXp-tiWJCGJwZw5UI0E=)).

### 3.5 Lighting Sweeps & Atmospheric Glow
* **What it looks like:** A soft diagonal sheen or warm studio spotlight gliding across headlines, documents, and 3D/2.5D surfaces (Johnny Harris / Fern / Hoog / NEO).
* **Why it reads as premium:** Simulates moving physical light over ink, matte clay, or glossy paper stock.
* **How it is built (After Effects):**
  * **Document / Text Sweep:** Apply **CC Light Sweep** and animate its `Center` property across the asset.
  * **Scene-Wide / Volumetric Sweep:** Animate a feathered masked Adjustment Layer (**Exposure** / **Curves** + warm tint) drifting slowly across a still, or add **Deep Glow** / native **Glow** + floating dust particles in 3D space.
* **Typical parameter ranges:**
  * **CC Light Sweep:** Shape `Smooth` or `Linear`, Direction `-30°` to `+45°`, Width `40–120`, Sweep Intensity `20–60`, Edge Intensity `0–20`
* **Sources & timestamps:**
  * *Create Daley — "Edit Like Johnny Harris | VOX Style"* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGMLk5fpED8AW6W_POcTOrZrnYZaDB9hvgn57byQxH1ib0AvUHSj8mUpEOg5PCcUt3Sj1AAG-SWLjd7lt5qpFCWjILKQrWB7fsj1mN5HJ3vqArmIUBunl71Kya4QsvNEzEL)): `10:00` CC Light Sweep.
  * *Jake in Motion — "CC Light Sweep | Effects of After Effects"* ([youtube.com/watch?v=gP9zJ_eXqQo](https://www.youtube.com/watch?v=gP9zJ_eXqQo)).

---

## 4. How Sound Supports Tactile Stills
Across **Johnny Harris**, **Vox**, **James Jani**, **Fern**, **Hoog**, and **NEO**, visual textures fail to register as physical without synchronized micro-sound design:

* **Why it reads as premium:** Brain-to-eye reinforcement—hearing paper friction when a photo slides tricks the viewer into perceiving weight, thickness, and friction on a 2D pixel layer.
* **The 4-Layer Documentary Audio Stack (typically assembled in Premiere/NLE/DAW after AE renders so transients lock to exact frames):**
  1. **Tactile Foley:** Layer *paper slide / page turn / cardboard rustle* under photo/document entrances; *typewriter clicks / mechanical switches / camera shutters* under text highlights and archival cuts. (Editors often stack 2–3 quiet sounds—e.g., paper rustle + soft air whoosh + faint click—at low gain so they merge into one believable physical cue.)
  2. **Motion Whooshes & Risers:** Airy pass-bys and gentle whooshes on 2.5D camera dollies, map zooms, and rack focuses.
  3. **Atmospheric Bed ("Room Tone" & Unease):** Continuous low-frequency drones, projector/CRT hums, distant city/room tone, and deep sub-bass hits on narrative reveals (James Jani / Fern).
  4. **Contrast & Ducking:** Leave silence/breathing room between cues—if every micro-pop is loud, listeners fatigue; reserve crisp tactile hits for focal shifts and duck the music bed cleanly beneath the voiceover.
* **Sources & timestamps:**
  * *The Editing Podcast — "How To Edit Documentaries like James Jani"* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHlA7y6yGsjTQp9hyCW9NK9b4ApcHK1p4XuaFLpuKujxQDNquiboqZls8-MSSgFoxz91Wth51P3f3eGL6NSeAB3CBH9qJVKsfVbLNV1cKb_8_67aE9U8MHZ2DtKg9Fb9gWG)): `1:27` Using Music To Create "Unease", `14:02` Sound Design & Audio Choices.
  * *Johnny Harris — "How I Make My Maps"* ([youtube.com/watch?v=Xh7_v4r175Y](https://www.youtube.com/watch?v=Xh7_v4r175Y)) & *Fern / Hoog 3D+AE Pipeline Breakdown* ([YouTube](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHxIqS_t8jJ4AJ7Bg0qF1-EMFJS3CDYW2ysOuSRzTX4dX0KyoGqxf5EVI53YBWAytylyQdtEREFbLN2AijiV72hsOa99AC_dMqHXyshPLYBw2D_RhGQNj-KjkSuT0ZKoZfk)).

---

## 5. Commonly Used Texture / Overlay Packs & Commercial YouTube Licensing

*(Note: "Commercial YouTube" means monetized channels, sponsored videos, or client work. None of these licenses permit reselling or redistributing the raw standalone texture files.)*

### Free for Commercial YouTube
| Pack / Source | What You Get | License & Restrictions |
| :--- | :--- | :--- |
| **[Texturelabs](https://texturelabs.org)** *(Brady Erickson)* | Massive 4K/7K+ library of paper pulp, photocopy, folded/creased paper, grunge, film damage, light leaks | **Free for commercial use** (including monetized YouTube & broadcast). Attribution not required. Cannot resell/redistribute raw textures. |
| **[Mister Horse](https://misterhorse.com)** *(Free Starter Packs)* | Free animated textures, motion presets, Premiere/AE starter elements | **Free for commercial YouTube** and unlimited closed-format videos under the same terms as paid packs. No raw redistribution. |
| **[PremiumBeat](https://premiumbeat.com)** *(Free Asset Drops)* | Periodic free animated gritty textures, dust/overlay packs | **Free for personal & commercial projects** per download terms. No reselling/repackaging raw files. *(Music tracks require separate standard sync licensing.)* |
| **[Blkmarket](https://blkmarket.com)** *(Free sample drops)* | Selected texture/print sample packs (and paid tools like Inklab/Reactor) | **Generally yes** for commercial use inside flattened video/design; check the included readme per free bundle. No raw file redistribution. |

### Paid Packs, Subscriptions & Film Emulation Plugins
| Pack / Platform | What You Get | Typical Pricing | Commercial YouTube License |
| :--- | :--- | :--- | :--- |
| **Acidbite** | Scanned 16mm/35mm overlays, *Dissected Textures*, light leaks, transitions | ~$19–$49/pack; ~$99–$199+ bundles | **Yes** — perpetual worldwide commercial license for online video & film. |
| **CinePacks** | Paper bundles, film FX, light leaks, texture/SFX packs | ~$25–$60/pack | **Yes** — royalty-free commercial license covering monetized YouTube. |
| **Tropic Colour** | Film grain, paper/print textures, glitches, transitions | ~$30–$50/pack; ~$39–$59/mo All Access | **Yes** — commercial license included with paid packs & subscriptions. |
| **Ezra Cohen (*Happy Editing*)** | 4K+ film grain, textures, CRT/VHS, documentary toolkits | ~$29–$59/pack; ~$199/yr or ~$299 lifetime Master Bundle | **Yes** — commercial & client use included in paid tiers. |
| **Envato Elements** | Huge library of paper/grunge textures, light leaks, AE templates | ~$16.50/mo (billed annually) | **Yes** — broad lifetime commercial license for items registered to projects while subscribed. |
| **Motion Array** | Overlays, VHS/CRT, light leaks, film burns, AE/PR templates | ~$15.99/mo (Video Templates) or ~$24.99/mo (Everything), billed annually | **Yes** — covers YouTube monetization & client work. |
| **Storyblocks** | 4K/8K footage, motion overlays, AE/PR/Resolve templates | ~$21/mo (Essentials) to ~$40/mo (Small Business), billed annually | **Yes while active** — standard individual plans require active subscription to publish new videos using downloads. |
| **Artlist (Max)** | Footage, templates, overlays, music, SFX | Starts ~$39.99/mo (billed annually) | **Pro / Max required** for commercial/client work *(Social tier is non-commercial single channel only)*. |
| **FilmConvert Nitrate** *(Plugin)* | Camera-matched film stocks & response-curve grain (AE/PR) | One-time purchase (3 seats); Halation is ~$59 add-on | **Yes** — perpetual software license for commercial work. |
| **Dehancer Pro** *(Plugin)* | All-in-one film stock, grain, halation, bloom, gate weave, breath, film damage | ~$29/mo (billed annually) or ~$999 lifetime (AE/PR, 2 seats) | **Yes** — full commercial production license. |

---

## Quick "Anti-Flatness" Checklist for Still Frames
If a still frame looks flat right now, apply this 5-step stack in After Effects before rendering:
1. **Separate in Z-space** (FG cutout / MG subject / BG sky + Content-Aware Fill) + 35mm–50mm Camera.
2. **Add Soft Contact Shadows** (`Drop Shadow` Softness `30–60`, Opacity `40%–55%`) under any cutout/card.
3. **Move the Camera + Shallow DoF** (Null-eased push-in + `wiggle(0.5, 10)` drift + `Depth of Field: On`).
4. **Unify Surface & Optics** (Paper texture on `Multiply`/`Soft Light` at `15%–25%` + subtle `Lumetri` vignette + `Add Grain`/16mm scan + optional red `Halation` glow at `15%–25%`).
5. **Lock Tactile Audio** (Paper slide + airy whoosh + low room-tone bed synced to the visual entrance frame).
