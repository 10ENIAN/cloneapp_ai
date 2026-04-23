# VoiceForge — AI Voice Cloning Web App

> Clone any voice in seconds. Upload a 10–30-second sample, type your text, and hear it spoken back in the cloned voice — all on CPU, all free.

---

## 🏗️ Architecture

```
Browser (HTML/JS)
    │
    ├─ POST /upload       ──► Flask saves voice sample to /static/uploads/
    ├─ POST /synthesize   ──► Flask calls Coqui TTS (YourTTS) → .wav saved to /static/outputs/
    └─ GET  /static/…     ──► Flask serves audio files
```

**Components:**
- **Frontend**: Plain HTML + CSS + JavaScript — no framework, no build step.
- **Backend**: Python Flask — lightweight API server.
- **AI Engine**: Coqui TTS `your_tts` model — multilingual, speaker-adaptive, CPU-friendly.

---

## ⚡ Quick Start (Local)

### 1. Prerequisites
- Python **3.10.x** (not 3.11+)
- Git

### 2. Clone & set up

```bash
git clone <repo-url>
cd voice-clone-app

# Create virtual environment
python3.10 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

> **Note:** Coqui TTS will download the `your_tts` model (~500 MB) on first run.  
> This happens automatically and is cached in `~/.local/share/tts/`.

### 3. Run the app

```bash
python app.py
```

Open **http://localhost:5000** in your browser.

---

## 🎙️ How Voice Cloning Works

`YourTTS` is a *zero-shot* multi-speaker TTS model. It does not need hours of training data:

1. **Speaker embedding** — the model encodes your voice sample into a compact vector that captures timbre, pitch, and speaking style.
2. **Text encoding** — the text is converted to phoneme sequences.
3. **Waveform synthesis** — a neural vocoder generates audio conditioned on both the speaker embedding and the phonemes, producing speech that matches the cloned voice.

---

## 📁 Project Structure

```
voice-clone-app/
├── app.py                  # Flask backend + TTS logic
├── requirements.txt        # Python dependencies
├── templates/
│   └── index.html          # Single-page frontend
├── static/
│   ├── uploads/            # Uploaded voice samples
│   └── outputs/            # Generated audio files
└── README.md
```

---

## ⚠️ Limitations

| Limitation | Detail |
|---|---|
| **CPU speed** | Generation takes 10–60 s on CPU depending on text length |
| **Voice quality** | Zero-shot cloning; best results with clear, 15–30 s, noise-free samples |
| **Language** | English works best; multilingual support is partial |
| **Memory** | Model loads ~1–2 GB RAM on first use |
| **No GPU** | GPU would be 5–10× faster but is not required |

---

## ☁️ Free Deployment

### Backend → [Render](https://render.com)

1. Push this repo to GitHub.
2. Create a new **Web Service** on Render.
3. Set:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python app.py`
   - **Environment**: Python 3.10
4. Add environment variable `PORT=10000` (Render sets this automatically).
5. Deploy. Note the public URL, e.g. `https://voiceforge.onrender.com`.

> ⚠️ Free tier sleeps after 15 min of inactivity. First request after sleep takes 30–60 s.

### Frontend → [Netlify](https://netlify.com) (optional static hosting)

If you want to host the frontend separately:

1. Change all fetch URLs in `index.html` from `/upload` → `https://voiceforge.onrender.com/upload` and `/synthesize` → `https://voiceforge.onrender.com/synthesize`.
2. Add CORS support to `app.py`:
   ```python
   from flask_cors import CORS
   CORS(app)
   ```
   Add `flask-cors` to `requirements.txt`.
3. Deploy the `templates/` folder (renamed to `public/`) to Netlify via drag-and-drop.

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: TTS` | Run `pip install TTS==0.22.0` inside the venv |
| Model download hangs | Check internet connection; model is ~500 MB |
| `OSError: cannot load audio` | Ensure voice file is a valid WAV/MP3, not corrupt |
| Flask port in use | Change port: `python app.py` sets port 5000; edit `app.py` if needed |
| Very slow generation | Normal on CPU. Use shorter text (under 200 chars) for testing |
