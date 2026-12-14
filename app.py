import asyncio
import io
import os
from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
import edge_tts

app = Flask(__name__)
CORS(app)

DEFAULT_VOICE = "hi-IN-SwaraNeural"

async def text_to_mp3(text, voice, rate="+0%", pitch="+0Hz"):
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    audio_bytes = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes.write(chunk["data"])
    audio_bytes.seek(0)
    return audio_bytes

@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "Anu Voice API is Live!"})

@app.route("/tts", methods=["GET", "POST"])
def tts():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        text = data.get("text", "").strip()
        voice = data.get("voice", DEFAULT_VOICE)
        rate = data.get("rate", "+0%")
        pitch = data.get("pitch", "+0Hz")
    else:
        text = request.args.get("text", "").strip()
        voice = request.args.get("voice", DEFAULT_VOICE)
        rate = request.args.get("rate", "+0%")
        pitch = request.args.get("pitch", "+0Hz")

    if not text:
        return jsonify({"error": "text is required"}), 400

    audio_bytes = asyncio.run(text_to_mp3(text, voice, rate, pitch))
    return send_file(audio_bytes, mimetype="audio/mpeg", download_name="voice.mp3")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
