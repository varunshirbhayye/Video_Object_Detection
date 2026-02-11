document.addEventListener("DOMContentLoaded", function () {

    const browseBtn = document.getElementById("browseBtn");
    const videoInput = document.getElementById("videoInput");
    const fileName = document.getElementById("fileName");
    const form = document.getElementById("upload-form");

    let pollingActive = false;
    let lastProgressValue = 0;

    // -----------------------------
    // Browse button
    // -----------------------------
    browseBtn.addEventListener("click", () => {
        videoInput.click();
    });

    // Show selected file name
    videoInput.addEventListener("change", function () {
        if (this.files.length > 0) {
            fileName.value = this.files[0].name;
        }
    });

    // -----------------------------
    // Submit with AJAX
    // -----------------------------
    form.addEventListener("submit", function (e) {
        e.preventDefault();

        document.getElementById("progress-box").style.display = "block";
        document.getElementById("status").style.display = "block";
        document.getElementById("status").innerText = "Uploading...";

        document.getElementById("progress-bar").style.width = "0%";
        document.getElementById("results").innerHTML = "";

        pollingActive = true;
        lastProgressValue = 0;

        const formData = new FormData(form);

        fetch("/", {
            method: "POST",
            body: formData
        });

        pollProgress();
    });

    // -----------------------------
    // Poll backend progress
    // -----------------------------
    function pollProgress() {
        if (!pollingActive) return;

        fetch("/progress")
            .then(res => res.json())
            .then(data => {

                // 🔒 Prevent backward movement
                if (data.progress < lastProgressValue) {
                    data.progress = lastProgressValue;
                }
                lastProgressValue = data.progress;

                document.getElementById("progress-bar").style.width =
                    data.progress + "%";

                document.getElementById("status").innerText =
                    data.processing ? "Processing video..." : "Completed";

                if (!data.processing && data.progress === 100) {
                    pollingActive = false;
                    loadResults();
                } else {
                    setTimeout(pollProgress, 1000);
                }
            });
    }

    // -----------------------------
    // Load results table OR show no-detection message
    // -----------------------------
    function loadResults() {
        fetch("/results")
            .then(res => res.json())
            .then(data => {

                // ✅ NO OBJECT DETECTED
                if (Array.isArray(data) && data.length === 0) {
                    document.getElementById("results").innerHTML = `
                        <h3>No object detected</h3>
                        <p>The specified object was not found in the video.</p>
                    `;
                    return;
                }

                // ✅ OBJECTS FOUND → show table
                let html = `
                    <h3>Detected Timestamps</h3>
                    <table>
                        <tr>
                            <th>Object</th>
                            <th>Timestamp</th>
                            <th>Preview</th>
                        </tr>
                `;

                data.forEach(r => {
                    html += `
                        <tr>
                            <td>${r.object}</td>
                            <td>${r.timestamp}</td>
                            <td>
                                <button class="common-btn"
                                        onclick="openPreview(${r.start}, ${r.end})">
                                    Preview
                                </button>
                            </td>
                        </tr>
                    `;
                });

                html += `</table>`;

                document.getElementById("results").innerHTML = html;
            });
    }

});

/* =========================================================
   VIDEO PREVIEW MODAL LOGIC (STRICT SEGMENT PLAYBACK)
   ========================================================= */

let previewStartTime = 0;
let previewEndTime = 0;

// Open popup and play ONLY the selected segment
function openPreview(start, end) {
    const modal = document.getElementById("videoModal");
    const video = document.getElementById("previewVideo");
    const source = document.getElementById("previewSource");

    previewStartTime = start;
    previewEndTime = end;

    fetch("/video_name")
        .then(res => res.json())
        .then(data => {
            source.src = `/uploads/${data.filename}?cache=${Date.now()}`;
            video.load();

            modal.style.display = "block";

            video.onloadedmetadata = () => {
                video.currentTime = previewStartTime;
                video.play();
            };

            // 🔒 Stop exactly at end time
            video.ontimeupdate = () => {
                if (video.currentTime >= previewEndTime) {
                    video.pause();
                    video.currentTime = previewStartTime;
                }
            };

            // 🔒 Block seeking outside segment
            video.onseeking = () => {
                if (
                    video.currentTime < previewStartTime ||
                    video.currentTime > previewEndTime
                ) {
                    video.currentTime = previewStartTime;
                }
            };

            // 🔒 Restart from start if user presses play again
            video.onplay = () => {
                if (
                    video.currentTime < previewStartTime ||
                    video.currentTime >= previewEndTime
                ) {
                    video.currentTime = previewStartTime;
                }
            };
        });
}

// Close popup
function closePreview() {
    const modal = document.getElementById("videoModal");
    const video = document.getElementById("previewVideo");

    video.pause();
    video.currentTime = 0;
    modal.style.display = "none";
}
