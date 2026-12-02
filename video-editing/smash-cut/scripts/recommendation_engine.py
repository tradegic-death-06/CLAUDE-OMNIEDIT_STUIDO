def recommend(t):
 score=t.get('score',0); confidence=t.get('confidence',0)
 if confidence<.25: return 'Collect more annotations; do not treat the score as an editorial verdict.'
 if score>=75: return 'Strong contrast candidate. Review motivation, readability, and whether abruptness serves the beat.'
 if score>=55: return 'Potential smash cut. Compare against a straight cut and test adjacent cut points.'
 if score>=35: return 'Moderate contrast. Strengthen a contrast only if the story supports it.'
 return 'Likely ordinary continuity cut. Avoid forcing discontinuity without editorial purpose.'
