const form = document.getElementById("uploadForm");
const input = document.getElementById("audioFile");
const dropzone = document.getElementById("dropzone");
const fileRow = document.getElementById("fileRow");
const fileName = document.getElementById("fileName");
const preview = document.getElementById("audioPreview");
const button = document.getElementById("analyzeButton");
const statusBox = document.getElementById("status");
const results = document.getElementById("results");
let objectUrl = null;

function setFile(file) {
  if (!file) return;
  if (objectUrl) URL.revokeObjectURL(objectUrl);
  objectUrl = URL.createObjectURL(file);
  fileName.textContent = `${file.name} · ${(file.size / 1024 / 1024).toFixed(2)} MB`;
  fileRow.hidden = false;
  preview.src = objectUrl;
  preview.hidden = false;
  results.hidden = true;
  statusBox.textContent = "";
  statusBox.className = "status";
}
input.addEventListener("change", () => setFile(input.files[0]));
document.getElementById("clearFile").addEventListener("click", () => {
  input.value = "";
  fileRow.hidden = true;
  preview.hidden = true;
  preview.removeAttribute("src");
  if (objectUrl) URL.revokeObjectURL(objectUrl);
  objectUrl = null;
});
["dragenter", "dragover"].forEach(evt => dropzone.addEventListener(evt, e => {
  e.preventDefault(); dropzone.classList.add("dragging");
}));
["dragleave", "drop"].forEach(evt => dropzone.addEventListener(evt, e => {
  e.preventDefault(); dropzone.classList.remove("dragging");
}));
dropzone.addEventListener("drop", e => {
  const file = e.dataTransfer.files[0];
  if (!file) return;
  const transfer = new DataTransfer();
  transfer.items.add(file);
  input.files = transfer.files;
  setFile(file);
});

form.addEventListener("submit", async e => {
  e.preventDefault();
  const file = input.files[0];
  if (!file) {
    statusBox.textContent = "Choose an audio recording first.";
    statusBox.className = "status error";
    return;
  }
  const data = new FormData();
  data.append("audio", file);
  button.disabled = true;
  button.textContent = "Listening to the recording…";
  statusBox.textContent = "Analyzing audio. The first request may take longer while the AI model loads.";
  statusBox.className = "status";
  results.hidden = true;
  try {
    const response = await fetch("/api/identify", { method: "POST", body: data });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Analysis failed.");
    document.getElementById("prediction").textContent = payload.prediction.label;
    document.getElementById("confidence").textContent = `${payload.prediction.score}% model score`;
    document.getElementById("resultNote").textContent = "This is the model's strongest matching sound label.";
    const matches = document.getElementById("matches");
    matches.replaceChildren();
    (payload.matches || []).slice(1).forEach(item => {
      const row = document.createElement("div");
      row.className = "match";
      const name = document.createElement("span");
      name.textContent = item.label;
      const score = document.createElement("span");
      score.textContent = `${item.score}%`;
      row.append(name, score);
      matches.append(row);
    });
    document.getElementById("disclaimer").textContent = payload.note || "AI predictions may be incorrect.";
    results.hidden = false;
    statusBox.textContent = "Analysis complete.";
  } catch (err) {
    statusBox.textContent = err.message || "Something went wrong. Please try another recording.";
    statusBox.className = "status error";
  } finally {
    button.disabled = false;
    button.innerHTML = 'Analyze recording <span>→</span>';
  }
});

// Lion welcome: speech is attempted only after the page loads; browser policies may block autoplay.
// The text remains visible if voice playback is unavailable.
window.addEventListener("load", () => {
  const speech = document.getElementById("speech");
  const lion = document.getElementById("lion");
  const mouth = document.getElementById("lionMouth");
  setTimeout(() => {
    speech.classList.add("show");
    if ("speechSynthesis" in window) {
      const utterance = new SpeechSynthesisUtterance("WELCOME TO THE WILDLIFE OF THE JUNGLE");
      utterance.rate = 0.88;
      utterance.pitch = 0.72;
      utterance.onstart = () => mouth.classList.add("talking");
      utterance.onend = () => mouth.classList.remove("talking");
      utterance.onerror = () => mouth.classList.remove("talking");
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(utterance);
    }
    setTimeout(() => {
      speech.classList.remove("show");
      lion.classList.add("leaving");
      lion.style.animation = "lionFloat 4s ease-in-out infinite, lionExit .8s ease-in forwards";
      setTimeout(() => {
        lion.style.opacity = "0";
        speech.style.display = "none";
      }, 800);
    }, 4500);
  }, 700);
});
