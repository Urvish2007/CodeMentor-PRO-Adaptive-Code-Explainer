"""
CodeMentor Pro - Groq LLM wrapper.
Handles API connection and bulletproof JSON parsing.
"""
import json
from groq import Groq
import base64
from config import GROQ_API_KEY1, GROQ_MODEL, GROQ_VISION_MODEL, LLM_TEMPERATURE_OVERRIDE

_client = None


class LLMNotConfiguredError(RuntimeError):
    pass


def _get_client() -> Groq:
    global _client
    if _client is None:
        if not GROQ_API_KEY1:
            raise LLMNotConfiguredError("GROQ_API_KEY is not set.")
        _client = Groq(api_key=GROQ_API_KEY1)
    return _client


def _temp(default: float) -> float:
    # evals set CM_LLM_TEMPERATURE to pin every call to one value; the app never sets it
    return float(LLM_TEMPERATURE_OVERRIDE) if LLM_TEMPERATURE_OVERRIDE else default

def call_groq_vision_ocr(image_path: str) -> str:
    """
    Image ko Groq ke vision model ko bhejta hai aur usme jo bhi code dikh raha
    hai, usse exactly waisa hi transcribe karwata hai (OCR). Caller (app.py)
    ki zimmedari hai ki user ko yeh review karne de before trusting it —
    vision OCR characters galat padh sakta hai.
    """
    client = _get_client()
    with open(image_path, "rb") as f:
        b64_image = base64.b64encode(f.read()).decode("utf-8")

    response = client.chat.completions.create(
        model=GROQ_VISION_MODEL,
        temperature=0.0,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Transcribe ONLY the source code visible in this image, exactly as written. "
                            "Preserve indentation, line breaks, and symbols precisely. "
                            "Do not explain, describe, or add commentary — output the raw code only, "
                            "no markdown code fences."
                        ),
                    },
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_image}"}},
                ],
            }
        ],
    )
    return response.choices[0].message.content.strip()

def call_groq_text(system_prompt: str, user_content: str, temperature: float = 0.3) -> str:
    """Plain text completion, single turn."""
    client = _get_client()
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        temperature=_temp(temperature),
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
    )
    return response.choices[0].message.content


def call_groq_chat(system_prompt: str, history: list, user_content: str, temperature: float = 0.4) -> str:
    """
    Multi-turn completion for follow-up conversations.
    `history` is a list of either {"role": ..., "content": ...} dicts (possibly
    with extra keys like Gradio's 'metadata') or (role, content) tuples.
    """
    client = _get_client()
    messages = [{"role": "system", "content": system_prompt}]
    for turn in history:
        if isinstance(turn, dict):
            role = turn.get("role")
            content = turn.get("content")
        else:
            role, content = turn
        if role and content:
            messages.append({"role": role, "content": content})  # sirf role+content, kuch aur nahi
    messages.append({"role": "user", "content": user_content})

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        temperature=temperature,
        messages=messages,
    )
    return response.choices[0].message.content


def call_groq_json(system_prompt: str, user_content: str, temperature: float = 0.2) -> dict:
    """JSON-mode completion with fallback parsing."""
    client = _get_client()
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        temperature=_temp(temperature),
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": system_prompt + "\n\nRespond ONLY with valid JSON. No preamble, no markdown fences.",
            },
            {"role": "user", "content": user_content},
        ],
    )
    raw = response.choices[0].message.content
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        cleaned = raw.strip().strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            return {}  # Safe fallback to prevent raw tracebacks in UI