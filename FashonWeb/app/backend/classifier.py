import base64
import json
import os
import re
from openai import OpenAI

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))

CLASSIFICATION_PROMPT = """You are a fashion expert AI. Analyze this garment image and return ONLY a valid JSON object with exactly these fields:

{
  "garment_type": "e.g. dress, jacket, trousers, shirt, skirt, coat, etc.",
  "style": "e.g. casual, formal, streetwear, bohemian, minimalist, etc.",
  "material": "e.g. cotton, silk, denim, leather, wool, polyester, etc.",
  "color": "primary color or color combination",
  "pattern": "e.g. solid, striped, floral, plaid, geometric, abstract, etc.",
  "season": "spring, summer, autumn, winter, or all-season",
  "occasion": "e.g. work, party, casual, athletic, evening, beach, etc.",
  "consumer_profile": "brief target demographic description",
  "trend_notes": "current trend relevance or styling notes",
  "location_context": "e.g. urban, beach, office, outdoor, etc.",
  "description": "2-3 sentence natural language description of the garment"
}

Return ONLY the JSON. No markdown, no explanation, no code blocks."""


def encode_image(image_path: str) -> str:
    with open(image_path, "rb") as f:
        return base64.standard_b64encode(f.read()).decode("utf-8")


def extract_json(text: str) -> dict:
    """Robustly extract JSON from model response."""
    text = text.strip()

    # Strip markdown code fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"\s*```$", "", text, flags=re.MULTILINE)
    text = text.strip()

    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to find first {...} block
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not extract valid JSON from response: {text[:200]}")


REQUIRED_FIELDS = [
    "garment_type", "style", "material", "color", "pattern",
    "season", "occasion", "consumer_profile", "trend_notes",
    "location_context", "description"
]


def normalize_classification(data: dict) -> dict:
    """Ensure all required fields exist, filling missing ones with 'unknown'."""
    def clean(val):
        if val is None:
            return "unknown"
        s = str(val).strip()
        return s if s else "unknown"

    return {field: clean(data.get(field)) for field in REQUIRED_FIELDS}


def classify_image(image_path: str) -> dict:
    """Send image to GPT-4o-mini and return structured classification."""
    ext = os.path.splitext(image_path)[1].lower()
    media_type_map = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".png": "image/png", ".gif": "image/gif", ".webp": "image/webp"
    }
    media_type = media_type_map.get(ext, "image/jpeg")
    b64 = encode_image(image_path)

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=800,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": CLASSIFICATION_PROMPT},
                    {"type": "image_url",
                     "image_url": {"url": f"data:{media_type};base64,{b64}", "detail": "low"}}
                ]
            }
        ]
    )

    raw_text = response.choices[0].message.content
    parsed = extract_json(raw_text)
    return normalize_classification(parsed)
