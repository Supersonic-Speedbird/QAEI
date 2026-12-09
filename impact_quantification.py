import math

population_at_risk = 5.3e9
# FRED
G_US_2006 = 55216
G_US_2026 = 71909
D_2006 = 84.770
D_2020 = 106.230
D_2026 = 134.020
VSL_USD_2006 = 7.4e6
VSL_USD_2026 = VSL_USD_2006 * (G_US_2026 / G_US_2006)**0.7 * (D_2026 / D_2006)

# US EPA 2023
SCC_USD_2026 = 215.0 * D_2026 / D_2020

def pm25_to_morts(delta_pm_ng_m3):
    delta_pm_ug_m3 = delta_pm_ng_m3 / 1000
    baseline_rate = 0.007
    beta = math.log(1.01)
    return population_at_risk * baseline_rate * (math.exp(beta * delta_pm_ug_m3) - 1)

def o3_to_morts(delta_o3_ppbv):
    baseline_rate = 490 / 1000000
    beta = math.log(1.14) / 10
    return population_at_risk * baseline_rate * (math.exp(beta * delta_o3_ppbv) - 1)

def co2e_to_usd(tonnes_co2eq):
    return tonnes_co2eq * SCC_USD_2026

def deaths_to_usd(expected_deaths):
    return expected_deaths * VSL_USD_2026