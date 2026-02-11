import cv2
import os

def save_frame_with_boxes(frame, detections, ts):
    os.makedirs("outputs/frames", exist_ok=True)

    for x1, y1, x2, y2, conf in detections:
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0,255,0), 2)
        cv2.putText(
            frame,
            f"{conf:.2f}",
            (x1, max(20, y1 - 5)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0,255,0),
            2
        )

    filename = f"frame_{int(ts * 1000)}ms.jpg"
    cv2.imwrite(f"outputs/frames/{filename}", frame)
