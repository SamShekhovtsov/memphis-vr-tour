# Fitted garment finish, steps 7–8

These six editable Blender files and their runtime GLBs derive from the project's accepted character assets. Original human source attribution and licences remain in `../characters/PROVENANCE.md`; the original editable assets remain unchanged. Added garment folds, hems, overlaps and fitted weights are project-authored.

`tools/blender/author_garment_finish.py` rebuilds from immutable accepted GLBs in `../garment-finish-baseline/`, never from the last output. The procedure adds broad rest-shape folds, a raised diagonal overlap and inward turned hems, then assigns at most four weights from the existing skeleton. It restores only explicitly listed, previously concealed source skin triangles when an approved pose exposes them. It does not remove more anatomy.

Runtime export is a glTF rest mesh with fitted skinning. The existing shared bone-animation atlas deforms it using the existing bones. There is no exported cloth simulation, arbitrary vertex cache, new garment skeleton, runtime corrective-smoothing modifier, additional material, texture or garment draw call. Unity/Unreal can import the same rigged glTF sources; lighting needs calibration in each engine.

The packed pose fixtures contain actual browser shader matrices plus live carrier/worker poses. The six-asset audit samples coverage, primary-surface distortion and cross-section area measured in its own plane. Synthetic tests check open-hem containment and rotation invariance. Analysis-only caps close test proxies; they are never exported. Nearest-normal depth on an open skin mesh is a diagnostic, not an intersection-free guarantee. Extreme poses still require visual review.

Rebuild: `npm run build:garment-finish` with Blender 5.1 available, or set `BLENDER_BIN`. The packed approved fixtures are retained so the offline checks do not depend on a running browser. `tools/export-garment-approved-poses.js` can refresh fixtures through the existing local capture harness when the animation set changes; review and update the revision explicitly afterward.

Blender's [Corrective Smooth documentation](https://docs.blender.org/manual/en/4.2/modeling/modifiers/deform/corrective_smooth.html) describes an authoring modifier. This implementation deliberately exports ordinary skinned geometry rather than assuming that modifier executes in the browser.
