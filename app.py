import json
import urllib.request
from flask import Flask, request, jsonify

app = Flask(__name__)

import os
API_KEY = os.environ.get("GEMINI_API_KEY")

def ask_gemini(prompt):
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": API_KEY
    }
    data = {
        "model": "gemini-4-hydrogen",
        "input": f"Answer briefly in 1 or 2 sentences for a voice assistant: {prompt}"
    }
    req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), headers=headers, method='POST')
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode('utf-8'))
            # Response extraction for interactions API
            if "output" in result:
                return result["output"]
            elif "outputs" in result and len(result["outputs"]) > 0:
                return result["outputs"][0].get("text", str(result["outputs"][0]))
            elif "candidates" in result:
                return result["candidates"][0]["content"]["parts"][0]["text"]
            else:
                return str(result)[:120]
    except Exception as e:
        print("GEMINI ERROR:", str(e))
        return f"Gemini error: {str(e)[:120]}"
        return f"Gemini error: {str(e)[:120]}"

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

@app.route("/", methods=["GET"])
def home():
    return "Alexa Gemini Helper is running!"

@app.route("/alexa", methods=["POST"])
def alexa_webhook():
    body = request.get_json()
    req_type = body.get("request", {}).get("type")

    if req_type == "LaunchRequest":
        return build_alexa_response("Gemini helper is ready. What would you like to ask?")
    
    elif req_type == "IntentRequest":
        intent = body.get("request", {}).get("intent", {})
        intent_name = intent.get("name")

        if intent_name == "GeminiIntent":
            slots = intent.get("slots", {})
            query = slots.get("query", {}).get("value")
            if query:
                answer = ask_gemini(query)
                return build_alexa_response(answer, end_session=False)
            return build_alexa_response("I didn't catch your question. Please ask again.")

        elif intent_name == "AMAZON.HelpIntent":
            return build_alexa_response("You can ask me any question by saying ask followed by your question.")

        elif intent_name in ["AMAZON.StopIntent", "AMAZON.CancelIntent"]:
            return build_alexa_response("Goodbye!", end_session=True)

    return build_alexa_response("Okay.", end_session=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
