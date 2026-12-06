# Koishi Live2D Rig

Live2D Cubism rig and layered source assets for **Koishi Komeiji**.

The artwork is based on Koishi's sprite from **Touhou 14.5: Shinpiroku - Urban Legend in Limbo**, redrawn into a front-view illustration and separated into individual layers for Live2D rigging.

## Preview

| Idle & Live Physics | Facial Expressions & Blush | Body Sway & Skirt Follow-Through |
| :---: | :---: | :---: |
| ![Koishi Idle & Physics](assets/koishi-idle-physics.webp) | ![Koishi Facial Expressions](assets/koishi-expressions.webp) | ![Koishi Body Sway](assets/koishi-body-sway.webp) |
| Head motion, blink, breath & 60 FPS hair/skirt/ribbon physics ([MP4](assets/koishi-idle-physics.mp4)) | Synced L/R blink, `EyeSmile`, `Brow` lift/form, `Mouth` & `Cheek` blush ([MP4](assets/koishi-expressions.mp4)) | `Body X/Y/Z` lean & pitch with waist seam & skirt follow-through ([MP4](assets/koishi-body-sway.mp4)) |

## Repository Contents
- `Koishi-Live2D.cmo3` — Active Live2D Cubism 5.3 project file containing the rigged model.
- `Koishi-Separate-Face-Parts.psd` — 21-layer PSD with left/right split facial parts (`eyebrow_L/R`, `eyelash_L/R`, `eyewhite_L/R`, `irides_L/R`, `ears_L/R`, `front_hair`, `back_hair`, `headwear`, `face`, `nose`, `mouth`, `topwear`, `top_ribbon`, `handwear`, `legwear`, `leg`).
- `See_through_NF4_Colab.ipynb` — Google Colab notebook used for the initial AI-assisted layer separation pass (used as a starting guide before manual cleanup and splitting in PhotoCraft).
- `animate_koishi.py` — Pure-stdlib Python driver for automating synchronized L/R facial expressions and 50 Hz `Body X/Y/Z` physics sweeps inside Cubism's **Physics Settings** preview window (`expr`, `body`, `all`).
- `assets/` — 30 FPS animated `.webp` previews embedded above and their optimized full-resolution `.mp4` captures.

## Tools Used
- **Initial Layer Separation:** [See-Through](https://github.com/shitagaki-lab/see-through) NF4 pipeline via Google Colab (`See_through_NF4_Colab.ipynb`).
- **Manual Layer Cleanup & Separation:** **PhotoCraft** (open-source Photoshop alternative).
- **Live2D Rigging & Preview:** **Live2D Cubism Editor 5.3.05 FREE**.

## Current Rig State
- **Eye Blinking (`ParamEyeLOpen`, `ParamEyeROpen`):** Independent L/R blink with 5-key eye-white masks (`0.0, 0.1, 0.25, 0.5, 1.0`) aligned beneath the descending upper lashes and zero-area closure at `0.0` so irises stay cleanly clipped.
- **Eye Smile (`ParamEyeLSmile`, `ParamEyeRSmile`):** 2D `EyeOpen × EyeSmile` grids on `eyelash_L/R` (`[0.0, 0.5, 1.0] × [0.0, 1.0]`) and `eyewhite_L/R` (`[0.0, 0.1, 0.25, 0.5, 1.0] × [0.0, 1.0]`), lifting the lower lid cleanly on open smiles and arching closed blinks into cheerful `◠` curves with zero iris bleed.
- **Eyebrows (`ParamBrowLY/RY`, `ParamBrowLX/RX`, `ParamBrowLAngle/RAngle`, `ParamBrowLForm/RForm`):** Nested `Brow L/R XY` (`3×3` position) and `Brow L/R Angle` (`±13°` tilt) warp deformers under `Head Front XY`, wrapping HQ `256×128` redrawn `eyebrow_L/R` meshes (matching the original curves at `drawOrder = 520` above `front_hair`) with `-1.0 / 0.0 / +1.0` `Form` keys (scowl arch vs. cheerful dome) for independent and combinable L/R expressions.
- **Eye Gaze (`ParamEyeBallX`, `ParamEyeBallY`):** 3×3 iris movement (`±2.14 px` X, `±1.70 px` Y) clipped to `eyewhite_L/R`.
- **Head XYZ (`ParamAngleX`, `ParamAngleY`, `ParamAngleZ`):**
  - `Head Z` rotation deformer pivoted at the neck/collar (`384.0, 150.0`, `±5.32°`).
  - Depth-layered 3×3 warp deformers (`Head Front XY`, `Head Face XY`, `Head Back XY`) with front-to-back parallax, neck anchoring on `face`, and restrained `Curved Surface` sway on `front_hair`.
  - `front_hair` (`drawOrder = 510`) sits above `eyelash_L/R` (`500`), while `eyebrow_L/R` sit on top at `drawOrder = 520`.
- **Breathing (`ParamBreath`):**
  - `Breath` warp deformer (`0.0, 1.0`) inside `Body Z → Body XY`, wrapping `Head Z`, `topwear`, `top_ribbon`, and `handwear`.
  - Subtle inhale lift (`-2.4 px` at chest/shoulders, `-2.0 px` on head, tapering to `0.0 px` at the waist) and slight chest/shoulder expansion (`±1.4 px`).
- **Mouth (`ParamMouthOpenY`, `ParamMouthForm`):**
  - 4 painted open-mouth sub-meshes (`mouth_inside`, `mouth_tongue` clipped inside `mouth_inside`, `mouth_upper_lip`, `mouth_lower_lip`) plus an HQ `128×128` redraw of the closed `mouth` smile preserving the original shape (with a subtly widened center break), rigged across `ParamMouthOpenY` (`0.0, 0.14, 0.32, 0.65, 1.0`) with proportional width (`~17.5 px` closed to `~16.5 px` open) and a subtle shadowed tongue (no upper teeth on normal speech).
  - Wrapped in a `Mouth Form` warp deformer (`ParamMouthForm`: `-1.0` pout/`"o"`, `0.0` neutral, `+1.0` smile/`:D`).
- **Cheek Blush (`ParamCheek`):** Soft coral-rose blush glow and delicate anime hatch strokes (`cheek_blush` `256×64` ArtMesh under `Head Face XY`, `drawOrder = 501`, clipped to `face`), fading smoothly from `0.0` to `0.92` opacity across `0.0 → 1.0`.
- **Hair, Skirt & Ribbon Physics (`ParamHairFront`, `ParamHairSide`, `ParamHairBack`):**
  - 6 anchored sway warp deformers (`-1.0, 0.0, 1.0`): `Hair Front Sway` and `Hair Side Sway` on `front_hair`, `Hat Ribbon Sway` on `headwear` (hat dome/brim pinned while the left yellow ribbon bounces), `Coat Tails Sway` on `top_ribbon`, `Skirt Sway` (`±5.6 px` hem sway) on `legwear`, and `Hair Back Sway` on `back_hair`.
  - 3 two-segment pendulum physics groups in `Physics Settings` (`Hair Front`, `Hair Side & Ribbon`, `Hair Back`) at `60 FPS`, driven by `Angle X/Y/Z`, `Body X/Z`, and `Breath`.
- **Body XYZ & Skirt Follow-Through (`ParamBodyAngleX`, `ParamBodyAngleY`, `ParamBodyAngleZ`):**
  - **Upper Body (`Body Z → Body XY → Breath`):** `Body Z` rotation deformer pivoted at the waist (`384.0, 330.0`, `±4.2°`) wrapping `Body XY` (`6×6`, `±9.2 px` lean with 2.5D sleeve/shoulder depth on `Body X`, `-6.6 / +7.6 px` pitch & chest tuck on `Body Y`), tapered smoothly at the waist seam.
  - **Skirt (`Skirt Body XY → Skirt Body Z → Skirt Sway → legwear`):** Waist-matched `±2.2 px` XY / `±4.2°` Z seam with `±8.5 px` bell-skirt hem sway, crouching flare (`+4.8 px`), Z-lag follow-through (`∓3.8 px`), and live `ParamHairSide` physics (`±5.6 px`).
  - **Legs (`Legs Body XY → Legs Body Z → leg`):** Subtle upper-thigh hip shift (`±2.0 px` / `±2.2°`) tapering smoothly to `0.0` below `y = 540` so knees, socks, and boots stay firmly planted.
- **2× HD Texture Upgrade:** All 18 base artwork textures (`face`, `front_hair`, `back_hair`, `headwear`, `ears_L/R`, `eyelash_L/R`, `eyewhite_L/R`, `irides_L/R`, `nose`, `topwear`, `top_ribbon`, `handwear`, `legwear`, `leg`) swapped cleanly with `2×` `waifu2x`-upscaled RGBA textures alongside the custom HD `eyebrow_L/R`, `mouth`, and `cheek_blush` sprites, with all UVs, deformers, clipping masks, and physics intact.
