# OMNIEDIT Render Core

Python 3.11 or newer is required (`requires-python = ">=3.11"`).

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
omniedit-render evidence final.mp4 --output-dir reports/final
omniedit-render split final.mp4 --max-size-mb 29
omniedit-render proxy source.mp4 --output proxy.mp4
```

The renderer requires FFmpeg and FFprobe on `PATH`. It does not search for fonts: every text/title instruction must provide a valid `font_file` path. See the [CI render worker guide](WORKER.md) for the owner-operated GitHub Actions worker. The EDL schema can describe separate audio tracks, stills and graphics, but the renderer currently rejects those operations, as shown in the capability matrix.


## Render evidence pack

Use the evidence command for a durable post-render report:

```bash
omniedit-render evidence final.mp4 --output-dir reports/final
```

It writes `verification.json`, `verification.md`, and `frame-contact-sheet.png`. The report records measured duration, frame rate/count, resolution, video/audio codecs, FFmpeg loudness measurements (integrated LUFS, true peak and loudness range), black-frame intervals, silence intervals, and A/V synchronization checks. Video-only outputs are supported; loudness is marked not present when there is no audio stream.

The contact sheet samples the render for human visual inspection. **The report never claims visual quality from metrics:** a human must inspect the contact sheet and play the complete output at normal speed.
