import os
import uuid
import logging
from pathlib import Path
from flask import Flask, request, jsonify, render_template, send_from_directory
from werkzeug.utils import secure_filename

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ── Flask app ─────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32 MB max upload

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent
UPLOAD_DIR  = BASE_DIR / "static" / "uploads"
OUTPUT_DIR  = BASE_DIR / "static" / "outputs"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {"wav", "mp3", "ogg", "flac"}

# ── Load TTS model once (global) ──────────────────────────────────────────────
tts_model = None

def load_tts():
    global tts_model
    if tts_model is not None:
        return tts_model
    try:
        from TTS.api import TTS
        logger.info("Loading YourTTS model — this may take a minute on first run …")
        tts_model = TTS(
            model_name="tts_models/multilingual/multi-dataset/your_tts",
            progress_bar=False,
            gpu=False,
        )
        logger.info("TTS model loaded successfully.")
    except Exception as exc:
        logger.error("Failed to load TTS model: %s", exc)
        raise
    return tts_model


# ── Helpers ───────────────────────────────────────────────────────────────────
def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload_voice():
    """Accept a voice sample, save it, and return its server path."""
    if "voice" not in request.files:
        return jsonify({"error": "No file part in request."}), 400

    file = request.files["voice"]
    if file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": f"Unsupported file type. Allowed: {ALLOWED_EXTENSIONS}"}), 400

    try:
        ext      = file.filename.rsplit(".", 1)[1].lower()
        uid      = uuid.uuid4().hex[:10]
        filename = f"voice_{uid}.{ext}"
        save_path = UPLOAD_DIR / filename
        file.save(str(save_path))
        logger.info("Voice sample saved: %s", save_path)
        return jsonify({"voice_path": str(save_path), "filename": filename}), 200
    except Exception as exc:
        logger.error("Upload error: %s", exc)
        return jsonify({"error": f"Upload failed: {str(exc)}"}), 500


@app.route("/synthesize", methods=["POST"])
def synthesize():
    """Clone voice and synthesise speech from text."""
    data = request.get_json(silent=True) or {}

    text       = data.get("text", "").strip()
    voice_path = data.get("voice_path", "").strip()

    if not text:
        return jsonify({"error": "Text is required."}), 400
    if not voice_path:
        return jsonify({"error": "voice_path is required."}), 400
    if len(text) > 1000:
        return jsonify({"error": "Text is too long (max 1 000 characters)."}), 400

    voice_file = Path(voice_path)
    if not voice_file.exists():
        return jsonify({"error": "Voice sample file not found on server."}), 404

    try:
        tts = load_tts()
    except Exception as exc:
        return jsonify({"error": f"TTS model could not be loaded: {str(exc)}"}), 500

    try:
        output_name = f"output_{uuid.uuid4().hex[:10]}.wav"
        output_path = OUTPUT_DIR / output_name

        logger.info("Synthesising: '%s…' with speaker %s", text[:40], voice_file.name)

        tts.tts_to_file(
            text=text,
            speaker_wav=str(voice_file),
            language="en",
            file_path=str(output_path),
        )

        logger.info("Synthesis complete: %s", output_path)
        return jsonify({
            "output_path": str(output_path),
            "audio_url":   f"/static/outputs/{output_name}",
            "filename":    output_name,
        }), 200

    except Exception as exc:
        logger.error("Synthesis error: %s", exc)
        return jsonify({"error": f"Synthesis failed: {str(exc)}"}), 500


@app.route("/static/uploads/<path:filename>")
def serve_upload(filename):
    return send_from_directory(UPLOAD_DIR, filename)


@app.route("/static/outputs/<path:filename>")
def serve_output(filename):
    return send_from_directory(OUTPUT_DIR, filename)


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Pre-load model at startup so the first request is fast
    try:
        load_tts()
    except Exception as e:
        logger.warning("Pre-load failed (%s). Model will load on first request.", e)

    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
