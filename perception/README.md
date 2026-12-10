# OMNIEDIT Perception

`omniedit-perceive` turns a video into files that a reviewer without eyes or ears, such as Claude, can actually read: contact sheets of timestamped frames, pictures of the soundtrack, and loudness measurements. It is the "look and listen" step for edit review. It does not edit, render or change the input file.

## Install

Python 3.10 or newer and FFmpeg with FFprobe on `PATH` (a font such as DejaVu Sans lets frames carry time labels). From the repository root:

```bash
python -m pip install -e ./common
python -m pip install -e ./media
python -m pip install -e './perception[test]'
```

## Use

```bash
omniedit-perceive my-edit.mp4 -o review-bundle
omniedit-perceive my-edit.mp4 -o review-bundle --every 1 --scenes --transcript my-edit.srt
omniedit-perceive my-edit.mp4 -o review-bundle --at 12.5,40,61.2 --overwrite
```

The output folder must be new or empty; `--overwrite` replaces only the files this tool wrote and leaves anything else alone. Exit status is 0 on success and 2 for invalid input or a failed media step.

| Option | Default | Meaning |
|---|---|---|
| `--every` | 2 | Seconds between frames; the interval widens so there are at most `--max-frames` (72) |
| `--at` | none | Capture exactly these seconds instead of an interval |
| `--start`, `--end` | whole file | Sample only this range |
| `--cols`, `--rows`, `--width` | 4, 3, 400 | Contact sheet grid and frame cell width in pixels |
| `--scenes` | off | Add a frame 0.1 s after each detected scene change |
| `--transcript` | none | SRT or WebVTT file; its cues are attached to the sheet that covers them |
| `--no-frames`, `--no-audio` | off | Skip one half |

## What you get

```text
review-bundle/
  PERCEPTION.md        which file to open first and what to look for
  perception.json      every number, cell time and cell box, schema-checked
  sheets/sheet_001.jpg ...   frames in a grid, left to right then down, each labelled with its time
  audio/waveform.png         the whole soundtrack as one picture
  audio/spectrogram_001.png ...   frequency over time, log scale 40 to 16000 Hz when FFmpeg allows
```

`perception.json` also holds EBU R128 integrated loudness, loudness range and true peak, the RMS level for every second, level jumps of 6 dB or more, silent regions, clipping ratio, onset count and a rough tempo estimate. Schema: `src/omniedit_perception/schemas/perception.schema.json`.

## What it cannot do

- Frames are stills. Motion between them, camera moves and quick cuts are inferred, not seen.
- Sound is shown as pictures and numbers. Voice acting, music mood and lyrics are not judged.
- Speech is not transcribed. Add a subtitle file and its words sit on the same timeline.
- Scene changes come from a frame-difference threshold and can miss dissolves or flag flashes.
- Output size grows with length: 72 frames by default means about 6 sheets at 4 by 3.

## Test

```bash
python -m pytest perception/tests -q
```

Tests that need FFmpeg are skipped when it is not installed.
