import dataclasses

MISSING_VALUE = ""


@dataclasses.dataclass
class CarListing:
    url: str = MISSING_VALUE
    location: str = MISSING_VALUE
    price: str = MISSING_VALUE
    make: str = MISSING_VALUE
    fuel_type: str = MISSING_VALUE
    gearbox: str = MISSING_VALUE
    mileage: str = MISSING_VALUE
    engine_power: str = MISSING_VALUE
    model: str = MISSING_VALUE
    year: str = MISSING_VALUE
    engine_capacity: str = MISSING_VALUE  # for electric
    priceEvaluation: str = MISSING_VALUE
    country_origin: str = MISSING_VALUE
    version: str = MISSING_VALUE
    has_vin: str = MISSING_VALUE
    is_imported_car: str = MISSING_VALUE
    has_registration: str = MISSING_VALUE
    generation: str = MISSING_VALUE
    first_registration_year: str = MISSING_VALUE
    engine_code: str = MISSING_VALUE
    transmission: str = MISSING_VALUE
    extra_urban_consumption: str = MISSING_VALUE
    bluetooth_interface: str = MISSING_VALUE
    urban_consumption: str = MISSING_VALUE
    body_type: str = MISSING_VALUE
    co2_emissions: str = MISSING_VALUE
    door_count: str = MISSING_VALUE
    nr_seats: str = MISSING_VALUE
    color: str = MISSING_VALUE
    radio: str = MISSING_VALUE
    hands_free_system: str = MISSING_VALUE
    usb_in: str = MISSING_VALUE
    air_conditioning_type: str = MISSING_VALUE
    upholstery_type: str = MISSING_VALUE
    sport_seats_front: str = MISSING_VALUE
    leather_steering_wheel: str = MISSING_VALUE
    sports_steering_wheel: str = MISSING_VALUE
    steering_wheel_with_radio_operation: str = MISSING_VALUE
    rain_sensor: str = MISSING_VALUE
    power_windows_front: str = MISSING_VALUE
    tinted_rear_windows: str = MISSING_VALUE
    cruisecontrol_type: str = MISSING_VALUE
    door_mirror_electrically_adjustable_in_general: str = MISSING_VALUE
    door_mirrors_heated: str = MISSING_VALUE
    automatic_dimlight_activation: str = MISSING_VALUE
    led_daytime_running_lights: str = MISSING_VALUE
    fog_lamps: str = MISSING_VALUE
    tyre_pressure_control: str = MISSING_VALUE
    power_steering: str = MISSING_VALUE
    alloy_wheels_type: str = MISSING_VALUE
    antilock_brake_system: str = MISSING_VALUE
    esp: str = MISSING_VALUE
    power_assisted_brakes: str = MISSING_VALUE
    driver_airbag: str = MISSING_VALUE
    passenger_airbag: str = MISSING_VALUE
    head_airbags_front: str = MISSING_VALUE
    side_airbag_driver: str = MISSING_VALUE
    side_airbag_driver_and_passenger: str = MISSING_VALUE
    child_seat_fixation: str = MISSING_VALUE
    offer_type: str = MISSING_VALUE
    show_pir: str = MISSING_VALUE

    @classmethod
    def from_dict(cls, data: dict):
        raw_params = data.get("parameters", []) or []
        extracted = {}
        for p in raw_params:
            key = p.get("key")
            if not key:
                continue
            if key in ("country_origin",):
                extracted[key] = p.get("displayValue", MISSING_VALUE)
            else:
                extracted[key] = p.get("value", MISSING_VALUE)

        return cls(
            url=data.get("url", MISSING_VALUE),
            location=f"{data.get('location', {}).get('city', {}).get('name', '')}, {data.get('location', {}).get('region', {}).get('name', '')}".strip(
                ", "
            ),
            price=f"{data.get('price', {}).get('amount', {}).get('value', '')} {data.get('price', {}).get('amount', {}).get('currencyCode', '')}".strip(),
            priceEvaluation=data.get("priceEvaluation", {}).get(
                "indicator", MISSING_VALUE
            ),
            **extracted,
        )

    def to_dict(self):
        return dataclasses.asdict(self)

    def __str__(self):
        return f"{self.make} {self.model} {self.version} {self.year}"

    def to_message(self):
        return (
            f"Car: {self.make} {self.model} {self.version} {self.year} "
            f"Price: {self.price} "
            f"Link: {self.url}"
        )
