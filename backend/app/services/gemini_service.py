import json
import logging
import os
import re
from typing import List, Optional, Literal
from pydantic import BaseModel, Field, field_validator
from app.core.config import settings

logger = logging.getLogger("civicai.gemini")

ALLOWED_CATEGORIES = [
    "Water Supply",
    "Roads & Infrastructure",
    "Sanitation & Waste Management",
    "Electricity & Power",
    "Public Health & Safety",
    "Drainage & Sewage",
    "Street Lighting",
    "Parks & Environment"
]

CATEGORY_TO_DEPARTMENT = {
    "Water Supply": "Water Supply",
    "Roads & Infrastructure": "Roads & Infrastructure",
    "Sanitation & Waste Management": "Sanitation & Waste Management",
    "Electricity & Power": "Electricity & Power",
    "Public Health & Safety": "Public Health & Safety",
    "Drainage & Sewage": "Drainage & Sewage",
    "Street Lighting": "Street Lighting",
    "Parks & Environment": "Parks & Environment"
}

PRIORITY_SLA_MAP = {
    "CRITICAL": 12,
    "HIGH": 48,
    "MEDIUM": 72,
    "LOW": 168
}

DEMO_FALLBACK_TEXT = "The street lights near the central bus stand have not been working for the last two weeks. The area becomes very dark at night and people feel unsafe."

DEMO_FALLBACK_RESPONSE = {
    "category": "Street Lighting",
    "department": "Street Lighting",
    "priority": "HIGH",
    "severity": 8,
    "sentiment": "HIGHLY_NEGATIVE",
    "location": "Central Bus Stand",
    "summary": "Non-functional streetlights near Central Bus Stand creating severe safety hazards for commuters for 2 weeks.",
    "recommended_action": "Dispatch emergency electrical repair crew to inspect transformer lines, replace blown fixtures, and restore illumination.",
    "sla_hours": 48,
    "reasoning": [
        "Major public transit node (central bus stand) completely unlit for two weeks.",
        "High foot traffic area posing significant public safety and crime vulnerability at night.",
        "Immediate electrical inspection and ballast/bulb replacement required."
    ],
    "is_fallback": True
}


class AIAnalysisResult(BaseModel):
    category: str = Field(..., description="Predefined civic category")
    department: str = Field(..., description="Responsible municipal department")
    priority: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = Field(..., description="Urgency level")
    severity: int = Field(..., ge=1, le=10, description="Numeric severity score 1-10")
    sentiment: Literal["POSITIVE", "NEUTRAL", "NEGATIVE", "HIGHLY_NEGATIVE"] = Field(..., description="Citizen sentiment")
    location: Optional[str] = Field(None, description="Extracted or normalized location")
    summary: str = Field(..., min_length=5, description="Concise summary of the grievance")
    recommended_action: str = Field(..., min_length=5, description="Actionable resolution advice for officers")
    sla_hours: int = Field(..., ge=1, le=720, description="Target SLA resolution window in hours")
    reasoning: List[str] = Field(default_factory=list, description="Logical rationale points")
    is_fallback: bool = Field(default=False, description="Flag indicating if cached fallback was used")

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        # Match case-insensitively or find closest
        for cat in ALLOWED_CATEGORIES:
            if cat.lower() in v.lower() or v.lower() in cat.lower():
                return cat
        return "Sanitation & Waste Management"

    @field_validator("department")
    @classmethod
    def validate_department(cls, v: str, info) -> str:
        cat = info.data.get("category")
        if cat and cat in CATEGORY_TO_DEPARTMENT:
            return CATEGORY_TO_DEPARTMENT[cat]
        for dept in ALLOWED_CATEGORIES:
            if dept.lower() in v.lower():
                return dept
        return "Sanitation & Waste Management"


def is_demo_complaint(text: str) -> bool:
    """Check if the text is the rehearsed demo complaint."""
    norm_input = re.sub(r"[^\w\s]", "", text).lower().strip()
    norm_demo = re.sub(r"[^\w\s]", "", DEMO_FALLBACK_TEXT).lower().strip()
    return norm_input == norm_demo or ("street lights" in norm_input and "bus stand" in norm_input and "dark" in norm_input)


def analyze_complaint_with_gemini(complaint_text: str, location_hint: Optional[str] = None) -> AIAnalysisResult:
    """
    Analyzes raw complaint text using Gemini LLM with structured JSON output.
    Enforces strict Pydantic validation.
    Falls back to cached response ONLY for the rehearsed demo complaint if Gemini fails.
    """
    api_key = settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")
    is_placeholder_key = not api_key or api_key.startswith("your-")

    prompt = f"""You are the CivicAI Grievance Intelligence Engine for municipal governance.
Analyze the following citizen complaint and return ONLY a valid JSON object matching the schema below.

Allowed Categories and Departments (MUST use one of these exact names):
- Water Supply
- Roads & Infrastructure
- Sanitation & Waste Management
- Electricity & Power
- Public Health & Safety
- Drainage & Sewage
- Street Lighting
- Parks & Environment

Priority Levels: LOW, MEDIUM, HIGH, CRITICAL
Severity: Integer from 1 (minor cosmetic) to 10 (life-threatening emergency)
Sentiment: POSITIVE, NEUTRAL, NEGATIVE, HIGHLY_NEGATIVE
SLA Hours Defaults: CRITICAL -> 12, HIGH -> 48, MEDIUM -> 72, LOW -> 168

JSON Schema to output:
{{
  "category": "One of the allowed categories above",
  "department": "Same as the category name",
  "priority": "LOW | MEDIUM | HIGH | CRITICAL",
  "severity": 1-10,
  "sentiment": "POSITIVE | NEUTRAL | NEGATIVE | HIGHLY_NEGATIVE",
  "location": "Extracted location or ward (if mentioned in text or hint: '{location_hint or ''}')",
  "summary": "1-sentence executive summary of the real-world issue",
  "recommended_action": "Clear, actionable resolution step for municipal officers",
  "sla_hours": 24,
  "reasoning": [
    "Key rationale point 1",
    "Key rationale point 2",
    "Key rationale point 3"
  ]
}}

Citizen Complaint:
\"\"\"{complaint_text}\"\"\"
"""

    if is_placeholder_key:
        if is_demo_complaint(complaint_text):
            logger.warning("[FALLBACK ACTIVATED] Gemini API key not configured. Serving cached response for demo complaint.")
            print("\n[FALLBACK ACTIVATED] Gemini API key not configured. Serving verified demo fallback.\n")
            return AIAnalysisResult(**DEMO_FALLBACK_RESPONSE)
        else:
            raise ValueError("GEMINI_API_KEY is not configured in backend/.env. Cannot analyze complaint.")

    # Try live Gemini call
    raw_response_text = ""
    try:
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model="gemini-3.6-flash",
                contents=prompt,
                config={"response_mime_type": "application/json"}
            )
            raw_response_text = response.text or ""
        except Exception as e_sdk:
            logger.warning(f"google-genai (gemini-2.0-flash) failed: {e_sdk}. Trying legacy SDK...")
            try:
                import google.generativeai as genai_legacy
                genai_legacy.configure(api_key=api_key)
                model = genai_legacy.GenerativeModel("gemini-3.6-flash")
                response = model.generate_content(
                    prompt,
                    generation_config={"response_mime_type": "application/json"}
                )
                raw_response_text = response.text or ""
            except Exception as e_legacy:
                logger.warning(f"Legacy SDK (gemini-2.0-flash) also failed: {e_legacy}")
                raise e_sdk

        # Clean code block backticks if present
        clean_text = raw_response_text.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:]
        if clean_text.startswith("```"):
            clean_text = clean_text[3:]
        if clean_text.endswith("```"):
            clean_text = clean_text[:-3]
        clean_text = clean_text.strip()

        parsed_json = json.loads(clean_text)
        result = AIAnalysisResult(**parsed_json)
        return result

    except Exception as exc:
        logger.error(f"Live Gemini analysis failed: {exc}")
        print(f"\n[AI ERROR] Live Gemini call failed: {exc}")
        
        if is_demo_complaint(complaint_text):
            logger.warning("[FALLBACK ACTIVATED] Live Gemini failed on demo complaint. Serving cached fallback.")
            print("[FALLBACK ACTIVATED] Serving cached verified response for demo complaint.")
            return AIAnalysisResult(**DEMO_FALLBACK_RESPONSE)
        
        raise RuntimeError(f"AI analysis failed and no fallback available for this complaint: {exc}")
