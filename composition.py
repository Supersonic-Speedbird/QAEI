import xarray as xr
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
from pathlib import Path

def global_ozone_change_tg(gc_folder, annual_nox_kg):
    scale = annual_nox_kg / 28100000
    with np.load(gc_folder / "atlantic_data_v2.npz") as atlantic:
        ozone_case_kg = atlantic["mean_global_O3"].astype(float)
    with np.load(gc_folder / "base_data_v2.npz") as baseline:
        ozone_base_kg = baseline["mean_global_O3"].astype(float)
    reference_change_kg = (ozone_case_kg - ozone_base_kg).sum()
    return reference_change_kg * scale / 1e9

def surface_changes(gc_folder, annual_nox_kg):
    scale = annual_nox_kg / 28100000
    with (
        np.load(gc_folder / "atlantic_data_v2.npz") as atlantic,
        np.load(gc_folder / "base_data_v2.npz") as baseline,
    ):
        ozone_difference = atlantic["mean_sfc_O3"].astype(float) - baseline["mean_sfc_O3"].astype(float)
        pm_difference = atlantic["mean_sfc_PM"].astype(float) - baseline["mean_sfc_PM"].astype(float)
    ozone_pptv = ozone_difference * scale * 1e12
    pm_ng_m3 = pm_difference * scale * 1e3
    return ozone_pptv, pm_ng_m3

# From Appendix C
def plot_sfc_cs(grid_data,plot_data,label: str = 'Data'):
    # grid_data should be an xarray dataset, and can be created by running
    #    grid_data = xr.open_dataset('GC_Output/c48_grid.nc')
    # plot_data must have dimensions [6, N, N] where N is the resolution of
    # the cubed-sphere grid (usually 48, a.k.a. a C48 grid)
    # label is optional
    cs_lons = grid_data['lon'].values
    cs_lats = grid_data['lat'].values
    # Generate a set of axes using a geographical projection
    f, ax = plt.subplots(1,1,figsize=(8,8),subplot_kw={'projection': ccrs.PlateCarree()})
    # Prepare to store the result of plotting each of the six faces
    im_vec = []
    clim = [np.inf,-np.inf]
    # Iterate over the six faces
    for i_f in range(6):
        # Plot just the data on this face, using this face's lat/lon data
        im = ax.pcolormesh(cs_lons[i_f,...],cs_lats[i_f,...],plot_data[i_f,...])
        im_vec.append(im)
        # If necessary, expand the color bar limits based on what was on this face
        im_clim = im.get_clim()
        clim[0] = min(clim[0],im_clim[0])
        clim[1] = max(clim[1],im_clim[1])
    # Make the color limits symmetrical
    clim = np.array([-1,1]) * np.max(np.abs(clim))
    # Update the color limits (and colormap) on each of the six faces
    for im in im_vec:
        im.set_cmap('RdBu_r')
        im.set_clim(clim)
    cb = plt.colorbar(im,ax=ax,orientation='horizontal')
    cb.set_label(label)
    ax.coastlines()
    return f, ax, im_vec, cb

def save_surface_map(gc_folder, values, title, units, output_path):
    with xr.open_dataset(gc_folder / "c48_grid.nc4") as grid_data:
        fig, ax, _, _ = plot_sfc_cs(grid_data, values, label=units)
        ax.set_title(title)
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=200, bbox_inches="tight")
        plt.close(fig)

def calc_exposure(concentration_change, population):
    return float(np.sum(concentration_change * population) / np.sum(population))