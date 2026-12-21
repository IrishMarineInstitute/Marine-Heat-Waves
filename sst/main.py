#!/usr/bin/env python3

from anomalies import Anomalies
from MHW import MarineHeatWaves
from ostia import OSTIA
from slider import Slider
from netCDF4 import Dataset
import numpy as np
import pickle
import json

from pathlib import Path

import os

from log import set_logger, now
logger = set_logger()

def configuration():
    """Read configuration from environment variables."""

    return {
        "climatology_file": os.environ["CLIMATOLOGY_NC"],
        "coastline_file": os.environ["COASTLINE_FILE"],
        "bathymetry_file": os.environ["BATHYMETRY_FILE"],
        "longitude_markers": json.loads(os.environ["LONGITUDE_MARKERS"]),
        "latitude_markers": json.loads(os.environ["LATITUDE_MARKERS"]),
        "name_markers": json.loads(os.environ["NAME_MARKERS"]),
        "color_range": json.loads(os.environ["COLOR_RANGE"]),
    }

def main():

    config = configuration()

    # Get buoy locations
    x_buoy, y_buoy, name_buoy = config["longitude_markers"], \
            config["latitude_markers"], \
            config["name_markers"]

    # Read coastline
    with open(config["coastline_file"], 'rb') as f:
        coast = pickle.load(f)
        x_coast, y_coast = coast["longitude"], coast["latitude"]

    # Read contour
    with open(config["bathymetry_file"], 'rb') as f:
        bathymetry = pickle.load(f)
        x_bathy, y_bathy = bathymetry['longitude'], bathymetry['latitude']

    # Read climatology
    data_dir = Path("/data/netcdf") 
    filename = config["climatology_file"]
    nc_path = data_dir / filename
    time_c, seas, pc90 = climatology(nc_path) 

    # Download sea surface temperature
    lon, lat, time, SST = OSTIA()

    # Calculate SST anomalies
    sst_data = (time, SST)
    clm = (time_c, seas, pc90)
    ANM = Anomalies(sst_data, clm)

    # Get Marine Heat Wave intensity
    marineHeatWaves = MarineHeatWaves(clm)

    # Fix data type
    lon, lat = np.round(lon.astype(np.float64), 3), np.round(lat.astype(np.float64), 3)
    SST, ANM = np.round(SST.astype(np.float64), 1), np.round(ANM.astype(np.float64), 1)
    marineHeatWaves = np.round(marineHeatWaves.astype(np.float64), 1)

    # Create SST figure
    vmin, vmax = config["color_range"]
    logger.info(f'{now()} CREATING SEA SURFACE TEMPERATURE FIGURE...')
    colorscale = 'Portland'
    tickvals = np.arange(vmin, vmax+1).tolist()
    contours=dict(start=vmin, end=vmax, size=1)

    try:
        sst = Slider(lon, lat, time, SST, (x_coast, y_coast), (x_buoy, y_buoy, name_buoy),
            (x_bathy, y_bathy), colorscale, tickvals, contours)
    except Exception as e:
        logger.critical(e, exc_info=True)
        raise

    # Create anomalies figure
    logger.info(f'{now()} CREATING ANOMALIES FIGURE...')
    colorscale = 'RdBu_r'
    tickvals = [-3, -2, -1, 0, 1, 2, 3]
    contours=dict(start=-3, end=3, size=.25)
    try:
        anm = Slider(lon, lat, time, ANM, (x_coast, y_coast), (x_buoy, y_buoy, name_buoy),
            (x_bathy, y_bathy), colorscale, tickvals, contours)
    except Exception as e:
        logger.critical(e, exc_info=True)
        raise

    # Create MHW figure
    logger.info(f'{now()} CREATING MHW FIGURE...')
    colorscale = 'Reds'
    tickvals = [0, 1, 2, 3]
    contours=dict(start=0, end=3, size=.25)
    try:
        mhw = Slider(lon, lat, time, marineHeatWaves, (x_coast, y_coast), (x_buoy, y_buoy, name_buoy),
            (x_bathy, y_bathy), colorscale, tickvals, contours)
    except Exception as e:
        logger.critical(e, exc_info=True)
        raise

    # Export figures to file
    logger.info(f'{now()} EXPORTING FIGURES TO FILES...')
    with open('/data/SST.pkl', 'wb') as f:
        pickle.dump({'SST': sst}, f)
    with open('/data/ANM.pkl', 'wb') as f:
        pickle.dump({'ANM': anm}, f)
    with open('/data/MHW.pkl', 'wb') as f:
        pickle.dump({'MHW': mhw}, f)

    logger.info(f'{now()} FINISHED...')

def climatology(file):
    ''' Read climatology from NetCDF file '''
       
    with Dataset(file, 'r') as nc:
        time = nc.variables['time'][:]
        # Read seasonal cycle (climatology)
        seas = nc.variables['seas'][:]
        # Read 90-th percentile (MHW threshold)
        pc90 = nc.variables['PCT90'][:]

    return time, seas, pc90


if __name__ == '__main__':
    try:
        main()

    except Exception as e:
        logger.exception(
            f"{now()} Fatal error: {e}"
        )
