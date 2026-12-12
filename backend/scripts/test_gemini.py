import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load .env from backend directory
backend_dir = Path(__file__).resolve().parent.parent
env_path = backend_dir / ".env"
load_dotenv(dotenv_path=env_path)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key or api_key == "your-gemini-api-key-here":
    print("=" * 60)
    print("ERROR: GEMINI_API_KEY is not set or is still the placeholder value.")
    print(f"Please update your API key in: {env_path}")
    print("=" * 60)
    sys.exit(1)

print(f"Loaded GEMINI_API_KEY (first 6 chars): {api_key[:6]}... (Length: {len(api_key)})")
print("Testing Gemini API call...")

# Try using the official google-genai SDK first, fall back to google-generativeai
try:
    from google import genai
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents="Respond with 'CivicAI AI Pipeline Active' if you receive this message.",
    )
    print("\n--- Raw Gemini Response ---")
    print(response.text)
    print("---------------------------\n")
    print("SUCCESS: Gemini API is fully operational!")
except Exception as e1:
    print(f"google-genai attempt encountered: {e1}")
    print("Attempting with google-generativeai package...")
    try:
        import google.generativeai as genai_legacy
        genai_legacy.configure(api_key=api_key)
        model = genai_legacy.GenerativeModel("gemini-3.6-flash")
        response = model.generate_content("Respond with 'CivicAI AI Pipeline Active' if you receive this message.")
        print("\n--- Raw Gemini Response (google-generativeai) ---")
        print(response.text)
        print("---------------------------\n")
        print("SUCCESS: Gemini API is fully operational!")
    except Exception as e2:
        print(f"\nFAILURE: Both SDK attempts failed.\nError 1: {e1}\nError 2: {e2}")
        sys.exit(1)
