
import random

class WaterSource:
    def __init__(self, source_id, name, base_turbidity, base_ph):
        self.source_id = source_id
        self.name = name
        self.base_turbidity = base_turbidity # NTU (Nephelometric Turbidity Units)
        self.base_ph = base_ph
        self.current_turbidity = base_turbidity
        self.current_ph = base_ph

    def update_conditions(self):
        """
        Simulate environmental changes.
        """
        # Random fluctuation
        self.current_turbidity = max(0, self.base_turbidity + random.uniform(-5, 10))
        self.current_ph = max(0, min(14, self.base_ph + random.uniform(-0.1, 0.1)))

    def get_quality_readings(self):
        return {
            "turbidity": self.current_turbidity,
            "ph": self.current_ph
        }

    def __repr__(self):
        return f"{self.name} (Turb: {self.current_turbidity:.1f}, pH: {self.current_ph:.1f})"
