# OMNIEDIT Render Core

The renderer compiles EDL 1.0/1.1 into FFmpeg execution and fails closed for every unsupported instruction. EDL 1.1 render features require explicit source references, explicit font files for text, and validated timing. Default output encoding uses H.264 CRF 16 with the slow preset and AAC 320 kb/s; a full-source identity clip may use stream copy. Output verification measures duration, frame rate/count, A/V synchronization, black intervals, silence intervals, codecs, and output-size compliance. Oversized outputs are split losslessly at available keyframes.

## Capability matrix

<!-- FEATURE_MATRIX_START -->
| Feature | Renderer status |
|---|---|
| Hard cuts and embedded clip audio | supported |
| Crossfade / dip / fade transitions (video and audio) | supported |
| Constant speed and speed ramps (pitch-preserving audio) | supported |
| Crop / zoom / position / rotation keyframes | supported |
| Audio gain, fades and replacement source | supported |
| Rectangular delogo / inpaint | supported |
| Text and title clips with explicit font files | supported |
| Separate audio tracks, stills and graphic compositing | rejected |
<!-- FEATURE_MATRIX_END -->

The table between the markers is generated from `omniedit_render.planner.feature_matrix()` by `python tools/generate_render_feature_matrix.py`. Run with `--check` in CI to detect stale documentation.

## Commands

```bash
omniedit-render render assembly.edl.json --output final.mp4
omniedit-render verify final.mp4
omniedit-render split final.mp4 --max-size-mb 29
omniedit-render proxy source.mp4 --output proxy.mp4
```

The renderer requires FFmpeg and FFprobe on `PATH`. It does not search for fonts: every text/title instruction must provide a valid `font_file` path.
