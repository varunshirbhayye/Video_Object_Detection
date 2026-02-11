"""
main.py
-------
Final pipeline with merged timestamps and no duplicate entries.
Compatible with Flask web_app.py and existing project files.
"""

import os
import cv2

from video_reader import VideoReader
from yolo_tracker import YOLOTracker
from visualizer import save_frame_with_boxes


def run_pipeline(
    video_path,
    prompts,
    progress_callback=None,
    output_dir="outputs",
    min_conf=0.25
):
    os.makedirs(output_dir, exist_ok=True)

    video_reader = VideoReader(video_path)
    tracker = YOLOTracker()

    cap = video_reader.cap
    fps = video_reader.fps
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    output_video_path = os.path.join(output_dir, "annotated_output.mp4")
    writer = cv2.VideoWriter(
        output_video_path,
        cv2.VideoWriter_fourcc(*"avc1"),
        fps,
        (width, height)
    )

    prompts = [p.strip().lower() for p in prompts]

    # -------------------------
    # MERGING STRUCTURES
    # -------------------------
    active_intervals = {}   # {object: {"start": sec, "end": sec}}
    raw_intervals = []     # collect all raw intervals

    frame_idx = 0
    processed_frames = 0

    while True:
        ret, frame = video_reader.read()
        if not ret:
            break

        current_objects = set()
        frame_boxes = []

        for target_class in prompts:
            detections = tracker.detect(
                frame=frame,
                target_class=target_class,
                min_conf=min_conf
            )

            if detections:
                current_time = frame_idx / fps
                current_objects.add(target_class)

                if target_class not in active_intervals:
                    active_intervals[target_class] = {
                        "start": current_time,
                        "end": current_time
                    }
                else:
                    active_intervals[target_class]["end"] = current_time

                frame_boxes.extend(detections)

        # Close intervals when object disappears
        for obj in list(active_intervals.keys()):
            if obj not in current_objects:
                interval = active_intervals.pop(obj)
                raw_intervals.append({
                    "object": obj,
                    "start": interval["start"],
                    "end": interval["end"]
                })

        # Save highlighted frames
        if frame_boxes:
            save_frame_with_boxes(
                frame.copy(),
                frame_boxes,
                frame_idx / fps
            )

        # Draw boxes
        for x1, y1, x2, y2, conf in frame_boxes:
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(
                frame,
                f"{conf:.2f}",
                (x1, max(20, y1 - 5)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

        writer.write(frame)

        frame_idx += 1
        processed_frames += 1

        if progress_callback:
            progress_callback(int((processed_frames / total_frames) * 100))

    # Close any remaining active intervals
    for obj, interval in active_intervals.items():
        raw_intervals.append({
            "object": obj,
            "start": interval["start"],
            "end": interval["end"]
        })

    writer.release()
    video_reader.release()

    # -------------------------
    # CLEAN & MERGE INTERVALS
    # -------------------------
    def round_sec(t):
        return int(round(t))

    merged = {}

    for r in raw_intervals:
        obj = r["object"]
        s = round_sec(r["start"])
        e = round_sec(r["end"])

        if obj not in merged:
            merged[obj] = [(s, e)]
        else:
            merged[obj].append((s, e))

    # Merge overlapping ranges
    final_intervals = []

    for obj, ranges in merged.items():
        ranges.sort()
        start, end = ranges[0]

        for s, e in ranges[1:]:
            if s <= end + 1:
                end = max(end, e)
            else:
                final_intervals.append((obj, start, end))
                start, end = s, e

        final_intervals.append((obj, start, end))

    # -------------------------
    # FORMAT FINAL RESULTS
    # -------------------------
    def format_time(seconds):
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes:02d}:{secs:02d}"

    final_results = [
        {
            "object": obj,
            "start": s,
            "end": e,
            "timestamp": f"{format_time(s)} – {format_time(e)}"
        }
        for obj, s, e in final_intervals
    ]

    return final_results, output_video_path


# -------------------------
# CLI TEST
# -------------------------
if __name__ == "__main__":
    results, out = run_pipeline("sample.mp4", ["dog"])
    print(results)
    print("Saved video:", out)
