# Sources and Research Notes

1. Blackmagic Design, DaVinci Resolve 18 Editor's Guide, “Utilizing Split Edits.” Explains incoming sound before picture for J-cuts and picture-first/outgoing-sound continuation for L-cuts. https://documents.blackmagicdesign.com/UserManuals/DaVinci-Resolve-18-Editors-Guide.pdf
2. Adobe, “Add J cuts and L cuts to your filmmaking toolkit.” Covers split edits, timeline shapes, scene flow, dialogue reactions and editing workflows. https://www.adobe.com/creativecloud/video/discover/j-cut-and-l-cut.html
3. TechSmith, “How to Edit Videos: L-Cuts and J-Cuts.” Explains audio advance, audio continuation, anticipation and continuity. https://www.techsmith.com/blog/how-to-edit-videos-l-cuts-and-j-cuts/
4. Government of India, Video Editing: Adobe Premiere Pro, chapter on video editing, includes a J/L-cut explanation.

Implementation uses strict editorial association: incoming-associated audio must span the picture cut to qualify as J; outgoing-associated audio must span it to qualify as L. Generic music/ambience overlap is not automatically classified as a split edit. Sources explain creative use; code validates supplied metadata only.
