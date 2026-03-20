const audioInput = document.getElementById("audio");
const fileLabel = document.getElementById("fileLabel");
const fileInfo = document.getElementById("fileInfo");
const fileDetails = document.getElementById("fileDetails");
const removeFileBtn = document.getElementById("removeFile");
const submitBtn = document.getElementById("submitBtn");
const btnText = document.getElementById("btnText");
const loadingSpinner = document.getElementById("loadingSpinner");
const resultDiv = document.getElementById("result");

// Recording variables
const recordButton = document.getElementById("recordButton");
const recordIcon = document.getElementById("recordIcon");
const recordText = document.getElementById("recordText");
const recordingStatus = document.getElementById("recordingStatus");
const audioPreview = document.getElementById("audioPreview");
const recordedAudio = document.getElementById("recordedAudio");
const clearRecording = document.getElementById("clearRecording");
let mediaRecorder;
let audioChunks = [];
const API_HOST = window.API_HOST;

// Recording functionality
recordButton.addEventListener("click", toggleRecording);
clearRecording.addEventListener("click", clearRecordedAudio);

function toggleRecording() {
  if (mediaRecorder && mediaRecorder.state === "recording") {
    stopRecording();
  } else {
    startRecording();
  }
}

async function startRecording() {
  try {
    // When starting recording, clear file input and disable it
    audioInput.value = "";
    fileInfo.classList.remove("show");
    fileLabel.style.display = "block";
    audioInput.disabled = true;

    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    mediaRecorder = new MediaRecorder(stream);
    mediaRecorder.ondataavailable = (event) => {
      audioChunks.push(event.data);
    };
    mediaRecorder.onstop = () => {
      const audioBlob = new Blob(audioChunks, { type: "audio/wav" });
      recordedAudio.src = URL.createObjectURL(audioBlob);
      audioPreview.style.display = "block";
      recordingStatus.style.display = "none";
      recordIcon.textContent = "●";
      recordText.textContent = "Start Talking";
      // Also, clear the file input if any
      audioInput.value = "";
      fileInfo.classList.remove("show");
      fileLabel.style.display = "block";
      // Automatically submit the recorded audio
      document.getElementById("audioForm").requestSubmit();
    };
    audioChunks = [];
    mediaRecorder.start();
    recordIcon.textContent = "■";
    recordText.textContent = "Stop";
    recordingStatus.style.display = "block";
  } catch (err) {
    console.error("Error accessing the microphone", err);
    showResult("Error accessing microphone: " + err.message, "error");
  }
}

function stopRecording() {
  if (mediaRecorder && mediaRecorder.state === "recording") {
    mediaRecorder.stop();
    // Stop all tracks in the stream to release the microphone
    mediaRecorder.stream.getTracks().forEach((track) => track.stop());
  }
}

function clearRecordedAudio() {
  recordedAudio.src = "";
  audioPreview.style.display = "none";
  audioChunks = [];
  if (mediaRecorder && mediaRecorder.state === "recording") {
    stopRecording();
  }
  // Enable the file input when clearing the recording
  audioInput.disabled = false;
}

["dragenter", "dragover", "dragleave", "drop"].forEach((eventName) => {
  fileLabel.addEventListener(eventName, preventDefaults, false);
});

function preventDefaults(e) {
  e.preventDefault();
  e.stopPropagation();
}

["dragenter", "dragover"].forEach((eventName) => {
  fileLabel.addEventListener(
    eventName,
    () => fileLabel.classList.add("dragover"),
    false
  );
});

["dragleave", "drop"].forEach((eventName) => {
  fileLabel.addEventListener(
    eventName,
    () => fileLabel.classList.remove("dragover"),
    false
  );
});

fileLabel.addEventListener("drop", handleDrop, false);

function handleDrop(e) {
  const dt = e.dataTransfer;
  const files = dt.files;
  if (files.length > 0) {
    audioInput.files = files;
    handleFileSelect();
  }
}

audioInput.addEventListener("change", handleFileSelect);

function handleFileSelect() {
  const file = audioInput.files[0];
  if (file) {
    // If a file is selected, clear the recording
    clearRecordedAudio();
    recordedAudio.src = "";
    audioPreview.style.display = "none";
    // Disable the record button
    recordButton.disabled = true;
    const fileName = file.name;
    const fileSize = (file.size / (1024 * 1024)).toFixed(2);
    fileDetails.innerHTML = `<strong>${fileName}</strong><br><span style="opacity: 0.7;">Size: ${fileSize} MB</span>`;
    fileInfo.classList.add("show");
    fileLabel.style.display = "none";
  } else {
    // If no file, enable the record button
    recordButton.disabled = false;
  }
}

removeFileBtn.addEventListener("click", () => {
  audioInput.value = "";
  fileInfo.classList.remove("show");
  fileLabel.style.display = "block";
  resultDiv.classList.remove("show");
  // Enable the record button when removing the file
  recordButton.disabled = false;
});

document
  .getElementById("audioForm")
  .addEventListener("submit", async function (e) {
    e.preventDefault();

    // Check if we have either a file or a recording
    const hasFile = audioInput.files.length > 0;
    const hasRecording = audioChunks.length > 0 && recordedAudio.src;

    if (!hasFile && !hasRecording) {
      showResult("Please select an audio file or record a command.", "error");
      return;
    }

    submitBtn.disabled = true;
    loadingSpinner.style.display = "inline-block";
    btnText.textContent = "Processing Command...";
    resultDiv.classList.remove("show");

    const formData = new FormData();

    if (hasRecording) {
      // Create a file from the recorded audio
      const audioBlob = new Blob(audioChunks, { type: "audio/wav" });
      const fileName = `recording-${Date.now()}.wav`;
      formData.append("audio", audioBlob, fileName);
    } else {
      formData.append("audio", audioInput.files[0]);
    }

    try {
      const response = await fetch(`${API_HOST}/audio`, {
        method: "POST",
        body: formData,
      });

      const contentType = response.headers.get("content-type");
      let data;
      let errorMsg = null;
      if (contentType && contentType.includes("application/json")) {
        try {
          data = await response.json();
          // If there is an error in the JSON, extract it
          if (data && typeof data === "object" && data.error) {
            errorMsg = data.error;
          }
        } catch (e) {
          data = await response.text();
          errorMsg = "Invalid JSON response: " + data;
        }
      } else {
        data = await response.text();
      }

      const statusCode = response.status;
      const isError = !response.ok || errorMsg;
      showResult(
        errorMsg ? errorMsg : data,
        isError ? "error" : "success",
        statusCode
      );
    } catch (err) {
      showResult(`Error connecting to Spot server: ${err.message}`, "error");
    } finally {
      submitBtn.disabled = false;
      loadingSpinner.style.display = "none";
      btnText.textContent = "Send Command to Spot";
    }
  });

function showResult(data, type, statusCode = null) {
  const isSuccess = type === "success";
  const statusBadge = statusCode
    ? `<span class="status-badge ${
        isSuccess ? "status-200" : "status-error"
      }">${statusCode}</span>`
    : "";

  const icon = isSuccess ? "✅" : "❌";
  const title = isSuccess ? "Commands Executed Successfully" : "Command Failed";

  let content;
  if (typeof data === "object") {
    if (data.status && data.commands && data.server_response) {
      // Handle multiple commands display
      const commandsList = data.commands.map((cmd, index) => 
        `<div style="background: #e8f5e8; padding: 8px; border-radius: 5px; margin: 5px 0; border-left: 4px solid #4CAF50;">
          <strong>${index + 1}. ${cmd}</strong>
        </div>`
      ).join('');
      
      content = `
            <div style="margin-bottom: 15px;">
              <strong>Detected Commands (${data.commands.length}):</strong>
              ${commandsList}
            </div>
            <div style="margin-bottom: 15px;">
              <strong>Spot Server Response:</strong>
              <div style="background: #f0f8ff; padding: 10px; border-radius: 5px; margin: 5px 0;">
                ${data.server_response}
              </div>
            </div>
            <details style="margin-top: 10px;">
              <summary style="cursor: pointer; font-weight: bold;">Full Response Data</summary>
              <pre style="margin-top: 10px;">${JSON.stringify(
                data,
                null,
                2
              )}</pre>
            </details>
          `;
    } else {
      content = `<pre>${JSON.stringify(data, null, 2)}</pre>`;
    }
  } else {
    content = `<pre>${data}</pre>`;
  }

  resultDiv.innerHTML = `
        <div class="response-header ${type}">
          <span>${icon}</span>
          <span>${title}</span>
          ${statusBadge}
        </div>
        <div class="response-content">${content}</div>
      `;

  resultDiv.classList.add("show");
  resultDiv.scrollIntoView({ behavior: "smooth", block: "nearest" });
}
