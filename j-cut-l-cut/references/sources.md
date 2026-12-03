# Research sources

1. Adobe Help — [Perform J cuts and L cuts](https://helpx.adobe.com/premiere/desktop/edit-projects/trim-clips/perform-j-cuts-and-l-cuts.html). Practical description of incoming-scene audio before the image (J) and outgoing-scene audio continuing over the next image (L).
2. Adobe Creative Cloud — [L cut: What is an L cut and J cut in film?](https://www.adobe.com/creativecloud/video/post-production/cuts-in-film/l-and-j-cut.html). Split-edit workflow and practical editing context.
3. TechSmith — [How to Edit Videos: L-Cuts and J-Cuts](https://www.techsmith.com/blog/how-to-edit-videos-l-cuts-and-j-cuts/). Explains J-cut as audio advance/prelap and L-cut as outgoing audio overlap.
4. Academic article — [Conflicting modalities in feature film: from contrapuntal editing to internal diegetic sound](https://doi.org/10.1515/sem-2023-0068). Discusses J-cut prelap and L-cut postlap in relation to audiovisual meaning.
5. Humanities LibreTexts — [Sound Editing](https://human.libretexts.org/Courses/Nashville_State_Community_College/Tokyo_in_Film/04%3A_Post-Production/04.02%3A_Sound_Design/4.2.01%3A_Sound_Editing). Discusses sound bridges, continuity and asynchronous sound.

## Implementation decisions

- The classifier follows the source-specific definition: incoming-source audio must cross the picture cut to qualify as J; outgoing-source audio must cross the cut to qualify as L.
- Generic music/ambience beds are not automatically assigned to either side.
- The tool reports measurements and review triggers, not aesthetic judgments.
- All source attribution and media-handle metadata are supplied by the editor; no media recognition is performed.
