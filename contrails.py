import numpy as np

def daily_forcing(contrail_folder):
    monthly_forcing = []
    for month in range(1, 13):
        filename = f"ATLANTIC_{month:02d}.npz"
        with np.load(contrail_folder / filename) as data:
            monthly_forcing.append(data["ef"])
    return np.concatenate(monthly_forcing)