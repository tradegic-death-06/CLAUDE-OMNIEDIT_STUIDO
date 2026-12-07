# Sources and status of the numbers

## Background reading

- Walter Murch, *In the Blink of an Eye* (2nd ed., Silman-James Press, 2001): cut points, rhythm and what the audience notices.
- David Bordwell and Kristin Thompson, *Film Art: An Introduction*: continuity editing and the 180 degree rule. The 30 degree guideline is common editing-textbook practice and is not attributed to a single source here.
- Jean-Luc Godard, *A bout de souffle* (1960): the film most often cited for making jump cuts a visible style.
- FFmpeg documentation, filters `silencedetect`, `volumedetect`, `acrossfade`, `scale`, `crop`: https://ffmpeg.org/ffmpeg-filters.html

## Status of the numeric defaults

The defaults (3 dB, 15 percent size change, 30 degrees, 0.12 to 0.6 s pause, 10 and 80 ms fades, 150 ms audio lead, step list 1.10 to 1.25) are common editing practice for talking-head material. They are not taken from these books, not standardised, and not validated against audience studies. Treat them as a starting profile and calibrate with `references/calibration.md`.
