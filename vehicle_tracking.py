
import cv2
from collections import defaultdict, deque

from detection.emergency_classifier import EmergencyClassifier


class VehicleTracking:

    def __init__(self, model):

        self.model = model
        self.classifier = EmergencyClassifier()

        self.vehicle_classes = {
            2: "Car",
            3: "Motorcycle",
            5: "Bus",
            7: "Truck"
        }

        self.frame_counter = 0

        self.track_votes = defaultdict(
            lambda: deque(maxlen=5)
        )

        self.last_predictions = {}

        self.emergency_vehicles = []

        self.confidence_threshold = 0.80

    def track(self, frame):

        self.frame_counter += 1

        results = self.model.track(
            frame,
            persist=True,
            tracker="bytetrack.yaml",
            conf=0.40,
            imgsz=640,
            classes=[2, 3, 5, 7],
            verbose=False
        )

        vehicle_counts = {
            "Car": 0,
            "Motorcycle": 0,
            "Bus": 0,
            "Truck": 0
        }

        self.emergency_vehicles = []

        if not results:
            return frame, vehicle_counts, None

        result = results[0]

        if result.boxes is None:
            return frame, vehicle_counts, result

        boxes = result.boxes
        tracking_ids = boxes.id

        for i, box in enumerate(boxes):

            class_id = int(box.cls[0])

            if class_id not in self.vehicle_classes:
                continue

            vehicle_name = self.vehicle_classes[class_id]
            vehicle_counts[vehicle_name] += 1

            x1, y1, x2, y2 = map(
                int,
                box.xyxy[0].tolist()
            )

            x1 = max(0, x1)
            y1 = max(0, y1)
            x2 = min(frame.shape[1], x2)
            y2 = min(frame.shape[0], y2)

            vehicle_crop = frame[y1:y2, x1:x2]

            track_id = None

            if tracking_ids is not None:
                track_id = int(tracking_ids[i].item())

            predicted_class = "normal"
            confidence = 0.0
            confirmed_emergency = None

            # Classify every third frame to reduce CPU usage
            if self.frame_counter % 3 == 0:

                predicted_class, confidence = (
                    self.classifier.classify(vehicle_crop)
                )

                if track_id is not None:

                    self.last_predictions[track_id] = (
                        predicted_class,
                        confidence
                    )

                    if confidence >= self.confidence_threshold:

                        self.track_votes[track_id].append(
                            predicted_class
                        )

                    else:
                        self.track_votes[track_id].append("uncertain")

            elif track_id is not None:

                if track_id in self.last_predictions:

                    predicted_class, confidence = (
                        self.last_predictions[track_id]
                    )

            # Confirm an emergency using repeated predictions
            if track_id is not None:

                votes = list(self.track_votes[track_id])

                for emergency_type in [
                    "ambulance",
                    "fire_truck"
                ]:

                    if votes.count(emergency_type) >= 3:

                        confirmed_emergency = emergency_type
                        break

            # Set bounding box and label
            if confirmed_emergency == "ambulance":

                color = (0, 0, 255)

                label = (
                    f"AMBULANCE ID:{track_id}"
                )

            elif confirmed_emergency == "fire_truck":

                color = (0, 165, 255)

                label = (
                    f"FIRE TRUCK ID:{track_id}"
                )

            else:

                color = (0, 255, 0)

                label = vehicle_name

                if track_id is not None:
                    label += f" ID:{track_id}"

                if (
                    predicted_class in ["ambulance", "fire_truck"]
                    and confidence >= self.confidence_threshold
                ):
                    label += " (Checking...)"

            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                color,
                2
            )

            cv2.putText(
                frame,
                label,
                (x1, max(20, y1 - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2
            )

            # Save confirmed emergency vehicles
            if confirmed_emergency:

                self.emergency_vehicles.append({
                    "track_id": track_id,
                    "type": confirmed_emergency,
                    "confidence": confidence,
                    "bbox": (x1, y1, x2, y2)
                })

        return frame, vehicle_counts, result
