
import os
import tempfile
import logging

from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from werkzeug.exceptions import HTTPException

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    "wav", "mp3", "ogg", "flac", "m4a", "webm"
}

logging.basicConfig(level=logging.INFO)

_classifier = None
_model_error = None


def json_error(message, status=400, **extra):
    """Return a consistent JSON error response."""
    return jsonify({
        "success": False,
        "error": message,
        **extra
    }), status


def get_classifier():
    global _classifier, _model_error

    if _classifier is not None:
        return _classifier

    if _model_error:
        raise RuntimeError(_model_error)

    try:
        from transformers import pipeline

        model_name = os.getenv(
            "AUDIO_MODEL",
            "MIT/ast-finetuned-audioset-10-10-0.4593"
        )

        logging.info("Loading audio model: %s", model_name)

        _classifier = pipeline(
            task="audio-classification",
            model=model_name,
            device=-1
        )

        logging.info("Audio model loaded successfully")

        return _classifier

    except Exception:
        logging.exception("Failed to load audio model")

        _model_error = (
            "The audio model could not be loaded. "
            "Check the Render logs and model configuration."
        )

        raise RuntimeError(_model_error)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({
        "success": True,
        "status": "ok",
        "model": (
            "loaded" if _classifier is not None
            else "not_loaded"
        ),
        "model_error": _model_error
    })


@app.route("/api/identify", methods=["POST"])
def identify():

    if "audio" not in request.files:
        return json_error(
            "Choose an audio file first.",
            400
        )

    audio = request.files["audio"]

    if not audio.filename:
        return json_error(
            "Choose an audio file first.",
            400
        )

    filename = secure_filename(audio.filename)

    if not filename or "." not in filename:
        return json_error(
            "Invalid audio filename.",
            400
        )

    ext = filename.rsplit(".", 1)[-1].lower()

    if ext not in ALLOWED_EXTENSIONS:
        return json_error(
            "Unsupported format. Use WAV, MP3, OGG, FLAC, M4A, or WEBM.",
            400
        )

    path = None

    try:
        # Save the uploaded audio temporarily.
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix="." + ext
        ) as tmp:

            path = tmp.name
            audio.save(path)

        if os.path.getsize(path) == 0:
            return json_error(
                "The uploaded audio file is empty.",
                400
            )

        # Load the model only when the first analysis is requested.
        classifier = get_classifier()

        # Run audio classification.
        results = classifier(path, top_k=5)

        # Normalize the model output.
        if isinstance(results, dict):
            results = [results]

        if not isinstance(results, list):
            raise RuntimeError(
                "The audio model returned an unexpected result."
            )

        cleaned = []

        for item in results:
            if not isinstance(item, dict):
                continue

            label = str(
                item.get("label", "Unknown")
            ).replace("_", " ").strip()

            try:
                score = float(item.get("score", 0))
            except (TypeError, ValueError):
                score = 0.0

            cleaned.append({
                "label": label or "Unknown",
                "score": round(score * 100, 1)
            })

        # Sort from highest confidence to lowest.
        cleaned.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        if not cleaned:
            return json_error(
                "No recognizable sound was found.",
                422
            )

        return jsonify({
            "success": True,
            "prediction": cleaned[0],
            "matches": cleaned,
            "note": (
                "These are AI predictions, not guaranteed "
                "exact species identifications. Background "
                "noise, distance, and recording quality can "
                "affect results."
            )
        }), 200

    except RuntimeError as exc:
        logging.exception("Audio model error")

        return json_error(
            str(exc),
            503,
            hint="Check the Render logs for model-loading errors."
        )

    except Exception:
        logging.exception("Audio analysis failed")

        return json_error(
            "The audio could not be analyzed. "
            "Try a clear 5–20 second recording in WAV or MP3 format.",
            500
        )

    finally:
        # Remove the temporary audio file.
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                logging.warning(
                    "Could not remove temporary audio file."
                )


@app.errorhandler(413)
def file_too_large(_):
    return json_error(
        "File is too large. Maximum upload size is 25 MB.",
        413
    )


@app.errorhandler(404)
def not_found(_):
    return json_error(
        "The requested endpoint was not found.",
        404
    )


@app.errorhandler(405)
def method_not_allowed(_):
    return json_error(
        "This request method is not supported.",
        405
    )


@app.errorhandler(Exception)
def handle_unexpected_error(exc):

    if isinstance(exc, HTTPException):
        return json_error(
            exc.description,
            exc.code or 500
        )

    logging.exception("Unexpected server error")

    return json_error(
        "An unexpected server error occurred. Please try again.",
        500
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))

    app.run(
        host="0.0.0.0",
        port=port
    )
