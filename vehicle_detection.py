import cv2
from ultralytics import YOLO

class VehicleDetection:

    def __init__(self):
        self.model = YOLO("models/yolov8n.pt")

        self.vehicle_classes = {
            2: "Car",
            3: "Motorcycle",
            5: "Bus",
            7: "Truck"
        }

    def detect(self, frame):

        results = self.model.predict(
            frame,
            conf=0.40,
            imgsz=640,
            verbose=False
        )

        vehicle_counts = {
            "Car": 0,
            "Motorcycle": 0,
            "Bus": 0,
            "Truck": 0
        }

        for result in results:

            for box in result.boxes:

                class_id = int(box.cls[0])

                if class_id in self.vehicle_classes:

                    vehicle_name = self.vehicle_classes[class_id]

                    vehicle_counts[vehicle_name] += 1

                    x1, y1, x2, y2 = map(
                        int, box.xyxy[0]
                    )

                    cv2.rectangle(
                        frame,
                        (x1, y1),
                        (x2, y2),
                        (0, 255, 0),
                        2
                    )

                    cv2.putText(
                        frame,
                        vehicle_name,
                        (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (0, 255, 0),
                        2
                    )

        return frame, vehicle_counts