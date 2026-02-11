from ultralytics import YOLO

class YOLOTracker:
    def __init__(self, model="yolo12n.pt", device="cuda" ):
        self.model = YOLO(model)
        self.device = device

    def detect(self, frame, target_class, min_conf):
        results = self.model(
            frame,
            device=self.device,
            verbose=False
        )[0]

        detections = []

        if results.boxes is None:
            return detections

        for box in results.boxes:
            cls_id = int(box.cls[0])
            label = self.model.names[cls_id]
            conf = float(box.conf[0])

            if label != target_class:
                continue
            if conf < min_conf:
                continue

            x1, y1, x2, y2 = map(int, box.xyxy[0])
            detections.append([x1, y1, x2, y2, conf])

        return detections
