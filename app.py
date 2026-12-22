import json
import os
import urllib.error
import urllib.request
from flask import Flask, request, jsonify

app = Flask(__name__)

API_KEY = os.environ.get("GEMINI_API_KEY")


def ask_gemini(prompt):
    if not API_KEY:
        return "Gemini API key is missing in Render environment variables."

    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": API_KEY
    }
    data = {
        "model": "gemini-2.5-flash",
        "input": f"Answer briefly in 1 or 2 sentences for a voice assistant: {prompt}"
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers=headers,
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=7) as response:
            result = json.loads(response.read().decode("utf-8"))
            if "output" in result:
                return result["output"]
            elif "outputs" in result and len(result["outputs"]) > 0:
                return result["outputs"][0].get("text", str(result["outputs"][0]))
            elif "candidates" in result:
                return result["candidates"][0]["content"]["parts"][0]["text"]
            else:
                return str(result)[:120]
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        print("GEMINI HTTP ERROR:", e.code, err_body)
        return f"Gemini {e.code}: {err_body[:100]}"
    except Exception as e:
        print("GEMINI ERROR:", str(e))
        return f"Gemini error: {str(e)[:100]}"


def build_alexa_response(text, end_session=False):
    return jsonify({
        "version": "1.0",
        "response": {
            "outputSpeech": {
                "type": "PlainText",
                "text": text
            },
            "shouldEndSession": end_session
        }
    })


@app.route("/", methods=["GET", "HEAD"])
def home():
    return "Alexa Gemini Helper is running!", 200


@app.route("/alexa", methods=["POST"])
def alexa_endpoint():
    data = request.get_json(silent=True) or {}
    req = data.get("request", {})
    req_type = req.get("type")

    if req_type == "LaunchRequest":
        return build_alexa_response("Gemini helper is ready. What would you like to ask?", end_session=False)

    elif req_type == "IntentRequest":
        intent = req.get("intent", {})
        intent_name = intent.get("name")

        if intent_name == "GeminiIntent":
            slots = intent.get("slots", {})
            query = slots.get("query", {}).get("value")
            if not query:
                return build_alexa_response("I didn't catch your question. Please ask again.", end_session=False)
            answer = ask_gemini(query)
            return build_alexa_response(answer, end_session=False)

        elif intent_name == "AMAZON.HelpIntent":
            return build_alexa_response("You can ask me anything by saying, ask, followed by your question.", end_session=False)

        elif intent_name in ("AMAZON.CancelIntent", "AMAZON.StopIntent"):
            return build_alexa_response("Goodbye!", end_session=True)

        else:
            return build_alexa_response("Okay.", end_session=True)

    elif req_type == "SessionEndedRequest":
        return build_alexa_response("", end_session=True)

    return build_alexa_response("Okay.", end_session=True)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
