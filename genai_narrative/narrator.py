import functools
from .client import get_client
from .prompts import SOCIAL_ENGINEERING_NARRATIVE_PROMPT, ATTACK_DESCRIPTION_PROMPT, EXPLANATION_PHRASING_PROMPT

MODEL_NAME = "llama3-8b-8192" # Fallback if list fails or as default

def _call_groq(prompt: str) -> str | None:
    client = get_client()
    if not client:
        return None
        
    try:
        completion = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=150,
        )
        return completion.choices[0].message.content.strip()
    except Exception as e:
        print(f"Groq API call failed: {e}")
        return None

@functools.lru_cache(maxsize=100)
def generate_social_engineering_narrative(intensity: float, signal: str) -> str:
    prompt = SOCIAL_ENGINEERING_NARRATIVE_PROMPT.format(intensity=intensity, signal=signal)
    result = _call_groq(prompt)
    if result:
        return result
    return f"[Template] Victim was manipulated via social engineering (intensity {intensity}) targeting {signal}."

@functools.lru_cache(maxsize=50)
def generate_attack_description(family: str, characteristics: list[str], why_missed: str) -> str:
    prompt = ATTACK_DESCRIPTION_PROMPT.format(family=family, characteristics=characteristics, why_missed=why_missed)
    result = _call_groq(prompt)
    if result:
        return result
    return f"[Template] {family} attack characterized by {', '.join(characteristics)}. Missed because {why_missed}."

@functools.lru_cache(maxsize=500)
def phrase_explanation(evidence_list: tuple[str, ...]) -> str:
    prompt = EXPLANATION_PHRASING_PROMPT.format(evidence_list=", ".join(evidence_list))
    result = _call_groq(prompt)
    if result:
        return result
    return f"[Template] The transaction was flagged due to the following evidence: {', '.join(evidence_list)}."
