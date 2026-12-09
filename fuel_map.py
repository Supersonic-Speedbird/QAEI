import math
import cartopy.crs as ccrs
import matplotlib.pyplot as plt
import numpy as np

def route_point(origin, destination, fraction):
    lat1, lon1 = map(math.radians, origin)
    lat2, lon2 = map(math.radians, destination)
    def unit_vector(lat, lon):
        return (math.cos(lat) * math.cos(lon),
                math.cos(lat) * math.sin(lon),
                math.sin(lat))
    start = unit_vector(lat1, lon1)
    end = unit_vector(lat2, lon2)
    dot = sum(a * b for a, b in zip(start, end))
    angle = math.acos(max(-1.0, min(1.0, dot)))
    start_weight = math.sin((1 - fraction) * angle) / math.sin(angle)
    end_weight = math.sin(fraction * angle) / math.sin(angle)
    x, y, z = (start_weight * a + end_weight * b for a, b in zip(start, end))
    lat = math.degrees(math.atan2(z, math.hypot(x, y)))
    lon = math.degrees(math.atan2(y, x))
    return lat, lon

def grid_fuel_kg(origin, destination, annual_fuel_kg, segments=1000, *, altitude_m=11000, segment_fuel_kg=None):
    fuel_by_cell = {}
    if segment_fuel_kg is None:
        segment_fuel_kg = np.full(segments, annual_fuel_kg / segments)
    else:
        segment_fuel_kg = np.asarray(segment_fuel_kg, dtype=float)
        segments = len(segment_fuel_kg)
    altitude_bin_m = 100 * math.floor(altitude_m / 100)
    for i in range(segments):
        fraction = (i + 0.5) / segments
        lat, lon = route_point(origin, destination, fraction)
        cell = (math.floor(lat), math.floor(lon), altitude_bin_m)
        fuel_by_cell[cell] = fuel_by_cell.get(cell, 0.0) + segment_fuel_kg[i]
    return fuel_by_cell

def cell_area_km2(south_lat_deg):
    r_earth = 6371.0
    south = math.radians(south_lat_deg)
    north = math.radians(south_lat_deg + 1)
    width = math.radians(1)
    return r_earth**2 * width * (math.sin(north) - math.sin(south))

def save_fuelburn_map(fuel_kg_per_km2, output_path):
    grid = np.zeros((180, 360))
    for (south_lat, west_lon), density in fuel_kg_per_km2.items():
        grid[south_lat + 90, west_lon + 180] = density
    lons = np.arange(-180, 181)
    lats = np.arange(-90, 91)
    f, ax = plt.subplots(
        1, 1, figsize=(8, 8),
        subplot_kw={'projection': ccrs.PlateCarree()}
    )
    im = ax.pcolormesh(lons, lats, np.ma.masked_equal(grid, 0))
    im.set_cmap('Reds')
    im.set_clim(0, np.max(grid))
    cb = plt.colorbar(im, ax=ax, orientation='horizontal')
    cb.set_label('Annual cruise fuel burn (kg/km2)')
    ax.coastlines()
    ax.set_global()
    ax.set_title('Annual cruise fuel burn | Heathrow-Boston')
    f.savefig(output_path, dpi=200)
    plt.close(f)