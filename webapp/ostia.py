from datetime import datetime, timedelta
from netCDF4 import Dataset, num2date
from slider import Slider
from math import nan
import numpy as np
import pickle
import json
import os

from pathlib import Path

def configuration():

    return {
        "dataset_file": os.environ["DATASET_NC"],
        "climatology_file": os.environ["CLIMATOLOGY_NC"],
        "color_range": json.loads(os.environ["COLOR_RANGE"]),
        "coastline_file": os.environ["COASTLINE_FILE"],
        "bathymetry_file": os.environ["BATHYMETRY_FILE"],
        "longitude_markers": json.loads(os.environ["LONGITUDE_MARKERS"]),
        "latitude_markers": json.loads(os.environ["LATITUDE_MARKERS"]),
        "name_markers": json.loads(os.environ["NAME_MARKERS"]),
        "yaxis_range": json.loads(os.environ["YAXIS_RANGE"]),
    }

def get_ostia_times():
    ''' Get list of available times in SST database for the calendar widgets '''

    config = configuration()

    # Local historical database 
    data_dir = Path("/data/netcdf")
    filename = config["dataset_file"]
    nc_path = data_dir / filename

    with Dataset(nc_path, 'r') as nc:
        # Read time
        time = num2date(nc.variables['time'][:], nc.variables['time'].units)
        # Conver to datetime 
        time = [datetime(i.year, i.month, i.day) for i in time]

    return time[-1].strftime('%Y-%m-%d'), time

def OSTIA(date, request):
    ''' Read SST local database for user-selected date '''

    datestr = date

    date = datetime.strptime(date, '%Y-%m-%d')

    config = configuration()

    data_dir = Path("/data/netcdf")

    if not request == 'sst':
        # Read climatology
        clim  = climatology(data_dir / config["climatology_file"])

    with Dataset(data_dir / config["dataset_file"], 'r') as nc:
        # Read coordinates
        lon, lat = nc.variables['longitude'][:], nc.variables['latitude'][:]
        # Read time
        time = num2date(nc.variables['time'][:], nc.variables['time'].units)
        # Convert time to datetime
        time = np.array([datetime(i.year, i.month, i.day) for i in time])
        # Find time index of requested date
        w = np.argmin(abs(time - date))
        if not np.equal(time[w], date):
            raise RuntimeError(f'Could not find requested date in SST database {datestr}')

        # Read SST for requested date. Convert to Celsius
        SST = nc.variables['analysed_sst'][w, :, :] - 273.15

        if request == 'mhw':
            sstmhw = nc.variables['analysed_sst'][w-4:w+1, :, :] - 273.15

    SST = SST.filled(nan)

    if not request == 'sst':
        # Calculate SST anomalies
        ANM = Anomalies(date, SST, clim)

    if request == 'mhw':
        # Get Marine Heat Wave intensity
        marineHeatWaves = MarineHeatWaves(date, clim, sstmhw, ANM)

    # Fix data type
    lon, lat = np.round(lon.astype(np.float64), 3), np.round(lat.astype(np.float64), 3)
    SST = np.round(SST.astype(np.float64), 1)

    # Get buoy locations
    x_buoy, y_buoy, name_buoy = config["longitude_markers"], \
            config["latitude_markers"], \
            config["name_markers"]

    # Read coastline
    with open(config["coastline_file"], 'rb') as f:
        coast = pickle.load(f)
        x_coast, y_coast = coast['longitude'], coast['latitude']

    # Read contour
    with open(config["bathymetry_file"], 'rb') as f:
        bathymetry = pickle.load(f)
        x_bathy, y_bathy = bathymetry['longitude'], bathymetry['latitude']

    if request == 'sst':
        vmin, vmax = config["color_range"]
        colorscale = 'Portland'
        tickvals = np.arange(vmin, vmax+1).tolist()
        contours=dict(start=vmin, end=vmax, size=1)
        fig = Slider(lon, lat, date, SST, (x_coast, y_coast), (x_buoy, y_buoy, name_buoy),
            (x_bathy, y_bathy), colorscale, tickvals, contours)

    elif request == 'anm':
        colorscale = 'RdBu_r'
        tickvals = [-3, -2, -1, 0, 1, 2, 3]
        contours=dict(start=-3, end=3, size=.25)
        fig = Slider(lon, lat, date, ANM, (x_coast, y_coast), (x_buoy, y_buoy, name_buoy),
            (x_bathy, y_bathy), colorscale, tickvals, contours)

    elif request == 'mhw':
        colorscale = 'Reds'
        tickvals = [0, 1, 2, 3]
        contours=dict(start=0, end=3, size=.25)
        fig = Slider(lon, lat, date, marineHeatWaves, (x_coast, y_coast), (x_buoy, y_buoy, name_buoy),
            (x_bathy, y_bathy), colorscale, tickvals, contours)

    return fig, time.tolist()
    
def climatology(file):
    ''' Read climatology from NetCDF file '''
       
    with Dataset(file, 'r') as nc:
        time = nc.variables['time'][:]
        # Read seasonal cycle (climatology)
        seas = nc.variables['seas'][:]
        # Read 90-th percentile (MHW threshold)
        pc90 = nc.variables['PCT90'][:]

    return time, seas, pc90

def Anomalies(t, sst, clim):
    ''' Calculate sea surface temperature anomalies '''

    time_c, seas, pc90 = clim # Climatology

    DOY = min(t.timetuple().tm_yday, 365) # Get day of year

    i = np.where(time_c == DOY)[0][0] # Time index in climatology

    ANM = sst - seas[i, :, :] # Calculate anomaly

    return np.round(ANM.astype(np.float64), 1)

def MarineHeatWaves(t, clm, SST, ANM):
    
    time_c, seas, pc90 = clm # Climatology
    # Mask land masses
    SST = SST.filled(nan)

    for i in range(5):
        j = i + 1
        # Check temperature j days before 
        sst = SST[-j, :, :]
        # Get date i days ago
        time = t - timedelta(days=i)
        # Get day of year...
        DOY = min(time.timetuple().tm_yday, 365)
        # ... to know time index in climatlogy...
        idx = np.where(time_c == DOY)[0][0]
        # ... and compare temperature against PCT.90
        w = sst > pc90[idx, :, :]
        # Mask anomalies where SST is below PCT. 90 (no MHW) 
        ANM[w == 0] = np.nan
    
    ANM[np.isnan(ANM)] = 0.0 

    return np.round(ANM.astype(np.float64), 1)
