def calculate_hours(available, consumption):
    if available == 0:
        return 0.0
    if consumption == 0:
        return None
    return available / consumption


def risk_level(hours):
    if hours is None:
        return "STABLE"
    if hours < 6:
        return "CRITICAL"
    if hours < 12:
        return "WARNING"
    if hours < 24:
        return "MONITOR"
    return "STABLE"


class Resource:
    def __init__(self, resource_id, resource, sector_id, capacity, available, consumption, unit):
        self.resource_id = resource_id
        self.resource = resource
        self.sector_id = sector_id
        self.capacity = float(capacity)
        self.available = float(available)
        self.consumption = float(consumption)
        self.unit = unit
        if self.capacity <= 0 or self.available < 0 or self.consumption < 0:
            raise ValueError("Etibarsız resurs: " + str(resource_id))

    def reserve_percent(self):
        return self.available / self.capacity * 100

    def remaining_hours(self):
        return calculate_hours(self.available, self.consumption)

    def risk_level(self):
        return risk_level(self.remaining_hours())


class Strategy:
    def __init__(self, action_id, name, energy_add_kwh, saving_kwh_per_hour, tradeoff, sector_id):
        self.action_id = action_id
        self.name = name
        self.energy_add_kwh = float(energy_add_kwh)
        self.saving_kwh_per_hour = float(saving_kwh_per_hour)
        self.tradeoff = tradeoff
        self.sector_id = sector_id

    def apply(self, energy, consumption):
        energy += self.energy_add_kwh
        consumption = max(0.0, consumption - self.saving_kwh_per_hour)
        return energy, consumption


class MissionManager:
    MAX_ACTIONS = 4
    TARGET_HOURS = 10

    def __init__(self, resources, strategies, population):
        self.resources = resources
        self.strategies = strategies
        self.population = population
        self.selected_strategies = []
        self.energy = next((r for r in resources if r.resource == "energy"), None)
        if self.energy is None:
            raise ValueError("energy resursu tapılmadı")

    def choose_strategies(self, action_ids):
        if not action_ids:
            raise ValueError("Heç bir strategiya seçilməyib!")
        if len(action_ids) > self.MAX_ACTIONS:
            raise ValueError("Maksimum 4 strategiya seçilə bilər!")
        if len(action_ids) != len(set(action_ids)):
            raise ValueError("Eyni strategiya iki dəfə seçilə bilməz!")
        selected = []
        for action_id in action_ids:
            match = next((s for s in self.strategies if s.action_id == action_id), None)
            if match is None:
                raise ValueError("Yanlış strategiya kodu: " + str(action_id))
            selected.append(match)
        self.selected_strategies = selected
        return self.selected_strategies

    def apply_selected_strategies(self):
        energy, consumption = self.energy.available, self.energy.consumption
        for strategy in self.selected_strategies:
            energy, consumption = strategy.apply(energy, consumption)
        return energy, consumption

    def calculate_colony_hours(self, energy_hours="current"):
        hours = []
        for resource in self.resources:
            if resource is self.energy and energy_hours != "current":
                hours.append(energy_hours)
            else:
                hours.append(resource.remaining_hours())
        finite = [h for h in hours if h is not None]
        return min(finite) if finite else None

    def evaluate(self, action_ids):
        self.choose_strategies(action_ids)
        energy_after, cons_after = self.apply_selected_strategies()
        hours_after = calculate_hours(energy_after, cons_after)
        colony_before = self.calculate_colony_hours()
        colony_after = self.calculate_colony_hours(hours_after)
        ok = colony_after is None or colony_after >= self.TARGET_HOURS
        return {
            "codes": list(action_ids), "actions": list(self.selected_strategies),
            "energy_before": self.energy.available,
            "consumption_before": self.energy.consumption,
            "energy_hours_before": self.energy.remaining_hours(),
            "energy_after": energy_after, "consumption_after": cons_after,
            "energy_hours_after": hours_after,
            "energy_percent_after": energy_after / self.energy.capacity * 100,
            "colony_hours_before": colony_before, "colony_hours_after": colony_after,
            "status": "STABILIZED" if ok else "INSUFFICIENT",
        }