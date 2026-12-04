# Optional private AI backend. Run this on a trusted server, not inside the APK.
# Install: pip install flask requests
# Set environment variable OPENAI_API_KEY before starting.
import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)
API_KEY = os.environ.get("OPENAI_API_KEY")
MODEL = os.environ.get("AI_MODEL", "gpt-4.1-mini")
API_URL = os.environ.get("AI_API_URL", "https://api.openai.com/v1/responses")

@app.post("/chat")
def chat():
    if not API_KEY:
        return jsonify(reply="The AI server is missing its API key."), 503
    message = (request.json or {}).get("message", "").strip()
    if not message:
        return jsonify(reply="Please send a message."), 400
    instructions = (
        "You are JARVIS, a calm, intelligent, polite personal assistant. "
        "Address the user as Sir. Be concise. Never claim to perform actions "
        "that you cannot actually perform. Ask before consequential actions."
    )
    try:
        r = requests.post(API_URL,
            headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
            json={"model": MODEL, "instructions": instructions, "input": message},
            timeout=40)
        r.raise_for_status()
        data = r.json()
        # Responses API output text extraction
        parts = []
        for item in data.get("output", []):
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    parts.append(content.get("text", ""))
        reply = "\n".join(parts).strip() or "I received an empty response."
        return jsonify(reply=reply)
    except Exception:
        app.logger.exception("AI request failed")
        return jsonify(reply="The online AI service encountered an error."), 502

if __name__ == "__main__":
    # For local testing only. Use HTTPS and a production WSGI server when deployed.
    app.run(host="0.0.0.0", port=5000, debug=False)
