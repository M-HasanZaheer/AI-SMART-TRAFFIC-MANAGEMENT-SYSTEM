class TrafficDensity:

    def __init__(self):

        self.thresholds = {
            "Low": 5,
            "Medium": 10,
            "High": 20
        }

    def calculate_density(self, vehicle_counts):

        total_vehicles = sum(vehicle_counts.values())

        if total_vehicles <= self.thresholds["Low"]:
            density = "Low"

        elif total_vehicles <= self.thresholds["Medium"]:
            density = "Medium"

        elif total_vehicles <= self.thresholds["High"]:
            density = "High"

        else:
            density = "Critical"

        return density, total_vehicles