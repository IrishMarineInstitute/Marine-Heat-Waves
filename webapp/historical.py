from netCDF4 import Dataset, num2date
from datetime import datetime, timedelta, date
import plotly.graph_objects as go
from mhw import detect
import plotly
import numpy as np
import json
import glob
import os

from pathlib import Path
import pandas as pd

config = {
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

def plot_mhw(longitude, latitude, time, SST, years, climatology, PCT10, PCT90, min_y, max_y,
        idates=None, edates=None, idatesCold=None, edatesCold=None, buoy=None):
    ''' Plot figure '''
            
    fig = go.Figure()
    
    # Plot buoy data, if needed 
    if buoy is not None:
        buoyY, timeByYear, insitu, buoyname = buoy
        for year, t, temp in zip(buoyY, timeByYear, insitu):
            temp[temp > max_y] = np.nan # Mask abnormal values
            temp[temp < min_y] = np.nan # Mask abnormal values
            visible = [True if year == buoyY[-1] else False][0]
            fig.add_trace(go.Scatter(
                          name=f'Buoy {year}', showlegend=True, visible=visible,
                          mode="lines", x=t, y=temp,
                          line=dict(width=1.5, color='#0000ff')
                      ))
    else:
        buoyname = ''
   
    if SST:
        for year, sst in zip(years, SST):
            # Plot SST (gray, always seen regardless of the slider position)
            fig.add_trace(go.Scatter(
                          name=str(year), hoverinfo="none",
                          mode="lines", x=time, y=sst, showlegend=False,
                          line=dict(width=0.5, color='#808080')
                      ))        
             
            visible = [True if year == years[-1] else False][0]
            # Plot SST (black, only one per year, updates depending on the slider)
            fig.add_trace(go.Scatter(
                          name=f'Satellite {year}', showlegend=True, visible=visible,
                          mode="lines", x=time, y=sst,
                          line=dict(width=1.5, color='#000000')
                      ))
    
    # Plot seasonal cycle
    fig.add_trace(go.Scatter(
                  name="climatology", showlegend=True,
                  mode="lines", x=time, y=climatology,
                  line=dict(width=1.5, color='#008000')
              ))
    
    # Plot PCT. 10
    fig.add_trace(go.Scatter(
                  name="PCT. 10", showlegend=True,
                  mode="lines", x=time, y=PCT10,
                  line=dict(width=1.5, color='#00ffff')
              ))
    
    # Plot PCT. 90
    fig.add_trace(go.Scatter(
                  name="PCT. 90", showlegend=True,
                  mode="lines", x=time, y=PCT90,
                  line=dict(width=1.5, color='#ff0000')
              ))
    
    if idates is not None:
        # Plot MHWs
        for i, (t0, t1) in enumerate(zip(idates, edates)):
            t0, t1 = datetime.strptime(t0, '%Y-%m-%d'), datetime.strptime(t1, '%Y-%m-%d')
            year0, year1 = t0.year, t1.year
            # Get MHW dates as strings
            str0 = (t0-timedelta(hours=24)).strftime('2020-%m-%d')
            str1 = t1.strftime('2020-%m-%d')
            
            visible = [True if year1 == years[-1] else False][0]
            if year0 == year1:             
                fig.add_trace(go.Scatter(
                    name=f'MHW-{year0}-{i}', showlegend=False, visible=visible,
                    x=[str0, str0, str1, str1, str0],
                    y=[min_y-1, max_y+1, max_y+1, min_y-1, min_y-1],
                    fill="toself", fillcolor='rgba(220, 20, 60, 0.25)',
                    line=dict(width=0.25, color='rgba(220, 20, 60, 0.25)')))
                
            elif year1 - year0 == 1:
                fig.add_trace(go.Scatter(
                    name=f'MHW-{year0}-{i}', showlegend=False, visible=False,
                    x=[str0, str0, f'2020-12-31', f'2020-12-31', str0],
                    y=[min_y-1, max_y+1, max_y+1, min_y-1, min_y-1],
                    fill="toself", fillcolor='rgba(220, 20, 60, 0.25)',
                    line=dict(width=0.25, color='rgba(220, 20, 60, 0.25)')))
                
                fig.add_trace(go.Scatter(
                    name=f'MHW-{year1}-{i}', showlegend=False, visible=visible,
                    x=[f'2020-01-01', f'2020-01-01', str1, str1, f'2020-01-01'],
                    y=[min_y-1, max_y+1, max_y+1, min_y-1, min_y-1],
                    fill="toself", fillcolor='rgba(220, 20, 60, 0.25)',
                    line=dict(width=0.25, color='rgba(220, 20, 60, 0.25)')))
            
            else:
                raise RuntimeError('Marine Heat Wave spanning multiple years???')        
    
    if idatesCold is not None:
        # Plot MHWs
        for i, (t0, t1) in enumerate(zip(idatesCold, edatesCold)):
            t0, t1 = datetime.strptime(t0, '%Y-%m-%d'), datetime.strptime(t1, '%Y-%m-%d')
            year0, year1 = t0.year, t1.year
            # Get MHW dates as strings
            str0 = (t0-timedelta(hours=24)).strftime('2020-%m-%d')
            str1 = t1.strftime('2020-%m-%d')
            
            visible = [True if year1 == years[-1] else False][0]
            if year0 == year1:             
                fig.add_trace(go.Scatter(
                    name=f'CS-{year0}-{i}', showlegend=False, visible=visible,
                    x=[str0, str0, str1, str1, str0],
                    y=[min_y-1, max_y+1, max_y+1, min_y-1, min_y-1],
                    fill="toself", fillcolor='rgba(0, 123, 167, 0.25)',
                    line=dict(width=0.25, color='rgba(0, 123, 167, 0.25)')))
                
            elif year1 - year0 == 1:
                fig.add_trace(go.Scatter(
                    name=f'CS-{year0}-{i}', showlegend=False, visible=False,
                    x=[str0, str0, f'2020-12-31', f'2020-12-31', str0],
                    y=[min_y-1, max_y+1, max_y+1, min_y-1, min_y-1],
                    fill="toself", fillcolor='rgba(0, 123, 167, 0.25)',
                    line=dict(width=0.25, color='rgba(0, 123, 167, 0.25)')))
                
                fig.add_trace(go.Scatter(
                    name=f'CS-{year1}-{i}', showlegend=False, visible=visible,
                    x=[f'2020-01-01', f'2020-01-01', str1, str1, f'2020-01-01'],
                    y=[min_y-1, max_y+1, max_y+1, min_y-1, min_y-1],
                    fill="toself", fillcolor='rgba(0, 123, 167, 0.25)',
                    line=dict(width=0.25, color='rgba(0, 123, 167, 0.25)')))
            
            else:
                raise RuntimeError('Cold Spell spanning multiple years???')        
    
    fig.update_layout(title=f'OSTIA SST %.3fºN %.3fºW %s' % (latitude, abs(longitude), buoyname),
                      title_x=0.5,
                      font=dict(family="Calibri", size=18),
                      yaxis_title='°C',
                      yaxis_tickformat='.1f',
                      xaxis_tickvals=[f'2020-%02d-01' % M for M in range(1, 13)],
                      xaxis_tickformat='%B',
                      xaxis_range=[time[0], time[-1]],
                      yaxis_range=[min_y, max_y],
                      )
    
    # Create and add slider
    steps = []
    for i in years:
        # Show all traces
        step = dict(
            method='restyle',
            args=['visible', [True] * len(fig.data)],
            label=str(i),
        )
        
        for j, trace in enumerate(fig.data):
            name = trace.name
            if name.startswith('B') and int(name[-4::]) != i:
                step['args'][1][j] = False
            if name.startswith('S') and int(name[-4::]) != i:
                step['args'][1][j] = False
            if name.startswith('MHW-') and int(name[4:8]) != i:
                step['args'][1][j] = False
            if name.startswith('CS-') and int(name[3:7]) != i:
                step['args'][1][j] = False
    
        # Add step to step list
        steps.append(step)

    sliders = [dict(
        active=len(years)-1,
        currentvalue={"prefix": "", "xanchor": "center"},
        pad={"t": 15},
        steps=steps
    )]

    fig.update_layout(
        sliders=sliders
    )
       
    fig = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
    
    return fig

def cleancsv():
    ''' Remove old CSV files from temporary folder '''

    files = glob.glob('/tmp/*.csv')
    if len(files) > 100:
        for f in files:
            os.remove(f)

def sst2csv(lon, lat, time, sst):
    ''' Write CSV of SST time series '''

    # Set CSV file name
    filename = f'/tmp/csv-sst-%.3fN-%.3fW.csv' % (lat, abs(lon))

    with open(filename, 'w') as f:
        # Write header
        f.write('Date,SST (ºC)\n')
        # Write data line by line
        for t, temp in zip(time, sst):
            f.write(f'%s,%.2f\n' % (t.strftime('%Y-%m-%d'), temp))

    return filename

def clim2csv(lon, lat, time, clim, pc10, pc90):
    ''' Write CSV of climatology '''

    # Set CSV file name
    filename = f'/tmp/csv-clim-%.3fN-%.3fW.csv' % (lat, abs(lon))

    with open(filename, 'w') as f:
        # Write header
        f.write('Day,PCT.10 (ºC),mean (ºC),PCT.90 (ºC)\n')
        # Write data line by line
        for t, pct10, avg, pct90 in zip(time, pc10, clim, pc90):
            f.write(f'%s,%.2f,%.2f,%.2f\n' % (datetime.strptime(t, '%Y-%m-%d').strftime('%d-%b'),
                pct10, avg, pct90))

    return filename

def mhw2csv(lon, lat, T0, T1, D, I, categ, mode='hot'):
    ''' Write CSV of MHWs '''

    # Set CSV file name
    if mode == 'hot':
        filename = f'/tmp/csv-mhw-%.3fN-%.3fW.csv' % (lat, abs(lon))
    elif mode == 'cold':
        filename = f'/tmp/csv-cs-%.3fN-%.3fW.csv' % (lat, abs(lon))

    with open(filename, 'w') as f:
        # Write header
        f.write('Event ID,start,end,duration (days),intensity (ºC),category\n')
        # Write data line by line
        for j, (t0, t1, d, i, c) in enumerate(zip(T0, T1, D, I, categ)):
            f.write(f'%03d,%s,%s,%d,%.2f,%s\n' % (j, t0, t1, int(d), i, c))

    return filename

def process_extreme_events(time, sst, lonGrid, latGrid, mode='hot'):
    ''' Detect extreme events '''
    
    # Convert dates to ordinal times
    t = np.asarray([date(i.year, i.month, i.day).toordinal() for i in time])

    # Return extreme events
    if mode == 'hot':
        MHW, _ = detect(t, sst, climatologyPeriod=[1993, 2022], coldSpells=False)

    elif mode == 'cold':
        MHW, _ = detect(t, sst, climatologyPeriod=[1993, 2022], coldSpells=True)

    # Get starting dates of events
    t0, t1, intensity, duration, categ = MHW.get('time_start'), \
            MHW.get('time_end'), MHW.get('intensity_max'), \
            MHW.get('duration'), MHW.get('category')

    t0 = np.array([datetime.fromordinal(i) for i in t0])
    t1 = np.array([datetime.fromordinal(i) for i in t1])

    # Convert datetimes to strings
    t0 = [i.strftime('%Y-%m-%d') for i in t0]
    t1 = [i.strftime('%Y-%m-%d') for i in t1]
    
    if mode == 'hot':
        # Write CSV of marine heat waves
        csvfile = mhw2csv(lonGrid, latGrid, t0, t1, duration, intensity, categ)
    elif mode == 'cold':
        # Write CSV of cold spells
        csvfile = mhw2csv(lonGrid, latGrid, t0, t1, 
                duration, intensity, categ, mode='cold')

    return t0, t1, csvfile

def historical(lon, lat, display_mhw, display_cs, buoy):

    cleancsv() # Remove .csv files accumulating over hundreds of requests
    
    # Set paths to temperature data
    data_dir = Path("/data/netcdf")
    csv_dir  = Path("/data/csv")
    clim_dir = Path("/data/climatology")

    ###################################################################
    #                                                                 #
    #                       IN-SITU DATA                              #
    #                                                                 #
    ###################################################################
    buoydata, csvinsitu = None, None
    if buoy:                              # IN-SITU data selected on the map
        lonGrid, latGrid, buoyName = buoy  
        hyphenName = buoyName.replace(' ', '-') # For buoys with whitespaces in the name
        # Set CSV file name  
        csvinsitu = csv_dir / f'{hyphenName}.csv'
        # Set NetCDF full path
        ncname = data_dir / f'{hyphenName}.nc'
        # Open NetCDF (downloaded from ERDDAP)
        with Dataset(ncname, 'r') as nc:
            # Read buoy time
            tbuoy = num2date(nc.variables['time'][:],
                    nc.variables['time'].units)
            # Read buoy seawater temperature
            insitu = nc.variables['temp'][:]
            # Mask missing values
            insitu[insitu <= 0] = np.nan

        isINSITU = np.any(~np.ma.getmaskarray(np.ma.masked_invalid(insitu)))

        if isINSITU: # Prepare in-situ data for slider multiannual plot
            # Get the year from each time in buoy series
            buoyYears = np.array([i.year for i in tbuoy])
            # Refer all times to 2020, as 2020 is the only year in the x-axis
            tbuoy_plot = np.array([i.strftime('2020-%m-%d %H:%M') for i in tbuoy])
            # Get a list of the different years in the series
            buoyY = np.unique(buoyYears)
            # Separate in-situ temperature for each year in the series
            insituByYear = [insitu[buoyYears == i] for i in buoyY]
            # Separate buoy time for each year in the series
            timeByYear = [tbuoy_plot[buoyYears == i] for i in buoyY]

            #          Pass the following to the plotting function:
            # years of buoy data, in-situ temperature and buoy name
            buoydata = (buoyY, timeByYear, insituByYear, f'({buoyName})')

    else:
        isINSITU = False # in-situ data unavailable for this site


    ###################################################################
    #                                                                 #
    #                      SATELLITE SST                              #
    #                                                                 #
    ###################################################################
    agg = data_dir / config["dataset_file"]
    with Dataset(agg, 'r') as nc:
        # Read longitude
        x = nc.variables['longitude'][:]
        idx = np.argmin(abs(x - lon))
        # Read latitude
        y = nc.variables['latitude'][:]
        idy = np.argmin(abs(y - lat))
        # Read time
        t = nc.variables['time']
        t = num2date(t[:], t.units)
        # Read SST
        sst = nc.variables['analysed_sst'][:, idy, idx] - 273.15 # Kelvin to Celsius

        #  Divide by years for slider multiannual plot
        years = np.array([i.year for i in t])
        Y = np.unique(years)
        SST = [sst[years == i] for i in Y]
        
        
    isSST = np.any(~np.ma.getmaskarray(np.ma.masked_invalid(sst)))

    ###################################################################
    #                                                                 #
    #                    GENERAL WORKFLOW                             #
    #                                                                 #
    ###################################################################
    if isSST:
        # Usual workflow so far: SST exists. Climatology and extreme
        # event analysis is based on SST, while in-situ data is shown
        # besides it as a nice addition!

        lonGrid, latGrid = x[idx], y[idy] # This replaces buoy coordinates,
        # since extreme process detection is almost always based on SST,
        # the only exception being when INSITU exists but SST doesn't.
        
        # Write CSV of SST series
        csvsst = sst2csv(lonGrid, latGrid, t, sst)
        
        # Read SST satellite climatology (precalculated, stored in NetCDF)
        clm = data_dir / config["climatology_file"]
        with Dataset(clm, 'r') as nc:
            # Read climatology
            seas = nc.variables['seas'][:, idy, idx]
            # Read PCT90
            pc90 = nc.variables['PCT90'][:, idy, idx]
            # Read PCT10
            pc10 = nc.variables['PCT10'][:, idy, idx]
            
        # Get the 29-Feb climatological value for a leap year
        leap = .5 * (seas[58] + seas[59])
        seas = np.hstack((seas[0:59], leap, seas[59::]))
        leap = .5 * (pc90[58] + pc90[59])
        pc90 = np.hstack((pc90[0:59], leap, pc90[59::]))
        leap = .5 * (pc10[58] + pc10[59])
        pc10 = np.hstack((pc10[0:59], leap, pc10[59::]))
        
        if display_mhw: # ONLY if requested by user, perform marine heatwaves analysis
            t0, t1, csvmhw = process_extreme_events(t, sst,
                    lonGrid, latGrid, mode='hot') 
                
        if display_cs: # ONLY if requested by user, perform cold spell analysis
            t0cold, t1cold, csvcs = process_extreme_events(t, sst,
                    lonGrid, latGrid, mode='cold') 

    else:
        csvsst = None

        if isINSITU:
            # LOUGH FEEAGH case. This is new in this app version. Now,
            # we accept that SST data may not be available, but it is
            # fine as long as in situ observations exist. Climatology
            # is read from .csv file in ERDDAP container  and extreme 
            # event analysis is based on in situ data.

            csvclim = clim_dir / f'{hyphenName}-climatology.csv'

            df = pd.read_csv(csvclim)

            seas = df['mean (ºC)'].to_numpy()
            pc10 = df['PCT.10 (ºC)'].to_numpy()
            pc90 = df['PCT.90 (ºC)'].to_numpy()

            if display_mhw: # ONLY if requested by user, perform heatwaves analysis
                t0, t1, csvmhw = process_extreme_events(tbuoy, insitu, 
                        lonGrid, latGrid, mode='hot') 
                
            if display_cs : # ONLY if requested by user, perform cold spell analysis
                t0cold, t1cold, csvcs = process_extreme_events(tbuoy, insitu,
                            lonGrid, latGrid, mode='cold') 

            Y = buoyY # Years of buoy data take over satellite's when SST doesn't exist

            SST = []

        else:
            # Data is unavailable at the selected site. Throw a message
            # on the screen demanding the user to select a site at sea.
            raise RuntimeError('TEMPERATURE DATA UNAVAILABLE')

    if not display_mhw:
        t0, t1, csvmhw = None, None, None # Do not show marine heatwaves, 
                                          # regardless of whether SST or in situ is used
    if not display_cs:
        t0cold, t1cold, csvcs = None, None, None # Do not show cold spells
                                          # regardless of whether SST or in situ is used
        
    ''' Set x-axis: the days in a leap year '''
    idate, edate = datetime(2020, 1, 1), datetime(2021, 1, 1)
    time = []
    while idate < edate:
        time.append(idate.strftime('%Y-%m-%d'))
        idate += timedelta(days=1)
        
    if isSST: # Not required for in situ data, where climatology file must be provided as csv already
        # Write CSV of climatology
        csvclim = clim2csv(lonGrid, latGrid, time, seas, pc10, pc90)

    min_y, max_y = config["yaxis_range"] # Get y-axis range (Celsius) chosen by user
        
    ''' Plot '''
    figure = plot_mhw(lonGrid, latGrid, time, SST, Y, seas, pc10, pc90, 
            min_y, max_y, idates=t0, edates=t1, idatesCold=t0cold, edatesCold=t1cold,
            buoy=buoydata)

    return figure, csvsst, csvclim, csvmhw, csvcs, csvinsitu
