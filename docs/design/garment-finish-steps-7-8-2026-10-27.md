# Character garment finish and lighting — steps 7–8

**Paused at the user's request.** Implementation and the production build passed, but final acceptance is incomplete. Only the garment-only balanced three-pair batch is complete (+3.3% p50, +4.8% p95). Cinematic measurements were interrupted; final-lighting benchmarks, final matched production screenshots, motion/behavior review, the consolidated performance report and commits remain pending. Evidence links below describe the intended completed report and may not exist yet. Temporary benchmark swaps were restored to the recorded final asset/source hashes before pausing.

The runtime assets now have broader rest-shape folds, a raised diagonal overlap, inward turned hems and fitted waist-to-thigh deformation at all three character LODs. One lighting profile rebalances the existing sun, sky fill and exposure. The 126 residents, 51/50/19/6 zone allocations, 63 behavior participants, walking logic, district and production cameras remain locked.

## Step 7: explicit browser-compatible garment export

- Six GLBs and six new editable Blender sources are authored from immutable accepted inputs. Existing editable sources and original provenance remain intact.
- Folds, waist fit, overlaps and hems are actual geometry merged into the existing garment primitive. Four weights use existing bones; no new mesh node, material, texture, skeleton or garment draw is introduced.
- Waist bending is concentrated near the waistband; the lower wrap follows the pelvis and thighs more gently. This avoids bending the entire male wrap like a rigid extension of the abdomen.
- Only previously removed source skin triangles exposed by the approved poses are restored. Existing body vertices and triangles retain their original prefix; no additional anatomy is cut away to make clothing pass.
- The browser keeps its shared bone-animation atlas. This is fitted skinning, not arbitrary cloth simulation or a Blender modifier running in WebGL. Blender [Corrective Smooth](https://docs.blender.org/manual/en/4.2/modeling/modifiers/deform/corrective_smooth.html) is an authoring tool; no unsupported modifier export is assumed here.

The actual browser pose fixtures sample 83 female and 85 male poses per LOD: walking, idle, authored actions, blended actions, carrying and deep worker bends. Coverage, primary triangle distortion and section area pass for all six assets. Sections are measured in their own plane, so normal tilt does not masquerade as volume loss. Synthetic tests verify that containment handles open hems and that section area is invariant under rotation. Analysis caps exist only inside the test and are never exported.

These sampled tests and motion review are not proof of physically collision-free cloth in every possible pose. The nearest-normal depth retained in the audit is diagnostic: open skin boundaries can make its sign misleading. The export deliberately retains a small, fitted runtime solution rather than claiming physical cloth.

## Step 8: shared lighting and controlled rollout

The same profile applies across locked tour views: exposure 1.16, contrast 1.005, sky fill 1.02, sun intensity 2.9 and indirect intensity 2.38. Sky and ground fill colors keep shaded skin and linen readable; the sun remains warm. The existing irradiance bake, fog density, sun direction, contact-shadow pass, shadow-map sizes and quality-tier settings are retained. This is a lighting calibration, not a new indirect-light bake.

The inspection started with the existing nine live reference rigs, then the garment-only stage and final lighting stage were measured with all 126 residents. Balanced and cinematic tiers use the same assets and the existing shared GPU crowd architecture. The pose atlas remains two 656 × 1219 RGBA32F textures (25,589,248 bytes total); garment changes add no texture residency.

## Matched comparison evidence

The three production views retain their exact camera, viewport, layout roots and animation time. Full-length reference views use repeatable inspection cameras with nine actors to prevent the crowd blocking the garment; they do not change production cameras or actor roots.

| View | Accepted baseline | Garments only | Final lighting |
| --- | --- | --- | --- |
| Main street | [Before](screenshots/hero-street-main-garment-finish-before.png) | [Garments](screenshots/hero-street-main-garment-finish-garments.png) | [After](screenshots/hero-street-main-garment-finish-after.png) |
| Street entry | [Before](screenshots/street-entry-garment-finish-before.png) | [Garments](screenshots/street-entry-garment-finish-garments.png) | [After](screenshots/street-entry-garment-finish-after.png) |
| Material view | [Before](screenshots/hero-street-material-garment-finish-before.png) | [Garments](screenshots/hero-street-material-garment-finish-garments.png) | [After](screenshots/hero-street-material-garment-finish-after.png) |
| Female reference | [Before](screenshots/hero-street-main-garment-finish-full-female-before.png) | — | [After](screenshots/hero-street-main-garment-finish-full-female-after.png) |
| Male reference | [Before](screenshots/hero-street-main-garment-finish-full-male-before.png) | — | [After](screenshots/hero-street-main-garment-finish-full-male-after.png) |

Motion evidence: [30 seconds before](screenshots/hero-street-main-garment-finish-30s-before.webp), [30 seconds after](screenshots/hero-street-main-garment-finish-30s-after.webp).

## Reproduce

1. `npm run build:garment-finish` — rebuild native sources, six GLBs, pose audit and integrity revision from immutable inputs. Requires Blender 5.1 or `BLENDER_BIN`.
2. `npm run build` — all existing integrity/content/behavior checks plus the current garment check, TypeScript and production builds.
3. `node tools/benchmark-garment-finish.mjs --label=garment-garments-balanced --garments-only --quality=balanced --runs=3 --crowd-warmup` — geometry stage. Repeat for cinematic and final stage without `--garments-only`, using the labels recorded by the report script.
4. `node tools/capture-garment-finish.mjs garment-finish-after --hardware --all` — matched production views. `--phase=before` restores immutable inputs temporarily; `--phase=garments` retains original lighting. Every command restores final assets in `finally`.
5. `node tools/capture-garment-motion.mjs` and the existing action/behavior audit scripts through the capture wrapper. `node tools/report-garment-finish.mjs` checks comparisons, archives exact raw JSON with SHA-256 and enforces the 5% p50/p95 gate.

The machine-readable comparison report and lossless raw archive hold the measured frame times, draw calls, texture residency, pose results and exact before/after source hashes. No headset result is claimed; the selected target is Intel HD 4600 desktop.
