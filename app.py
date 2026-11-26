
import cv2
import threading
import time

from flask import Flask, render_template, Response, jsonify, request

from detection.vehicle_detection import VehicleDetection
from detection.vehicle_tracking import VehicleTracking

from traffic.vehicle_counting import VehicleCounting
from traffic.density_calculation import TrafficDensity
from traffic.priority import EmergencyPriority
from traffic.signal_control import SignalControl


app = Flask(__name__)

roads = ["North", "South", "East", "West"]

VIDEO_PATHS = {
    "North": "videos/north.avi",
    "South": "videos/south.avi",
    "East": "videos/east.avi",
    "West": "videos/west.avi"
}

# Camera objects
camera_objects = {}

# Latest processed frames
latest_frames = {}

# Synchronization
dashboard_lock = threading.Lock()

# Traffic modules
density_calculator = TrafficDensity()
priority = EmergencyPriority()
signal_controller = SignalControl()

# Emergency detection history
EMERGENCY_TIMEOUT = 3.5

emergency_records = {
    road: {} for road in roads
}


# ==========================================
# INITIAL DASHBOARD DATA
# ==========================================

def empty_vehicle_counts():

    return {
        "Car": 0,
        "Motorcycle": 0,
        "Bus": 0,
        "Truck": 0
    }


dashboard_data = {

    "current_counts": empty_vehicle_counts(),

    "unique_counts": empty_vehicle_counts(),

    "total_vehicles": 0,

    "density": "Low",

    "emergency_active": False,

    "priority_road": None,

    "emergency_details": {
        "ambulance_count": 0,
        "fire_truck_count": 0,
        "confidence": None,
        "vehicle_type": None,
        "tracking_id": None,
        "road": None,
        "detection_active": False
    },

    "signals": {},

    "road_data": {

        road: {

            "current_counts": empty_vehicle_counts(),

            "unique_counts": empty_vehicle_counts(),

            "total_vehicles": 0,

            "density": "Low"

        }

        for road in roads
    }
}


# ==========================================
# EMERGENCY DASHBOARD UPDATE
# ==========================================

def update_emergency_records(road, emergency_vehicles):

    current_time = time.monotonic()

    # Store confirmed emergency detections
    for emergency in emergency_vehicles:

        track_id = emergency.get("track_id")

        if track_id is None:
            continue

        emergency_type = emergency.get("type")

        if emergency_type not in ["ambulance", "fire_truck"]:
            continue

        emergency_records[road][str(track_id)] = {

            "type": emergency_type,

            "confidence": float(
                emergency.get("confidence", 0)
            ),

            "track_id": track_id,

            "road": road,

            "last_seen": current_time

        }

    # Remove old detections
    for current_road in roads:

        expired_ids = []

        for track_id, details in emergency_records[current_road].items():

            elapsed = current_time - details["last_seen"]

            if elapsed > EMERGENCY_TIMEOUT:
                expired_ids.append(track_id)

        for track_id in expired_ids:
            del emergency_records[current_road][track_id]

    # Collect active emergency vehicles
    active_emergencies = []

    for current_road in roads:

        for details in emergency_records[current_road].values():

            active_emergencies.append(details)

    # Count emergency vehicles
    ambulance_count = sum(
        1 for item in active_emergencies
        if item["type"] == "ambulance"
    )

    fire_truck_count = sum(
        1 for item in active_emergencies
        if item["type"] == "fire_truck"
    )

    # Get latest detection
    latest_detection = None

    if active_emergencies:

        latest_detection = max(
            active_emergencies,
            key=lambda item: item["last_seen"]
        )

    # Prepare dashboard information
    if latest_detection:

        dashboard_data["emergency_details"] = {

            "ambulance_count": ambulance_count,

            "fire_truck_count": fire_truck_count,

            "confidence": latest_detection["confidence"],

            "vehicle_type": latest_detection["type"],

            "tracking_id": latest_detection["track_id"],

            "road": latest_detection["road"],

            "detection_active": True

        }

    else:

        dashboard_data["emergency_details"] = {

            "ambulance_count": 0,

            "fire_truck_count": 0,

            "confidence": None,

            "vehicle_type": None,

            "tracking_id": None,

            "road": None,

            "detection_active": False

        }


# ==========================================
# INITIALIZE FOUR CAMERAS
# ==========================================

def initialize_cameras():

    for road in roads:

        print("Initializing", road, "camera...")

        # Initialize YOLO
        detector = VehicleDetection()

        # Initialize ByteTrack and emergency classifier
        tracker = VehicleTracking(detector.model)

        # Initialize unique vehicle counter
        counter = VehicleCounting()

        # Open video
        camera = cv2.VideoCapture(VIDEO_PATHS[road])

        if not camera.isOpened():

            print("Unable to open video:", VIDEO_PATHS[road])

            continue

        camera_objects[road] = {

            "camera": camera,

            "tracker": tracker,

            "counter": counter

        }

        print(road, "camera initialized successfully")


# ==========================================
# PROCESS ALL CAMERAS
# ==========================================

def process_cameras():

    while True:

        for road in roads:

            if road not in camera_objects:
                continue

            camera = camera_objects[road]["camera"]

            tracker = camera_objects[road]["tracker"]

            counter = camera_objects[road]["counter"]

            success, frame = camera.read()

            # Restart video when it ends
            if not success:

                camera.set(
                    cv2.CAP_PROP_POS_FRAMES,
                    0
                )

                continue

            # ----------------------------------
            # 1. VEHICLE TRACKING
            # ----------------------------------

            processed_frame, current_counts, result = (
                tracker.track(frame)
            )

            # ----------------------------------
            # 2. EMERGENCY DETECTION
            # ----------------------------------

            emergency_vehicles = tracker.emergency_vehicles

            # Update automatic emergency priority
            if emergency_vehicles:

                priority.update_automatic_emergency(
                    road,
                    emergency_vehicles
                )

            # ----------------------------------
            # 3. UNIQUE VEHICLE COUNTING
            # ----------------------------------

            if result is not None:

                unique_counts = counter.count_vehicles(result)

            else:

                unique_counts = empty_vehicle_counts()

            # ----------------------------------
            # 4. TRAFFIC DENSITY
            # ----------------------------------

            density, total_vehicles = (
                density_calculator.calculate_density(
                    current_counts
                )
            )

            # ----------------------------------
            # 5. UPDATE DASHBOARD
            # ----------------------------------

            with dashboard_lock:

                dashboard_data["road_data"][road] = {

                    "current_counts": current_counts.copy(),

                    "unique_counts": unique_counts.copy(),

                    "total_vehicles": total_vehicles,

                    "density": density

                }

                # Update overview using all cameras
                all_current_counts = empty_vehicle_counts()

                all_unique_counts = empty_vehicle_counts()

                all_total_vehicles = 0

                density_levels = {
                    "Low": 1,
                    "Medium": 2,
                    "High": 3,
                    "Critical": 4
                }

                overall_density = "Low"

                for current_road in roads:

                    road_data = dashboard_data["road_data"][
                        current_road
                    ]

                    all_total_vehicles += (
                        road_data["total_vehicles"]
                    )

                    for vehicle in all_current_counts:

                        all_current_counts[vehicle] += (
                            road_data["current_counts"][vehicle]
                        )

                        all_unique_counts[vehicle] += (
                            road_data["unique_counts"][vehicle]
                        )

                    if (
                        density_levels[road_data["density"]]
                        >
                        density_levels[overall_density]
                    ):

                        overall_density = road_data["density"]

                dashboard_data["current_counts"] = (
                    all_current_counts
                )

                dashboard_data["unique_counts"] = (
                    all_unique_counts
                )

                dashboard_data["total_vehicles"] = (
                    all_total_vehicles
                )

                dashboard_data["density"] = overall_density

                # Update emergency dashboard
                update_emergency_records(
                    road,
                    emergency_vehicles
                )

                # Update priority information
                priority_road = priority.get_priority_road()

                dashboard_data["emergency_active"] = (
                    priority_road is not None
                )

                dashboard_data["priority_road"] = (
                    priority_road
                )

                # ----------------------------------
                # 6. TRAFFIC SIGNAL CONTROL
                # ----------------------------------

                road_vehicle_counts = {

                    current_road:
                    dashboard_data["road_data"][current_road][
                        "total_vehicles"
                    ]

                    for current_road in roads

                }

                signals = signal_controller.calculate_signal(
                    road_vehicle_counts,
                    priority_road
                )

                dashboard_data["signals"] = signals

            # ----------------------------------
            # 7. DISPLAY CAMERA INFORMATION
            # ----------------------------------

            cv2.putText(
                processed_frame,
                road + " ROAD",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (255, 255, 0),
                2
            )

            cv2.putText(
                processed_frame,
                "Vehicles: " + str(total_vehicles),
                (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2
            )

            cv2.putText(
                processed_frame,
                "Density: " + density,
                (20, 120),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 255),
                2
            )

            # ----------------------------------
            # 8. DISPLAY EMERGENCY STATUS
            # ----------------------------------

            if emergency_vehicles:

                for emergency in emergency_vehicles:

                    emergency_name = emergency["type"].replace(
                        "_", " "
                    ).upper()

                    cv2.putText(
                        processed_frame,
                        "EMERGENCY: " + emergency_name,
                        (20, 165),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 0, 255),
                        2
                    )

            # ----------------------------------
            # 9. DISPLAY PRIORITY ROAD
            # ----------------------------------

            priority_road = priority.get_priority_road()

            if priority_road:

                cv2.putText(
                    processed_frame,
                    "PRIORITY: " + priority_road,
                    (20, 205),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2
                )

            # ----------------------------------
            # 10. STREAM FRAME TO DASHBOARD
            # ----------------------------------

            success, buffer = cv2.imencode(
                ".jpg",
                processed_frame
            )

            if success:

                latest_frames[road] = buffer.tobytes()

        time.sleep(0.01)


# ==========================================
# VIDEO STREAM
# ==========================================

def generate_frames(road):

    while True:

        frame = latest_frames.get(road)

        if frame is None:

            time.sleep(0.05)

            continue

        yield (

            b"--frame\r\n"

            b"Content-Type: image/jpeg\r\n\r\n"

            + frame +

            b"\r\n"

        )

        time.sleep(0.03)


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================
# VIDEO FEED
# ==========================================

@app.route("/video_feed")
def video_feed():

    return Response(
        generate_frames("North"),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/video_feed/<road>")
def road_video_feed(road):

    road = road.capitalize()

    if road not in roads:

        return "Invalid road", 404

    return Response(
        generate_frames(road),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


# ==========================================
# DASHBOARD STATISTICS API
# ==========================================

@app.route("/api/stats")
def get_stats():

    with dashboard_lock:

        return jsonify(dashboard_data)


# ==========================================
# MANUAL EMERGENCY ACTIVATION
# ==========================================

@app.route("/api/emergency", methods=["POST"])
def activate_emergency():

    data = request.get_json(silent=True) or {}

    road = data.get("road")

    if road not in roads:

        return jsonify({

            "success": False,

            "message": "Invalid road selected"

        }), 400

    success = priority.activate_emergency(road)

    if success:

        with dashboard_lock:

            dashboard_data["emergency_active"] = True

            dashboard_data["priority_road"] = road

            road_vehicle_counts = {

                current_road:
                dashboard_data["road_data"][current_road][
                    "total_vehicles"
                ]

                for current_road in roads

            }

            dashboard_data["signals"] = (
                signal_controller.calculate_signal(
                    road_vehicle_counts,
                    road
                )
            )

        return jsonify({

            "success": True,

            "message": "Emergency priority activated for " + road

        })

    return jsonify({

        "success": False,

        "message": "Unable to activate emergency priority"

    }), 400


# ==========================================
# MANUAL EMERGENCY DEACTIVATION
# ==========================================

@app.route("/api/emergency/deactivate", methods=["POST"])
def deactivate_emergency():

    priority.deactivate_emergency()

    with dashboard_lock:

        dashboard_data["emergency_active"] = False

        dashboard_data["priority_road"] = None

    return jsonify({

        "success": True,

        "message": "Emergency priority deactivated"

    })


# ==========================================
# START APPLICATION
# ==========================================

if __name__ == "__main__":

    print("Starting Smart Traffic Management System...")

    initialize_cameras()

    if not camera_objects:

        print("No cameras could be initialized.")

        exit()

    processing_thread = threading.Thread(
        target=process_cameras,
        daemon=True
    )

    processing_thread.start()

    print("Traffic processing started.")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        threaded=True,
        use_reloader=False
    )
