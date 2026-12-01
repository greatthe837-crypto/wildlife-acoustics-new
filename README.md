# Wildlife Acoustics

A jungle-themed Flask website with an animated welcome lion and an audio-classification endpoint.

## Important accuracy note
The included AudioSet model classifies sound categories and may return broad labels (for example, animal, bird, or roar) rather than a guaranteed exact species. A model score is not a calibrated probability. Never present its output as certain identification.

## Run locally
1. Install Python 3.11.
2. In this folder, run `python -m venv .venv`.
3. Activate the environment:
   - Windows: `.venv\\Scripts\\activate`
   - macOS/Linux: `source .venv/bin/activate`
4. Run `pip install -r requirements.txt`.
5. Run `python app.py` and open `http://127.0.0.1:5000`.

The first analysis downloads the model and may take several minutes. It requires internet access and enough RAM/disk space.

## Deploy to Render
1. Upload this entire folder to a new GitHub repository.
2. In Render, choose New + → Blueprint and connect that repository.
3. Render reads `render.yaml` and creates the service.
4. Wait for the first build/model dependencies to finish. Open the service URL.

## Notes
- Free hosting may run out of memory or time during large model downloads/inference. A paid instance with adequate RAM may be required.
- Supported uploads: WAV, MP3, OGG, FLAC, M4A, WEBM, max 25 MB.
- Browser speech synthesis can be blocked by autoplay settings. The welcome text still appears, and the lion animation is local CSS.
