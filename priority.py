
import time


class EmergencyPriority:

    def __init__(self):

        self.emergency_active = False
        self.emergency_road = None

        self.manual_override = False

        self.last_emergency_seen = 0
        self.emergency_timeout = 3.0

    def activate_emergency(self, road):

        valid_roads = ["North", "South", "East", "West"]

        if road not in valid_roads:
            return False

        self.emergency_active = True
        self.emergency_road = road
        self.manual_override = True

        return True

    def update_automatic_emergency(
        self,
        road,
        emergency_vehicles
    ):

        if self.manual_override:
            return

        if emergency_vehicles:

            self.emergency_active = True
            self.emergency_road = road

            self.last_emergency_seen = time.monotonic()

    def deactivate_emergency(self):

        self.emergency_active = False
        self.emergency_road = None

        self.manual_override = False
        self.last_emergency_seen = 0

    def get_priority_road(self):

        if self.manual_override:
            return self.emergency_road

        if self.emergency_active:

            elapsed = (
                time.monotonic() - self.last_emergency_seen
            )

            if elapsed <= self.emergency_timeout:
                return self.emergency_road

            self.emergency_active = False
            self.emergency_road = None

        return None
