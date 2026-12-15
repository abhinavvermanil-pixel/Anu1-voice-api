import os
import re
import asyncio
import tempfile
from flask import Flask, request, send_file, jsonify
import edge_tts

app = Flask(__name__)

# आवाज़ों की लिस्ट
VOICES = {
    "swara": "hi-IN-SwaraNeural",      # आपकी पुरानी फीमेल आवाज़ (Default)
    "neerja": "en-IN-NeerjaNeural",    # Hinglish के लिए
    "madhur": "hi-IN-MadhurNeural",    # सामान्य मेल आवाज़
    "scary": "hi-IN-MadhurNeural"      # डरावनी भारी मेल आवाज़
}

# आम Hinglish शब्दों को सही हिंदी उच्चारण देने के लिए मैपिंग
HINGLISH_TO_HINDI = {
    "kya": "क्या", "hai": "है", "hain": "हैं", "ho": "हो", "hoon": "हूँ",
    "main": "मैं", "tum": "तुम", "aap": "आप", "kaise": "कैसे", "kaisi": "कैसी",
    "kaun": "कौन", "kahan": "कहाँ", "kab": "कब", "kyun": "क्यों",
    "nahi": "नहीं", "haan": "हाँ", "achha": "अच्छा", "theek": "ठीक",
    "bhai": "भाई", "dost": "दोस्त", "dar": "डर", "bhoot": "भूत",
    "raat": "रात", "andhera": "अंधेरा", "mar": "मर", "zinda": "ज़िंदा",
    "sun": "सुन", "dekh": "देख", "bol": "बोल", "kar": "कर", "mat": "मत",
    "mera": "मेरा", "meri": "मेरी", "tera": "तेरा", "teri": "तेरी",
    "yahan": "यहाँ", "wahan": "वहाँ", "ab": "अब", "sab": "सब", "kuch": "कुछ"
}

def fix_hinglish_for_hindi(text):
    if re.search(r'[\u0900-\u097F]', text):
        return text
    
    words = text.split()
    converted = []
    for word in words:
        clean_word = re.sub(r'[^\w]', '', word).lower()
        if clean_word in HINGLISH_TO_HINDI:
            new_word = re.sub(re.escape(clean_word), HINGLISH_TO_HINDI[clean_word], word, flags=re.IGNORECASE)
            converted.append(new_word)
        else:
            converted.append(word)
    return " ".join(converted)

async def generate_audio(text, voice_key, output_path):
    voice_name = VOICES.get(voice_key, VOICES["swara"])
    
    # चेक करें कि क्या टेक्स्ट में हँसी जोड़नी है
    add_laugh = False
    if voice_key == "scary" and re.search(r'(\[laugh\]|haha+|हाहा+)', text, flags=re.IGNORECASE):
        add_laugh = True
        # टेक्स्ट से 'hahaha' या '[laugh]' हटा दें ताकि TTS उसे मुंह से न पढ़े
        text = re.sub(r'(\[laugh\]|haha+|हाहा+)[!\.\s]*', '', text, flags=re.IGNORECASE).strip()

    if voice_key in ["madhur", "scary"]:
        text = fix_hinglish_for_hindi(text)
    
    if voice_key == "scary":
        communicate = edge_tts.Communicate(text, voice_name, pitch="-35Hz", rate="-20%")
    else:
        communicate = edge_tts.Communicate(text, voice_name)
        
    await communicate.save(output_path)

    # अगर हँसी जोड़नी है और evil_laugh.mp3 मौजूद है, तो डायलॉग के आखिर में जोड़ दें
    laugh_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evil_laugh.mp3")
    if add_laugh and os.path.exists(laugh_path):
        with open(output_path, "ab") as main_audio, open(laugh_path, "rb") as laugh_audio:
            main_audio.write(laugh_audio.read())

@app.route("/")
def home():
    return jsonify({"status": "Anu Voice API is Live!"})

@app.route("/tts", methods=["GET", "POST"])
def tts():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        text = data.get("text")
        voice = data.get("voice", "swara").lower()
    else:
        text = request.args.get("text")
        voice = request.args.get("voice", "swara").lower()

    if not text:
        return jsonify({"error": "text is required"}), 400

    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    temp_file.close()

    try:
        asyncio.run(generate_audio(text, voice, temp_file.name))
        return send_file(temp_file.name, mimetype="audio/mpeg")
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
