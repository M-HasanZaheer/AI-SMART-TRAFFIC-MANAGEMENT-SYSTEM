
import time


class SignalControl:

    def __init__(self):

        self.roads = ["North", "South", "East", "West"]

        self.green_times = {
            "Low": 8,
            "Medium": 12,
            "High": 16,
            "Critical": 20
        }

        self.current_order = self.roads.copy()

        self.current_index = 0

        self.current_road = None

        self.phase_started = time.monotonic()

        self.phase_duration = 8

    def get_green_time(self, vehicle_count):

        if isinstance(vehicle_count, str):

            return self.green_times.get(
                vehicle_count,
                8
            )

        if vehicle_count <= 5:
            return 8

        elif vehicle_count <= 10:
            return 12

        elif vehicle_count <= 20:
            return 16

        else:
            return 20

    def calculate_signal(
        self,
        road_vehicle_counts,
        priority_road=None
    ):

        signals = {}

        # Emergency priority
        if priority_road in self.roads:

            for road in self.roads:

                if road == priority_road:

                    signals[road] = {
                        "Signal": "GREEN",
                        "Green Time": "Emergency Priority"
                    }

                else:

                    signals[road] = {
                        "Signal": "RED",
                        "Green Time": 0
                    }

            return signals

        current_time = time.monotonic()

        # Start first signal phase
        if self.current_road is None:

            self.current_order = sorted(
                self.roads,
                key=lambda road: self.get_green_time(
                    road_vehicle_counts.get(road, 0)
                ),
                reverse=True
            )

            self.current_index = 0

            self.current_road = self.current_order[
                self.current_index
            ]

            self.phase_started = current_time

            self.phase_duration = self.get_green_time(
                road_vehicle_counts.get(
                    self.current_road,
                    0
                )
            )

        # Move to next road when time finishes
        if current_time - self.phase_started >= self.phase_duration:

            self.current_index = (
                self.current_index + 1
            ) % len(self.roads)

            # Recalculate traffic priority
            self.current_order = sorted(
                self.roads,
                key=lambda road: self.get_green_time(
                    road_vehicle_counts.get(road, 0)
                ),
                reverse=True
            )

            # Keep the next road different from the previous one
            previous_road = self.current_road

            self.current_road = self.current_order[
                self.current_index
            ]

            if self.current_road == previous_road:

                self.current_index = (
                    self.current_index + 1
                ) % len(self.roads)

                self.current_road = self.current_order[
                    self.current_index
                ]

            self.phase_started = current_time

            self.phase_duration = self.get_green_time(
                road_vehicle_counts.get(
                    self.current_road,
                    0
                )
            )

        elapsed = current_time - self.phase_started

        remaining_time = max(
            0,
            round(self.phase_duration - elapsed)
        )

        # Update all four signals
        for road in self.roads:

            if road == self.current_road:

                signals[road] = {
                    "Signal": "GREEN",
                    "Green Time": remaining_time
                }

            else:

                signals[road] = {
                    "Signal": "RED",
                    "Green Time": 0
                }

        return signals
