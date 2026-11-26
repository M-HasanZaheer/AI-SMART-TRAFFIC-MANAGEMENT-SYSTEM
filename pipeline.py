
import cv2

from detection.vehicle_detection import VehicleDetection
from detection.vehicle_tracking import VehicleTracking
from traffic.vehicle_counting import VehicleCounting
from traffic.density_calculation import TrafficDensity
from traffic.priority import EmergencyPriority
from traffic.signal_control import SignalControl


class SmartTrafficPipeline:

    def __init__(self):

        # Initialize vehicle detection
        self.detector = VehicleDetection()

        # Initialize vehicle tracking and emergency classifier
        self.tracker = VehicleTracking(self.detector.model)

        # Initialize other modules
        self.counter = VehicleCounting()
        self.density_calculator = TrafficDensity()
        self.priority = EmergencyPriority()
        self.signal_controller = SignalControl()

        # Initial road densities
        self.road_densities = {
            "North": "Low",
            "South": "Low",
            "East": "Low",
            "West": "Low"
        }

    def process_video(self, video_path):

        video = cv2.VideoCapture(video_path)

        if not video.isOpened():
            print("Error: Could not open video")
            return

        cv2.namedWindow(
            "Smart Traffic Management",
            cv2.WINDOW_NORMAL
        )

        cv2.resizeWindow(
            "Smart Traffic Management",
            1200,
            700
        )

        final_counts = {
            "Car": 0,
            "Motorcycle": 0,
            "Bus": 0,
            "Truck": 0
        }

        density = "Low"
        total_vehicles = 0
        signals = {}

        while video.isOpened():

            ret, frame = video.read()

            if not ret:
                break

            # 1. Vehicle tracking
            output, current_counts, result = self.tracker.track(frame)

            # 2. Automatic emergency detection
            emergency_vehicles = self.tracker.emergency_vehicles

            self.priority.update_automatic_emergency(
                "North",
                emergency_vehicles
            )

            # 3. Unique vehicle counting
            if result is not None:
                final_counts = self.counter.count_vehicles(result)

            # 4. Calculate current traffic density
            density, total_vehicles = (
                self.density_calculator.calculate_density(
                    current_counts
                )
            )

            # 5. Update North road density
            self.road_densities["North"] = density

            # 6. Get emergency priority road
            priority_road = self.priority.get_priority_road()

            # 7. Calculate traffic signals
            signals = self.signal_controller.calculate_signal(
                self.road_densities,
                priority_road
            )

            # Display system heading
            cv2.putText(
                output,
                "SMART TRAFFIC MANAGEMENT SYSTEM",
                (25, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 255),
                2
            )

            # Display current vehicle counts
            y = 80

            for vehicle, count in current_counts.items():

                cv2.putText(
                    output,
                    f"{vehicle}: {count}",
                    (30, y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (0, 255, 0),
                    2
                )

                y += 35

            # Display current total
            cv2.putText(
                output,
                f"Current Vehicles: {total_vehicles}",
                (30, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2
            )

            y += 40

            # Display traffic density
            density_colors = {
                "Low": (0, 255, 0),
                "Medium": (0, 255, 255),
                "High": (0, 165, 255),
                "Critical": (0, 0, 255)
            }

            cv2.putText(
                output,
                f"Traffic Density: {density}",
                (30, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                density_colors[density],
                2
            )

            y += 45

            # Display emergency status
            emergency_status = (
                "ACTIVE" if priority_road else "INACTIVE"
            )

            cv2.putText(
                output,
                f"Emergency: {emergency_status}",
                (30, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255) if priority_road else (0, 255, 0),
                2
            )

            y += 35

            if priority_road:

                cv2.putText(
                    output,
                    f"Priority Road: {priority_road}",
                    (30, y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2
                )

                y += 35

            # Display confirmed emergency vehicles
            if emergency_vehicles:

                for emergency in emergency_vehicles:

                    emergency_name = emergency["type"].replace(
                        "_", " "
                    ).upper()

                    cv2.putText(
                        output,
                        f"DETECTED: {emergency_name}",
                        (30, y),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.65,
                        (0, 0, 255),
                        2
                    )

                    y += 30

            # Display road densities
            y += 15

            cv2.putText(
                output,
                "ROAD DENSITIES",
                (30, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 0),
                2
            )

            y += 30

            for road, road_density in self.road_densities.items():

                cv2.putText(
                    output,
                    f"{road}: {road_density}",
                    (30, y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    density_colors[road_density],
                    2
                )

                y += 25

            # Display traffic signals
            y += 15

            cv2.putText(
                output,
                "TRAFFIC SIGNALS",
                (30, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 0),
                2
            )

            y += 30

            for road, details in signals.items():

                signal_color = (
                    (0, 255, 0)
                    if details["Signal"] == "GREEN"
                    else (0, 0, 255)
                )

                signal_text = (
                    f"{road}: {details['Signal']} "
                    f"({details['Green Time']} sec)"
                )

                cv2.putText(
                    output,
                    signal_text,
                    (30, y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    signal_color,
                    2
                )

                y += 25

            # Display keyboard controls
            cv2.putText(
                output,
                "Emergency: N / S / E / W | Deactivate: 0 | Exit: Q",
                (30, output.shape[0] - 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                2
            )

            # Show video
            cv2.imshow(
                "Smart Traffic Management",
                output
            )

            # Keyboard controls
            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'):
                break

            elif key == ord('n'):
                self.priority.activate_emergency("North")
                print("Emergency activated: North")

            elif key == ord('s'):
                self.priority.activate_emergency("South")
                print("Emergency activated: South")

            elif key == ord('e'):
                self.priority.activate_emergency("East")
                print("Emergency activated: East")

            elif key == ord('w'):
                self.priority.activate_emergency("West")
                print("Emergency activated: West")

            elif key == ord('0'):
                self.priority.deactivate_emergency()
                print("Emergency deactivated")

        video.release()
        cv2.destroyAllWindows()

        # Final results
        print("\n========== FINAL RESULTS ==========")

        for vehicle, count in final_counts.items():
            print(f"{vehicle}: {count}")

        print(
            "Total Unique Vehicles:",
            sum(final_counts.values())
        )

        print("Last Frame Traffic Density:", density)

        print("\nFinal Road Signals:")

        for road, details in signals.items():
            print(road, ":", details)

    def run(self):
        self.process_video("traffic.mp4")


if __name__ == "__main__":

    system = SmartTrafficPipeline()

    system.run()
