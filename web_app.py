from flask import Flask, render_template, request, jsonify, send_from_directory
import os
import threading

from main import run_pipeline

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# -------------------------
# GLOBAL STATE
# -------------------------
progress = 0
processing = False
results_data = []
uploaded_video_name = None   # 🔥 for preview popup


# -------------------------
# BACKGROUND PROCESS
# -------------------------
def update_progress(value):
    global progress
    progress = value


def process_video(video_path, prompts):
    global progress, processing, results_data

    progress = 0
    processing = True

    results_data, _ = run_pipeline(
        video_path=video_path,
        prompts=prompts,
        progress_callback=update_progress,
        output_dir=OUTPUT_FOLDER
    )

    progress = 100
    processing = False


# -------------------------
# ROUTES
# -------------------------
@app.route("/", methods=["GET", "POST"])
def index():
    global results_data, progress, processing, uploaded_video_name

    if request.method == "POST":
        # Reset state BEFORE processing starts
        results_data = []
        progress = 0
        processing = True

        video = request.files.get("video")
        prompt_text = request.form.get("prompt")

        if not video or not prompt_text:
            return "Video or prompt missing", 400

        uploaded_video_name = video.filename
        prompts = prompt_text.split(",")

        video_path = os.path.join(UPLOAD_FOLDER, uploaded_video_name)
        video.save(video_path)

        thread = threading.Thread(
            target=process_video,
            args=(video_path, prompts),
            daemon=True
        )
        thread.start()

        # AJAX submit → no page reload
        return "", 204

    return render_template("index.html")


@app.route("/progress")
def get_progress():
    return jsonify({
        "progress": progress,
        "processing": processing
    })


@app.route("/results")
def results():
    return jsonify(results_data)


# -------------------------
# ORIGINAL VIDEO PREVIEW
# -------------------------
@app.route("/uploads/<path:filename>")
def serve_uploaded_file(filename):
    return send_from_directory(
        os.path.abspath(UPLOAD_FOLDER),
        filename,
        as_attachment=False
    )


@app.route("/video_name")
def video_name():
    return jsonify({
        "filename": uploaded_video_name
    })


# -------------------------
# RUN SERVER
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)
