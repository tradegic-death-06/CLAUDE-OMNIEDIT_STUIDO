# Sources and Research Notes

The editorial framework draws on established film-editing theory and educational resources. These sources inform the human workflow; the Python toolkit implements only structured annotation analysis, not a psychological theory of emotion.

1. Walter Murch, *In the Blink of an Eye: A Perspective on Film Editing*. The Rule of Six places emotional truth first among editorial considerations. Publisher information: https://www.silmanjamespress.com/shop/in-the-blink-of-an-eye/
2. Karel Reisz and Gavin Millar, *The Technique of Film Editing*. The discussion of montage includes metric, rhythmic and tonal montage, including tone as an emotional guide. A preview excerpt surfaced during research: https://eclass.asfa.gr/modules/document/file.php/DIGITALARTS121/%5BKarel_Reisz%2C_GAVIN_MILLAR%5D_Technique_of_Film_Editting.pdf
3. International Cinema and Culture Pressbooks, “Editing,” educational chapter covering shot duration, rhythm, continuity, reaction shots and shot/reverse-shot: https://icc.pressbooks.pub/iccfilm110/chapter/chapter-6-editing/
4. University of Colorado / LibreTexts, “Editing: Constructing Time and Space,” on shot duration, viewer processing time and the emotional weight of holding a shot: https://pressbooks.pub/reframingcinema/chapter/editing/
5. Armstrong, Cornell University dissertation, *Facial Expression, Emotional Tension, and Film*, discussing how juxtaposition and context shape interpretation: https://ecommons.cornell.edu/bitstream/handle/1813/70453/Armstrong_cornellgrad_0058F_11899.pdf?sequence=1

## Implementation boundaries

These sources do not justify automatic emotion detection from cut speed, music loudness, facial expression or shot duration. The toolkit therefore requires human-authored emotion labels and annotations. The valence/arousal coordinates in the sample profile are optional editorial descriptors, not validated measurements of any individual or audience.
