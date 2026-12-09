import math
import numpy as np
from pycontrails.models.ps_model import PSFlight

thrust_fractions = (0.07, 0.30, 0.85, 1.00)
fuel_flow_kg_s = (0.099, 0.279, 0.839, 1.023)
nvpm_mass_mg_kg = (2.7, 0.4, 31.4, 37.7)
nvpm_number_per_kg = (3.25e14, 4.07e13, 4.01e14, 3.12e14)
overall_pressure_ratio = 38.1

# Poll-Schumann
# Data from pycontrails
def poll_schumann_mission(aircraft_mass_kg, seconds, mach, temperature_k, altitude_m=11000, segments=1000):
    model = PSFlight()
    speed = mach * math.sqrt(1.4 * 287.05 * temperature_k)
    dt = seconds / segments
    def flow(mass):
        result = model.calculate_aircraft_performance(
            aircraft_type="A21N",
            altitude_ft=np.array([altitude_m / 0.3048]),
            air_temperature=np.array([temperature_k]),
            time=None, true_airspeed=np.array([speed]),
            aircraft_mass=np.array([mass]),
            engine_efficiency=None, fuel_flow=None, thrust=None,
            q_fuel=43.2e6,
            correct_fuel_flow=model.params["correct_fuel_flow"],
            engine_deterioration_factor=model.params["engine_deterioration_factor"],
        )
        value = float(result.fuel_flow[0])
        return value
    estimate = flow(aircraft_mass_kg) * seconds
    for iteration in range(30):
        reserve = 0.10 * (1000 + estimate + 500)
        mass = aircraft_mass_kg + estimate + 500 + reserve
        burns = []
        for segment in range(segments):
            midpoint_mass = mass - flow(mass) * dt / 2
            burn = flow(midpoint_mass) * dt
            mass -= burn
            burns.append(burn)
        total = sum(burns)
        if abs(total - estimate) < 0.001:
            return np.array(burns)
        estimate = total


# MEEM
def meem_ground_reference(mach, temperature_k, pressure_pa):
    gamma = 1.4
    compressor_efficiency = 0.88
    cruise_pressure_coefficient = 0.95
    ground_temperature_k = 288.15
    ground_pressure_pa = 101325.0

    # Step 1: In Flight Thermodynamic Conditions.
    ram_factor = 1 + (gamma - 1) * mach**2 / 2
    total_temperature_k = temperature_k * ram_factor
    total_pressure_pa = pressure_pa * ram_factor ** (gamma / (gamma - 1))
    cruise_pressure_ratio = 1 + cruise_pressure_coefficient * (overall_pressure_ratio - 1)
    cruise_p3_pa = total_pressure_pa * cruise_pressure_ratio
    cruise_t3_k = total_temperature_k * (1 + (cruise_pressure_ratio ** ((gamma - 1) / gamma) - 1) / compressor_efficiency)

    # Step 2: Estimation of Ground Reference Conditions.
    ground_pressure_ratio = (1 + compressor_efficiency * (cruise_t3_k / ground_temperature_k - 1)) ** (gamma / (gamma - 1))
    ground_p3_pa = ground_pressure_pa * ground_pressure_ratio
    ground_thrust = (ground_pressure_ratio - 1) / (overall_pressure_ratio - 1)
    return cruise_t3_k, cruise_p3_pa, ground_p3_pa, ground_thrust

def ground_reference_nvpm_ei(thrust_fraction):
    # Step 3 - Interpolation
    mass_ei = np.interp(thrust_fraction, thrust_fractions, nvpm_mass_mg_kg)
    number_ei = np.interp(thrust_fraction, thrust_fractions, nvpm_number_per_kg)
    return float(mass_ei), float(number_ei)

def meem_cruise_nvpm_ei(mach, temperature_k, pressure_pa, enrichment_factor=1.1):
    _, cruise_p3_pa, ground_p3_pa, ground_thrust = meem_ground_reference(mach, temperature_k, pressure_pa)

    # Step4 - Ground to Flight Transposition
    ground_mass_ei, ground_number_ei = ground_reference_nvpm_ei(ground_thrust)
    pressure_factor = (cruise_p3_pa / ground_p3_pa)**1.35
    cruise_mass_ei = ground_mass_ei * pressure_factor * enrichment_factor**2.5
    cruise_number_ei = cruise_mass_ei * (ground_number_ei / ground_mass_ei)

    return cruise_mass_ei, cruise_number_ei