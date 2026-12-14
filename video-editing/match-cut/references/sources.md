# Sources

- Adobe, match cut overview: https://www.adobe.com/creativecloud/video/post-production/match-cut.html
- Adobe, continuity editing: https://www.adobe.com/creativecloud/video/post-production/continuity-editing.html
- Blackmagic Design, DaVinci Resolve support/manuals: https://www.blackmagicdesign.com/support/
- Reframing Cinema, open film textbook: https://reframingcinema.com/

These sources inform the editorial taxonomy. The repository scoring system is an explicit engineering interpretation, not an industry-standard metric.

## Status of the numeric defaults

The colour measure is CIE76 distance in CIELAB (CIE 15, *Colorimetry*), a standard formula; the free and full limits of 5 and 50 are working practice. The 15 and 135 degree direction limits, the 5 and 35 percent centre limits, the 0.35 scale tolerance, the 0.3 critical floor, the 0.75 strong-dimension cut and the profile weights are not taken from any standard or from audience studies. They are editorial defaults for ranking review candidates and should be calibrated with `scoring-model.md`.
