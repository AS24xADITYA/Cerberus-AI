SOCIAL_ENGINEERING_NARRATIVE_PROMPT = """
You are generating a short (2-3 sentence) FICTIONAL, SYNTHETIC scenario summary
for a fraud-detection training dataset. Do not reference real people, real
companies, or real events. Describe, in general terms, the type of pretext
category used (e.g., "impersonation of a trusted institution", "urgency-based
manipulation", "fake prize/refund claim") that led a synthetic customer to
authorize a payment. Keep it abstract and behavioral — focus on the payment
decision pattern, not a literal script.

Attack intensity: {intensity}
Target behavioral signal: {signal}
"""

ATTACK_DESCRIPTION_PROMPT = """
Write a concise, professional 2-3 sentence description of the following
fraud attack pattern for a security dashboard. Be factual and technical,
no dramatization.

Attack family: {family}
Behavioral characteristics: {characteristics}
Why traditional rule-based systems miss it: {why_missed}
"""

EXPLANATION_PHRASING_PROMPT = """
Rephrase the following list of fraud-detection evidence signals into a short,
plain-English paragraph (2-3 sentences) suitable for a security analyst
dashboard. Do not invent any evidence not listed. Do not state a
final verdict, only summarize the evidence.

Evidence signals: {evidence_list}
"""
