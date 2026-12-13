# Matching different cameras

Two cameras that look at the same face rarely agree. The checks here are the ones that show at the cut.

- **Colour temperature.** Different sensors and white-balance settings drift apart by several hundred kelvin. 150 K is the free tolerance, 800 K is a plainly different look.
- **Exposure.** Auto-exposure and different lenses change brightness by a third of a stop or more. 0.3 EV is free, a full stop is flagged hard.
- **Colour space and gamma.** A log camera cut against a Rec.709 camera is a conversion error, not a grade: the skill scores any mismatch 1.0 and the treatment names the conversion.
- **Audio source.** Each camera's onboard mic has its own tone. A programme should keep one mix; switching sources at the cut steps level and room tone. A 120 ms crossfade is the minimum, 400 ms when the source changes or the room tone moves 5 dB or more.

Apply the grade to the clip or the angle once, not per cut, then declare `graded` on the segments you have checked.
