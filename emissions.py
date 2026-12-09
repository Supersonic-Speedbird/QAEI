import math

r_earth = 6371.0

def great_circle_distance_km(origin, destination):
    lat1, lon1 = map(math.radians, origin)
    lat2, lon2 = map(math.radians, destination)
    half_dlat = (lat2 - lat1) / 2.0
    half_dlng = (lon2 - lon1) / 2.0
    a = (math.sin(half_dlat)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(half_dlng)**2)
    c_angle = 2 * math.asin(math.sqrt(a))
    return r_earth * c_angle

def cruise_time_sec(distance_km, mach, temperature_k):
    speed_of_sound_ms = math.sqrt(1.4 * 287.05 * temperature_k)
    cruise_speed_ms = speed_of_sound_ms * mach
    return distance_km * 1000 / cruise_speed_ms

def cruise_fuel_kg(distance_km, end_mass_kg, l2d, efficiency, LHV_jkg):
    distance_m = distance_km * 1000
    exponent = 9.81 * distance_m / (l2d * efficiency * LHV_jkg)
    return end_mass_kg * (math.exp(exponent) - 1)

def aircraft_and_payload_kg(MTOW_kg, fuel_capacity_kg, seats, load_factor, mass_per_pax_kg):
    full_payload_kg = seats * mass_per_pax_kg
    OEW_kg = MTOW_kg - full_payload_kg - fuel_capacity_kg
    operation_payload_kg = full_payload_kg * load_factor
    return OEW_kg + operation_payload_kg

# BFFM2
def sea_level_equivalent_ff(cruise_ff_kg_s, mach, temperature_k, pressure_pa):
    theta = temperature_k / 288.15
    delta = pressure_pa / 101325
    return cruise_ff_kg_s * theta ** 3.8 / delta * math.exp(0.2 * mach ** 2)

def reference_nox_ei(reference_ff_kg_s):
    approach_ff = 0.279 * 1.020
    climb_ff = 0.839 * 1.013
    approach_ei = 10.79
    climb_ei = 22.01
    fraction = math.log(reference_ff_kg_s / approach_ff) / math.log(climb_ff / approach_ff)
    return approach_ei * (climb_ei / approach_ei) ** fraction

def cruise_nox_ei(reference_ei, temperature_k, pressure_pa, q):
    theta = temperature_k / 288.15
    delta = pressure_pa / 101325
    pressure_temp_factor = math.sqrt(delta ** 1.02 / theta ** 3.3)
    humidity_factor = math.exp(-19.0 * (q - 0.0063))
    return reference_ei * pressure_temp_factor * humidity_factor

def reference_nvpm_ei(reference_ff_kg_s):
    approach_ff = 0.279 * 1.020
    climb_ff = 0.839 * 1.013
    fraction = math.log(reference_ff_kg_s / approach_ff) / math.log(climb_ff / approach_ff)
    mass_ei_mg_kg = 0.4 * (31.4 / 0.4) ** fraction
    number_ei_per_kg = 4.07e13 * (4.01e14 / 4.07e13) ** fraction
    return mass_ei_mg_kg, number_ei_per_kg
