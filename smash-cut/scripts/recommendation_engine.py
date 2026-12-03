"""Editorial guidance based on score, confidence, and component profile."""
def recommend(t):
    score=t.get('score',0); confidence=t.get('confidence',0); parts=t.get('components',{})
    if confidence<.25: return 'Collect more annotations; do not treat the score as an editorial verdict.'
    if score>=75 and parts.get('audio',0)>=.85: return 'Strong contrast candidate. Audition at a controlled playback level and verify dialogue clarity, motivation, and timing.'
    if score>=75: return 'Strong contrast candidate. Review motivation, readability, performance timing, and whether abruptness serves the beat.'
    if score>=55: return 'Potential smash cut. Compare against a straight cut and test adjacent cut points.'
    if score>=35: return 'Moderate contrast. Strengthen a contrast only if the story supports it; avoid discontinuity for its own sake.'
    return 'Likely ordinary continuity cut. Avoid forcing discontinuity without a clear editorial purpose.'
