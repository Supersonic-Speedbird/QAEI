import argparse
from pathlib import Path
from netCDF4 import Dataset
from advanced_emissions import meem_cruise_nvpm_ei, poll_schumann_mission
from composition import calc_exposure, global_ozone_change_tg, save_surface_map, surface_changes
from contrails import daily_forcing
from emissions import (
    aircraft_and_payload_kg, cruise_fuel_kg, cruise_nox_ei,
    cruise_time_sec, great_circle_distance_km, reference_nox_ei,
    reference_nvpm_ei, sea_level_equivalent_ff,
)
from fuel_map import cell_area_km2, grid_fuel_kg, save_fuelburn_map
from impact_quantification import co2e_to_usd, deaths_to_usd, o3_to_morts, pm25_to_morts

LHR = (51 + 28/60 + 39/3600, -(27/60 + 41/3600))
BOS = (42 + 21/60 + 47/3600, -(71 + 0/60 + 23/3600))

mach = 0.78
# Cruise at 11km
temperature_k = 216.6
pressure_pa = 22631.7
nox_gwp100 = 34.7


def annual_emissions():
    distance = great_circle_distance_km(LHR, BOS)
    seconds = cruise_time_sec(distance, mach, temperature_k)
    aircraft = aircraft_and_payload_kg(97000, 26300, 206, 0.8, 100)
    burn_ratio = cruise_fuel_kg(distance, aircraft, 20, 0.30, 43.2e6) / aircraft
    climb, descent, reserve = 1000, 500, 0.10
    fixed_mass = aircraft + descent + reserve * (climb + descent)
    cruise_burn = fixed_mass * burn_ratio / (1 - reserve * burn_ratio)
    engine_flow = cruise_burn / (2 * seconds)
    reference_flow = sea_level_equivalent_ff(engine_flow, mach, temperature_k, pressure_pa)
    nox_index = cruise_nox_ei(reference_nox_ei(reference_flow), temperature_k, pressure_pa, 0)
    mass_index, number_index = reference_nvpm_ei(reference_flow)
    fuel = cruise_burn * 2 * 365
    return fuel, fuel * 3.16, fuel * nox_index / 1000, (fuel * mass_index / 1e6, fuel * number_index)


def fuel_map(fuel, folder, segment_fuel=None):
    cells = grid_fuel_kg(LHR, BOS, fuel, altitude_m=11000, segment_fuel_kg=segment_fuel)
    horizontal = {}
    for (lat, lon, _), burn in cells.items():
        horizontal[lat, lon] = horizontal.get((lat, lon), 0.0) + burn
    density = {}
    for cell, burn in horizontal.items():
        density[cell] = burn / cell_area_km2(cell[0])
    save_fuelburn_map(density, folder / "Fuelburn.png")


def composition(gc_folder, nox, folder):
    burden = global_ozone_change_tg(gc_folder, nox)
    ozone, pm = surface_changes(gc_folder, nox)
    save_surface_map(gc_folder, ozone, "Surface ozone change | Heathrow-Boston",
                     "Ozone change (pptv)", folder / "Ozone.png")
    save_surface_map(gc_folder, pm, "Surface PM2.5 change | Heathrow-Boston",
                     "PM2.5 change (ng/m3)", folder / "PM.png")
    with Dataset(gc_folder / "Population_2015_c48.nc") as dataset:
        population = dataset["pop"][0]
    return burden, calc_exposure(ozone / 1000, population), calc_exposure(pm, population)


def contrails(folder):
    erf_to_rf = 0.42
    a_earth = 5.10e14
    agwp100_co2 = 8.8e-14
    daily = daily_forcing(folder)
    annual_energy = 2 * daily.sum()
    seconds_per_year = 365.25 * 24 * 3600
    impact = annual_energy * erf_to_rf / (a_earth * seconds_per_year * agwp100_co2) / 1000
    return impact, (daily < 0).mean(), (daily > 0).mean()


def environmental_costs(co2, nox, contrail_impact, ozone_deaths, pm_deaths):
    co2_usd = co2e_to_usd(co2 / 1000)
    nox_usd = co2e_to_usd(nox * nox_gwp100 / 1000)
    contrails_usd = co2e_to_usd(contrail_impact)
    ozone_usd = deaths_to_usd(ozone_deaths)
    pm25_usd = deaths_to_usd(pm_deaths)
    return co2_usd, nox_usd, contrails_usd, ozone_usd, pm25_usd


def saf_comparison(fuel, co2, nox, impact, ozone_exposure, pm_exposure, conventional_cost):
    ozone_deaths = o3_to_morts(0.95 * ozone_exposure)
    pm_deaths = pm25_to_morts(0.95 * pm_exposure)
    costs = environmental_costs(co2, 0.95 * nox, impact, ozone_deaths, pm_deaths)
    avoided = conventional_cost - sum(costs)
    jet_price = 144.61 / 128.38 # IATA Jet Fuel Price Monitor 2026.12.4
    premium = fuel * (2 * jet_price - jet_price)
    return {
        "SAF ozone-attributable deaths": ozone_deaths,
        "SAF PM2.5-attributable deaths": pm_deaths,
        "SAF environmental cost (2026 USD)": sum(costs),
        "Avoided environmental damage (2026 USD)": avoided,
        "Additional fuel expenditure (2026 USD)": premium,
        "Net additional cost of switching (2026 USD)": premium - avoided,
        "Break-even premium (USD/kg)": avoided / fuel,
        "Additional ticket price per passenger (2026 USD)": premium / (206 * 0.8 * 730)
    }


def advanced_particles(fuel, enrichment):
    mass, number = meem_cruise_nvpm_ei(mach, temperature_k, pressure_pa, enrichment)
    return fuel * mass / 1e6, fuel * number


def find_folder(root, name):
    matches = []
    for path in root.rglob(name):
        if path.is_dir():
            matches.append(path)
    return matches[0]


def save_results(folder, required, supporting):
    headings = {
        "Annual fuel burn (kg)": "Annual fuel and emissions",
        "Global ozone mass change (Tg)": "Atmospheric and health impacts",
        "CO2 climate impact (tCO2eq)": "Climate impacts",
        "CO2 environmental cost (2026 USD)": "Environmental costs",
    }
    saf_data = (
        "SAF annual NOx (kg)",
        "SAF annual nvPM number (particles)",
        "SAF global ozone mass change (Tg)",
        "SAF ozone-attributable deaths",
        "SAF PM2.5-attributable deaths",
        "SAF environmental cost (2026 USD)",
        "Avoided environmental damage (2026 USD)",
        "Additional fuel expenditure (2026 USD)",
        "Net additional cost of switching (2026 USD)",
        "Break-even premium (USD/kg)",
        "Additional ticket price per passenger (2026 USD)"
    )
    print(folder.name)
    with (folder / "numerical.dat").open("w", encoding="utf-8") as output:
        output.write(f"{folder.name} | Heathrow-Boston\n")
        for label, value in required.items():
            if label in headings:
                print("\n" + headings[label])
                output.write("\n" + headings[label] + "\n")
            line = f"{label}: {value:.9g}"
            print(line)
            output.write(line + "\n")
        output.write("\nSAF comparison\n")
        for label in saf_data:
            value = supporting[label]
            output.write(f"{label}: {value:.9g}\n")


def calculate_impact():
    parser = argparse.ArgumentParser()
    parser.add_argument("data_directory", type=Path)
    args = parser.parse_args()
    gc = find_folder(args.data_directory, "GC_Output")
    tracks = find_folder(args.data_directory, "QAEI_Contrails")
    basic = Path("Results_Basic")
    advanced = Path("Results_Advanced")
    basic.mkdir(exist_ok=True)
    advanced.mkdir(exist_ok=True)
    fuel, co2, nox, basic_pm = annual_emissions()
    fuel_map(fuel, basic)
    burden, ozone_exposure, pm_exposure = composition(gc, nox, basic)
    impact, cooling, warming = contrails(tracks)
    ozone_deaths = o3_to_morts(ozone_exposure)
    pm_deaths = pm25_to_morts(pm_exposure)
    costs = environmental_costs(co2, nox, impact, ozone_deaths, pm_deaths)
    total = sum(costs)
    co2_usd, nox_usd, contrails_usd, ozone_usd, pm25_usd = costs
    basic_mass, basic_number = basic_pm
    required = {
        "Annual fuel burn (kg)": fuel,
        "Annual CO2 (kg)": co2,
        "Annual NOx (kg)": nox,
        "Annual nvPM mass (kg)": basic_mass,
        "Annual nvPM number (particles)": basic_number,
        "Global ozone mass change (Tg)": burden,
        "Annual ozone-attributable deaths": ozone_deaths,
        "Annual PM2.5-attributable deaths": pm_deaths,
        "CO2 climate impact (tCO2eq)": co2 / 1000,
        "NOx climate impact (tCO2eq)": nox * nox_gwp100 / 1000,
        "Contrail climate impact (tCO2eq)": impact,
        "Flights with net cooling contrails (%)": cooling * 100,
        "Flights with net warming contrails (%)": warming * 100,
        "CO2 environmental cost (2026 USD)": co2_usd,
        "NOx environmental cost (2026 USD)": nox_usd,
        "Contrails environmental cost (2026 USD)": contrails_usd,
        "Ozone environmental cost (2026 USD)": ozone_usd,
        "PM2.5 environmental cost (2026 USD)": pm25_usd,
        "Total environmental cost (2026 USD)": total,
    }
    report = saf_comparison(fuel, co2, nox, impact, ozone_exposure, pm_exposure, total)
    report["SAF annual NOx (kg)"] = 0.95 * nox
    report["SAF global ozone mass change (Tg)"] = 0.95 * burden
    report["SAF annual nvPM number (particles)"] = 0.5 * basic_number
    save_results(basic, required, report)
    distance = great_circle_distance_km(LHR, BOS)
    seconds = cruise_time_sec(distance, mach, temperature_k)
    aircraft = aircraft_and_payload_kg(97000, 26300, 206, 0.8, 100)
    burns = poll_schumann_mission(aircraft, seconds, mach, temperature_k)
    fuel = float(burns.sum()) * 730
    co2 = fuel * 3.16
    nox = 0.0
    for burn in burns:
        engine_flow = float(burn) / (seconds / len(burns)) / 2
        reference_flow = sea_level_equivalent_ff(engine_flow, mach, temperature_k, pressure_pa)
        ei = cruise_nox_ei(reference_nox_ei(reference_flow), temperature_k, pressure_pa, 0)
        nox += float(burn) * ei / 1000 * 730
    annual_segments = 365 * (burns + burns[::-1])
    fuel_map(fuel, advanced, annual_segments)
    burden, ozone_exposure, pm_exposure = composition(gc, nox, advanced)
    ozone_deaths = o3_to_morts(ozone_exposure)
    pm_deaths = pm25_to_morts(pm_exposure)
    costs = environmental_costs(co2, nox, impact, ozone_deaths, pm_deaths)
    total = sum(costs)
    co2_usd, nox_usd, contrails_usd, ozone_usd, pm25_usd = costs
    advanced_results = required.copy()
    advanced_results.update({
        "Annual fuel burn (kg)": fuel,
        "Annual CO2 (kg)": co2,
        "Annual NOx (kg)": nox,
        "Global ozone mass change (Tg)": burden,
        "Annual ozone-attributable deaths": ozone_deaths,
        "Annual PM2.5-attributable deaths": pm_deaths,
        "CO2 climate impact (tCO2eq)": co2 / 1000,
        "NOx climate impact (tCO2eq)": nox * nox_gwp100 / 1000,
        "Total environmental cost (2026 USD)": total,
    })
    advanced_results["CO2 environmental cost (2026 USD)"] = co2_usd
    advanced_results["NOx environmental cost (2026 USD)"] = nox_usd
    advanced_results["Contrails environmental cost (2026 USD)"] = contrails_usd
    advanced_results["Ozone environmental cost (2026 USD)"] = ozone_usd
    advanced_results["PM2.5 environmental cost (2026 USD)"] = pm25_usd
    advanced_report = saf_comparison(fuel, co2, nox, impact, ozone_exposure, pm_exposure, total)
    advanced_report["SAF annual NOx (kg)"] = 0.95 * nox
    advanced_report["SAF global ozone mass change (Tg)"] = 0.95 * burden
    mass, number = advanced_particles(fuel, 1.1)
    advanced_results["Annual nvPM mass (kg)"] = mass
    advanced_results["Annual nvPM number (particles)"] = number
    advanced_report["SAF annual nvPM number (particles)"] = 0.5 * number
    save_results(advanced, advanced_results, advanced_report)


if __name__ == "__main__":
    calculate_impact()