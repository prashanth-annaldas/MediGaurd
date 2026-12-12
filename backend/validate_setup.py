import os
import httpx
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GROQ_API_KEY") or os.getenv("GEMINI_API_KEY")
model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

print("VAL_START")
print(f"KEY_ENV: {'SET' if api_key else 'NONE'}")
if api_key:
    try:
        res = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [{"role": "user", "content": "ping"}],
                "max_tokens": 1,
            },
            timeout=15.0,
        )
        if res.status_code == 200:
            print(f"SUCCESS: {model}")
        else:
            print(f"FAIL: {model} - {res.status_code} {res.text}")
    except Exception as e:
        print(f"FAIL: {model} - {e}")
else:
    print("NO_KEY")
print("VAL_END")
