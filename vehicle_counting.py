class VehicleCounting:

    def __init__(self):

        self.counted_ids = set()

        self.vehicle_counts = {
            "Car": 0,
            "Motorcycle": 0,
            "Bus": 0,
            "Truck": 0
        }

        self.vehicle_classes = {
            2: "Car",
            3: "Motorcycle",
            5: "Bus",
            7: "Truck"
        }

    def count_vehicles(self, result):

        if result.boxes is None or result.boxes.id is None:
            return self.vehicle_counts

        boxes = result.boxes

        for i, box in enumerate(boxes):

            track_id = int(boxes.id[i])

            if track_id in self.counted_ids:
                continue

            class_id = int(box.cls[0])

            if class_id in self.vehicle_classes:

                vehicle_name = self.vehicle_classes[class_id]

                self.counted_ids.add(track_id)

                self.vehicle_counts[vehicle_name] += 1

        return self.vehicle_counts