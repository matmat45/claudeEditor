## Note on Scope & Tool Limitations

Before diving into the research, I need to flag an environment gap upfront:

* **Cannot watch YouTube videos or verify timestamps:** I do not have a browser or video-inspection tool in this environment (and shell commands are disallowed), so I **cannot watch YouTube videos**, observe frames on screen, or provide verified direct `youtube.com/watch?v=...` URLs with checked timestamps. (Web search here also returns redirect tokens rather than resolved raw watch URLs.)
* **What this report covers instead:** Below is a synthesis grounded strictly in documented editing tutorials, creator breakdowns, and technical documentation surfaced via web search for **Johnny Harris, Vox, Sam Ellis, Fern, NEO, Moon, James Jani, and Long Haul-style documentary essays**, followed by an engineering feasibility breakdown for implementing each technique in a **web / Remotion** pipeline using a **depth map** and **segmentation masks**.

---

## How Top Documentary Editors Bring Still Photos to Life

### 1. 2.5D Parallax (Layer Separation & Movement Distance)
* **How editors like Johnny Harris, Vox, and James Jani build it:**
  * **Cutting the layers:** In Photoshop (or via AI selection), a flat photo is split into **foreground** (people, foreground objects), **midground** (buildings, furniture), and **background** (sky, distant terrain). Crucially, the empty gaps left behind foreground cutouts on the background layer are filled using Content-Aware Fill or generative fill so background edges don't show holes when the camera moves.
  * **How far layers move (Z-spacing in After Effects):** Layers are converted to 3D Layers and spaced along the Z-axis in front of a 35mm or 50mm virtual camera. A standard documented AE setup spaces layers roughly like:
    * **Foreground subject:** `Z = -200px` to `-400px`
    * **Midground elements:** `Z = 0px`
    * **Background plate:** `Z = +300px` to `+600px` (scaled up proportionally so it still fills the frame)
    * **Backdrop / paper base:** `Z = +800px`
  * **Motion & cadence:** Rather than fast pans, editors parent the 3D Camera to a 3D Null Object and apply slow, eased push-ins or subtle lateral drifts, often paired with a low-amplitude `wiggle()` expression for handheld feel and `Posterize Time` set to **12 fps** ("animating on twos" inside a 24 fps timeline) for the tactile Vox/Johnny Harris look.
* **Documented tutorial references (found via search):**
  * *Will Carmack* — *"5 Effects To Make your Parallax Photos Look Vintage"* (covers Photoshop masking, AE 3D space, camera animation, and vintage textures)
  * *Create Daley* — *"Johnny Harris Animation With A Twist | VOX Style (After Effects Tutorial)"*
  * *The Editor's Club* — *"Edit Like Johnny Harris - 3 Signature Effects in After Effects"*
  * *Mapal Berenson* — *"How To Animate Like Johnny Harris (After Effects Tutorial)"*

### 2. Cut-Out Subjects with Drop Shadows on Textured Backgrounds
* **Style (Vox / Sam Ellis / Johnny Harris):** Photos are treated like physical paper scraps on a collage board rather than clean digital assets.
* **Execution:**
  * Cutout edges are intentionally roughened (irregular lasso masks or AE's **Roughen Edges** effect) or given a crisp white sticker/paper border.
  * Cutouts sit over warm, tactile paper, newsprint, or cardboard backdrops.
  * A soft, low-opacity **Drop Shadow** with high softness/blur and a consistent top-down angle separates the cutout physically from the paper surface underneath.

### 3. Photos as Physical Prints on a Desk Lit by a Lamp
* **Style (Johnny Harris / Vox / Explainer Essays):**
  * The digital canvas is staged as a physical drafting table or desk surface scattered with Polaroids, archival clippings, passport stamps, string connections, and handwritten notes.
  * To simulate a real **desk lamp** illuminating physical prints, editors layer soft radial **vignettes**, directional spotlights, and animated **CC Light Sweep** passes combined with shallow depth of field so light appears to sweep or pool over the active photo while surrounding documents fall into shadow.

### 4. Scanned / Print Look
* **Style (Vox / Johnny Harris / Moon):**
  * Eliminates sterile digital gradients by compositing paper grain, newsprint textures, **halftone dot grids**, ink bleeds, CRT scanlines, and film dust/scratches set to **Multiply**, **Overlay**, or **Soft Light** blend modes.
  * Subtle **Displacement Maps** driven by paper/wrinkle textures warp text and photos slightly so ink appears absorbed into uneven physical paper, finished with warm archival color grading and low-opacity (3–5%) grain.

### 5. Duotone / Color Isolation
* **Style (Vox / James Jani / Moon):**
  * **Duotone / monochrome unification:** Archival photos from mismatched eras are unified into a tight palette using **Tint** or **Gradient Ramp** (e.g., archival tans/sepia/ink black with a single strong accent like Vox yellow, red, or cobalt blue).
  * **Color isolation:** Desaturating the background plate while keeping a segmented foreground subject (or key detail) in full color or a high-contrast accent tone immediately directs viewer attention.

### 6. Slow Push with Depth of Field (DoF)
* **Style (James Jani / Fern / Moon / Johnny Harris):**
  * Using a 35mm or 50mm After Effects 3D Camera (or Blender camera) parented to a Null Object, the camera performs a continuous, smooth dolly-in (`Z`-push) with eased keyframes.
  * **Depth of Field** is enabled on the camera (or simulated via **Camera Lens Blur** driven by a depth map), keeping the focal plane sharp while foreground framing elements and distant backgrounds blur organically as the camera glides past.

### 7. Match Cuts Between Photo and Map
* **Style (Sam Ellis / *Vox Atlas* / Johnny Harris / Long Haul-style essays):**
  * Editors bridge narrative beats by aligning a shared silhouette, line, or geometric shape between a still photograph and a map (e.g., matching the contour of a coastline, road, or sketched outline to a satellite or vector map).
  * Map sequences are commonly built with **GEOlayers** (animating latitude, longitude, zoom, bearing, and pitch) or **Google Earth Studio**, dipping the camera angle down into the terrain before cross-dissolving or morph-cutting into the ground-level archival photograph.

### 8. Photos Inside Frames or Screens
* **Style (NEO / Moon / Johnny Harris / Vox):**
  * Rather than filling 16:9 edge-to-edge with a low-res or awkwardly proportioned archival photo, editors embed photos inside **Polaroid frames, archival newspaper layouts, browser/document windows, or vintage CRT/TV screens** (often overlaid with scanlines, glass glare, and vignette).
  * Putting the photo inside a physical or UI frame creates natural negative space for kinetic typography, callout lines, and secondary parallax layers.

### 9. Rotoscoped Highlights
* **Style (Vox / Sam Ellis / Johnny Harris):**
  * **Highlighter sweeps & hand-drawn circles:** Semi-transparent bright yellow or red marker strokes are drawn with the Pen tool over documents, faces, or crowd photos, set to **Multiply** (so ink blends naturally over text/photo texture), and animated onto screen with **Trim Paths** synced to the narrator's voiceover.
  * **Subject isolation highlights:** When highlighting a person or object inside a busy photo, a rotoscoped/segmented mask isolates the subject so a colored rim, outline stroke, or brightness boost wraps cleanly around them while the background dims.

### 10. Projection onto 3D Planes
* **Style (Fern / NEO / Moon / James Jani):**
  * Used when flat 2.5D cards aren't convincing enough (e.g., orbiting around architecture, hallways, or street corners).
  * **Blender + fSpy workflow:** Editors load the still photo into **fSpy** to calibrate vanishing points and focal length, import that matched camera into **Blender**, model rough proxy 3D geometry (walls, pillars, ground planes, boxes matching buildings), and apply **Camera Projection (`UV Project`)** to project the photo onto the 3D planes.
  * **After Effects workflow:** Plugins like **Projection 3D** or **BAO Layer Sculptor** project textures onto angled AE 3D planes/meshes so perspective shifts realistically around corners.
  * **Documented tutorial references (found via search):**
    * *Blender Secrets* — *"Projection Mapping with fSpy"*
    * *"How to turn any 2D image into 3D! - Fspy/Blender Camera Projection Beginner Tutorial"*

### 11. AI Depth-Map Parallax & Tooling
* **How it works:** An AI monocular depth estimator outputs a grayscale depth map (bright = near, dark = far, or inverted depending on convention), replacing manual Photoshop layer cutting for fast turnarounds.
* **Tools surfaced in documentary/motion-design workflows:**
  * **Depth Anything / Depth Anything V2:** Open-source Python model used directly (to export depth sequences/EXRs) or wrapped inside plugins.
  * **After Effects plugins:** aescripts **Instant Depth Map** (built on Depth Anything V2), **Depth Scanner**, **Quick Depth 3 / Face 3D**, paired with AE's native **Displacement Map**, **Camera Lens Blur**, **3D Camera**, or Red Giant **Mir**.
  * **Other depth sources:** **MiDaS**, **Stable Diffusion ControlNet Depth**.
  * **Key limitation (Occlusion tearing):** Shifting pixels purely via a depth map stretches edges where background pixels were hidden behind a foreground object. Production pipelines either limit camera travel, crop/zoom slightly, or run **AI inpainting** (e.g., Stable Diffusion Inpaint / **LaMa**) to fill occluded background areas behind foreground masks.

---

## Web / Remotion Pipeline Feasibility (With Depth Map + Segmentation Masks)

Assuming your pipeline inputs are **(a) source photo**, **(b) grayscale depth map** (e.g., from Depth Anything V2), and **(c) segmentation mask(s)** (e.g., from SAM), here is what can be built deterministically in code using **Remotion**, **`@remotion/three` (Three.js / React Three Fiber)**, **`@remotion/effects`**, **GLSL shaders**, and **SVG/CSS**:

| Technique | Feasibility in Web/Remotion | Required Inputs Beyond Depth + Mask | Recommended Implementation |
| :--- | :--- | :--- | :--- |
| **1. 2.5D Parallax (multi-layer)** | **Yes (with inpainting)** | Inpainted background plate (e.g., LaMa) to avoid holes behind masks | Separate `<mesh>` planes in `@remotion/three` spaced on Z-axis; animate camera via `useCurrentFrame()` + `interpolate()` |
| **2. Cut-out + Drop Shadow on Texture** | **Yes (Native)** | Paper/cardboard texture image | Mask cutout via CSS/SVG `<mask>` or alpha shader; `@remotion/effects/drop-shadow` or `<feDropShadow>` + SVG `feTurbulence`/`feDisplacementMap` for torn edges |
| **3. Physical Prints on Desk + Lamp** | **Yes (Native)** | Desk surface texture | `@remotion/three` angled `PlaneGeometry` prints casting real shadows onto desk plane under an animated Three.js `SpotLight` |
| **4. Scanned / Print Look** | **Yes (Native)** | Optional paper/dust overlay | `@remotion/effects/halftone`, custom GLSL scanline/grain/ink-bleed shader, or CSS `mix-blend-mode: multiply` overlays |
| **5. Duotone / Color Isolation** | **Yes (Native)** | None | `@remotion/effects/duotone` or SVG `<feColorMatrix>`; for color isolation, mix monochrome/duotone background with full-color pixels using the segmentation mask in GLSL or layered `<Img>` |
| **6. Slow Push + Depth of Field** | **Yes (Native)** | None | `@remotion/three` camera Z-push + Three.js `EffectComposer` DoF bokeh pass, or custom fragment shader blurring proportional to `abs(depth - focusDepth)` |
| **7. Match Cut (Photo ↔ Map)** | **Partial / Pre-baked** | Map tiles/vector data (MapLibre/Mapbox or pre-rendered map video) | Code can animate zoom/rotation/crossfade/affine transform (`interpolate()`), but matching geographical features requires aligned map coordinates or manual anchor points |
| **8. Photos Inside Frames / Screens** | **Yes (Native)** | Frame/CRT bezel asset (or procedural shader) | React/SVG/Three.js frame container + CRT curvature/scanline/glare fragment shader |
| **9. Rotoscoped Highlights** | **Yes (Native)** | None (uses segmentation mask or vector path) | **Rim/subject highlight:** dilate segmentation mask in shader to draw animated outline/glow around subject. **Marker sweep:** SVG `<path>` with `strokeDashoffset` driven by `useCurrentFrame()` and `mix-blend-mode: multiply` |
| **10. Projection onto 3D Planes** | **Limited** | Camera calibration + 3D proxy geometry | True architectural corner projection needs 3D room/building geometry + UV projection; a depth map alone only supports height-field mesh displacement (`displacementMap`), which distorts at steep camera angles |
| **11. AI Depth-Map Parallax** | **Yes (Native)** | Optional inpainted background for large moves | `@remotion/three` `<ThreeCanvas>` with custom GLSL **fixed-point iteration** UV solver, **Parallax Occlusion Mapping (POM)**, or dense `PlaneGeometry(w, h, 256, 256)` + `displacementMap` |

### Key Implementation Patterns for Remotion + Three.js

1. **Always drive time from `useCurrentFrame()` (never `Date.now()`):**
   Remotion renders frames deterministically on Node/Lambda/CLI. Pass `frame / fps` and `interpolate(frame, ...)` values directly into shader uniforms and camera positions rather than relying on wall-clock delta inside `useFrame`.

2. **Solving edge-tearing on AI depth-map parallax in GLSL:**
   * **Naive UV shifting (`uv + offset * depth`) breaks** at sharp silhouette edges (producing ghosting/double edges).
   * **Better shader approach (Fixed-Point Iteration or Parallax Occlusion Mapping):** Iteratively raymarch/converge on the source pixel inside the fragment shader using `uDepth`, paired with a slight zoom (`uScale > 1.0`) and clamping to hide border stretching.
   * **Best quality (Hybrid Depth + Segmentation + Inpainting):**
     * Layer 1 (Background): Inpaint behind the segmentation mask during asset prep, then render with subtle depth displacement.
     * Layer 2 (Foreground): Render the segmented subject on a separate plane or mesh closer to the camera (with optional localized depth displacement and subtle cast shadow onto Layer 1). This eliminates foreground-to-background silhouette stretching completely.

3. **Combining Segmentation Masks + Depth Maps for Documentary Effects:**
   * **Selective Depth of Field:** Lock `uFocusDepth` to the average depth value inside the foreground segmentation mask so the subject automatically stays tack-sharp during a camera push.
   * **Rotoscoped Subject Rim / Pop:** Sample the segmentation mask with a 1–3 px neighborhood offset in a fragment shader to generate a crisp animated paper-cutout border, highlighter glow, or duotone-background / full-color-subject split automatically with zero manual rotoscoping.
   * **Native Remotion Post-Processing (`@remotion/effects`):** Stack `duotone()`, `halftone()`, and `dropShadow()` directly onto layers or `<ThreeCanvas>` outputs for the tactile Vox/Johnny Harris print aesthetic without writing every filter from scratch.
