import os
import tempfile
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024
ALLOWED_EXTENSIONS = {"wav", "mp3", "ogg", "flac", "m4a", "webm"}

_classifier = None
_model_error = None

def get_classifier():
    global _classifier, _model_error
    if _classifier is not None:
        return _classifier
    if _model_error:
        raise RuntimeError(_model_error)
    try:
        from transformers import pipeline
        _classifier = pipeline(
            task="audio-classification",
            model=os.getenv("AUDIO_MODEL", "MIT/ast-finetuned-audioset-10-10-0.4593"),
            device=-1
        )
        return _classifier
    except Exception as exc:
        _model_error = f"Could not load the audio model: {exc}"
        raise RuntimeError(_model_error)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/health")
def health():
    return jsonify({"status": "ok", "model": "lazy-loaded" if _classifier is None else "loaded"})

@app.route("/api/identify", methods=["POST"])
def identify():
    if "audio" not in request.files:
        return jsonify({"error": "Choose an audio file first."}), 400
    audio = request.files["audio"]
    if not audio.filename:
        return jsonify({"error": "Choose an audio file first."}), 400
    ext = audio.filename.rsplit(".", 1)[-1].lower() if "." in audio.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({"error": "Unsupported format. Use WAV, MP3, OGG, FLAC, M4A, or WEBM."}), 400

    path = None
    try:
        suffix = "." + ext
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            path = tmp.name
            audio.save(path)

        classifier = get_classifier()
        results = classifier(path, top_k=5)
        cleaned = []
        for item in results:
            label = str(item.get("label", "Unknown")).replace("_", " ").strip()
            cleaned.append({
                "label": label,
                "score": round(float(item.get("score", 0)) * 100, 1)
            })

        best = cleaned[0] if cleaned else {"label": "Unclear sound", "score": 0}
        return jsonify({
            "prediction": best,
            "matches": cleaned,
            "note": "These are AI predictions, not a guaranteed exact species identification. Background noise, distance, and recording quality can affect results."
        })
    except RuntimeError as exc:
        return jsonify({"error": str(exc), "hint": "Check the Render logs and model download status."}), 503
    except Exception as exc:
        return jsonify({
            "error": "The audio could not be analyzed. Try a clear 5–20 second recording in WAV or MP3 format.",
            "detail": str(exc)[:300]
        }), 500
    finally:
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass

@app.errorhandler(413)
def too_large(_):
    return jsonify({"error": "File is too large. Maximum upload size is 25 MB."}), 413

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
