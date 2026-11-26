
const roads = ["North", "South", "East", "West"];

async function updateDashboard() {
    try {
        const response = await fetch("/api/stats");

        if (!response.ok) {
            throw new Error("Unable to fetch dashboard statistics");
        }

        const data = await response.json();

        let totalVehicles = 0;

        const densityLevels = {
            Low: 1,
            Medium: 2,
            High: 3,
            Critical: 4
        };

        let highestDensity = "Low";

        // UPDATE ROAD INFORMATION
        for (const road of roads) {

            const roadData = data.road_data?.[road];

            if (!roadData) {
                continue;
            }

            const counts = roadData.current_counts || {};

            const roadTotal = Number(roadData.total_vehicles) || 0;

            document.getElementById(road + "Total").textContent =
                roadTotal;

            document.getElementById(road + "Density").textContent =
                roadData.density || "Low";

            document.getElementById(road + "Car").textContent =
                counts.Car || 0;

            document.getElementById(road + "Motorcycle").textContent =
                counts.Motorcycle || 0;

            document.getElementById(road + "Bus").textContent =
                counts.Bus || 0;

            document.getElementById(road + "Truck").textContent =
                counts.Truck || 0;

            totalVehicles += roadTotal;

            if (
                densityLevels[roadData.density] >
                densityLevels[highestDensity]
            ) {
                highestDensity = roadData.density;
            }

            const densityElement =
                document.getElementById(road + "Density");

            densityElement.style.color =
                getDensityColor(roadData.density);
        }

        // UPDATE TOTAL VEHICLES
        document.getElementById("totalVehicles").textContent =
            totalVehicles;

        // UPDATE OVERALL DENSITY
        const overallDensity =
            document.getElementById("overallDensity");

        overallDensity.textContent = highestDensity;

        overallDensity.style.color =
            getDensityColor(highestDensity);

        // UPDATE EMERGENCY STATUS
        const emergencyActive = Boolean(data.emergency_active);

        const emergencyStatus =
            document.getElementById("emergencyStatus");

        emergencyStatus.textContent =
            emergencyActive ? "ACTIVE" : "INACTIVE";

        emergencyStatus.style.color =
            emergencyActive ? "#ef4444" : "#22c55e";

        document.getElementById("priorityRoad").textContent =
            data.priority_road || "None";

        // UPDATE EMERGENCY VEHICLE INFORMATION
        updateEmergencyMonitoring(data);

        // UPDATE TRAFFIC SIGNALS
        for (const road of roads) {

            const signal = data.signals?.[road];

            if (!signal) {
                continue;
            }

            const light =
                document.getElementById(road + "Light");

            const time =
                document.getElementById(road + "Time");

            light.className =
                "light " + String(signal.Signal || "RED").toLowerCase();

            time.textContent =
                signal["Green Time"] === "Emergency Priority"
                    ? "Emergency Priority"
                    : signal["Green Time"] + " sec";
        }

    } catch (error) {

        console.error("Dashboard update error:", error);

    }
}


// EMERGENCY VEHICLE MONITORING
function updateEmergencyMonitoring(data) {

    /*
       Expected optional backend structure:

       data.emergency_details = {
           ambulance_count: 1,
           fire_truck_count: 0,
           confidence: 0.96,
           vehicle_type: "ambulance",
           tracking_id: 12,
           road: "North",
           detection_active: true
       }
    */

    const emergency = data.emergency_details || {};

    document.getElementById("ambulanceCount").textContent =
        emergency.ambulance_count ?? 0;

    document.getElementById("fireTruckCount").textContent =
        emergency.fire_truck_count ?? 0;

    // CONFIDENCE
    const confidenceElement =
        document.getElementById("emergencyConfidence");

    if (emergency.confidence !== undefined &&
        emergency.confidence !== null) {

        const confidence = Number(emergency.confidence);

        confidenceElement.textContent =
            (confidence <= 1
                ? confidence * 100
                : confidence).toFixed(1) + "%";

    } else {

        confidenceElement.textContent = "--";

    }

    // DETECTED VEHICLE TYPE
    const vehicleType =
        emergency.vehicle_type || "None";

    document.getElementById("detectedEmergencyType").textContent =
        vehicleType.replace(/_/g, " ").toUpperCase();

    // TRACKING ID
    document.getElementById("emergencyTrackingId").textContent =
        emergency.tracking_id ?? "--";

    // DETECTION ROAD
    document.getElementById("emergencyDetectionRoad").textContent =
        emergency.road || "None";

    // DETECTION STATUS
    const detectionStatus =
        document.getElementById("emergencyDetectionStatus");

    if (emergency.detection_active) {

        detectionStatus.textContent = "Emergency Detected";
        detectionStatus.style.color = "#ef4444";

    } else {

        detectionStatus.textContent = "No Detection";
        detectionStatus.style.color = "#22c55e";

    }
}


// DENSITY COLORS
function getDensityColor(density) {

    const colors = {
        Low: "#22c55e",
        Medium: "#eab308",
        High: "#f97316",
        Critical: "#ef4444"
    };

    return colors[density] || "#38bdf8";
}


// MANUAL EMERGENCY ACTIVATION
async function activateEmergency() {

    const road =
        document.getElementById("roadSelect").value;

    try {

        const response = await fetch("/api/emergency", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                road: road
            })
        });

        const data = await response.json();

        document.getElementById("emergencyMessage").textContent =
            data.message || "Emergency priority activated.";

        await updateDashboard();

    } catch (error) {

        document.getElementById("emergencyMessage").textContent =
            "Unable to activate emergency priority.";

        console.error(error);

    }
}


// MANUAL EMERGENCY DEACTIVATION
async function deactivateEmergency() {

    try {

        const response = await fetch(
            "/api/emergency/deactivate",
            {
                method: "POST"
            }
        );

        const data = await response.json();

        document.getElementById("emergencyMessage").textContent =
            data.message || "Emergency priority deactivated.";

        await updateDashboard();

    } catch (error) {

        document.getElementById("emergencyMessage").textContent =
            "Unable to deactivate emergency priority.";

        console.error(error);

    }
}


// INITIAL DASHBOARD UPDATE
updateDashboard();

// REFRESH EVERY SECOND
setInterval(updateDashboard, 1000);
