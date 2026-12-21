from flask import render_template, request, url_for, redirect, send_file
from historical import historical
from pickle import load
from app import app
import json
import os

from ostia import OSTIA, get_ostia_times

POLYGON = json.dumps([[46,-25],[58,-25],[58,-5],[46,-5]])

CONFIG = {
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

def dataload(pkl, dic):
    ''' Load data from container. Update dictionary '''
    try:
        with open(pkl, 'rb') as f:
            var = load(f)
    except FileNotFoundError:
        var = {}
    return {**dic, **var}


@app.route('/', methods=['GET', 'POST'])
def index():

    if request.method == 'POST':

        if "SSTMAP" in request.form:
                return redirect(url_for('sstframe'))

        if "ANMMAP" in request.form:
                return redirect(url_for('anmframe'))

        if "MHWMAP" in request.form:
                return redirect(url_for('mhwframe'))

        if "HISMAP" in request.form:
                return redirect(url_for('hisframe'))

    else:

        return render_template('index.html')


@app.route('/sst', methods=['GET', 'POST'])
def sstframe():

    if request.method == 'POST':
        userdate = request.form.get('select-date')
        # Load map for requested date
        return redirect(url_for('sstuserdate', userdate=userdate))
    else:
        # Read last two weeks SST figure
        data = dataload('/data/SST.pkl', {})
        # Get time list in SST database
        ini, timelist = get_ostia_times()
        # Append time information for date selection calendar widgets
        data['ini'] = ini; data['timelist'] = timelist
        # Return template
        return render_template('sst-iframe.html', **data)

@app.route('/sst/<userdate>')
def sstuserdate(userdate):

    # Read SST for selected date
    fig, timelist = OSTIA(userdate, 'sst')
    # Wrap everything before rendering template
    data = dict(SST=fig, ini=userdate, timelist=timelist)
    # Return template
    return render_template('sst-iframe.html', **data)

@app.route('/anm', methods=['GET', 'POST'])
def anmframe():

    if request.method == 'POST':
        userdate = request.form.get('select-date')
        # Load map for requested date
        return redirect(url_for('anmuserdate', userdate=userdate))
    else:
        # Read last two weeks ANM figure
        data = dataload('/data/ANM.pkl', {})
        # Get time list in SST database
        ini, timelist = get_ostia_times()
        # Append time information for date selection calendar widgets
        data['ini'] = ini; data['timelist'] = timelist
        # Return template
        return render_template('anm-iframe.html', **data)

@app.route('/anm/<userdate>')
def anmuserdate(userdate):

    # Read ANM for selected date
    fig, timelist = OSTIA(userdate, 'anm')
    # Wrap everything before rendering template
    data = dict(ANM=fig, ini=userdate, timelist=timelist)
    # Return template
    return render_template('anm-iframe.html', **data)

@app.route('/mhw', methods=['GET', 'POST'])
def mhwframe():

    if request.method == 'POST':
        userdate = request.form.get('select-date')
        # Load map for requested date
        return redirect(url_for('mhwuserdate', userdate=userdate))
    else:
        # Read last two weeks MHW figure
        data = dataload('/data/MHW.pkl', {})
        # Get time list in SST database
        ini, timelist = get_ostia_times()
        # Append time information for date selection calendar widgets
        data['ini'] = ini; data['timelist'] = timelist[4::]
        # Return template
        return render_template('mhw-iframe.html', **data)

@app.route('/mhw/<userdate>')
def mhwuserdate(userdate):

    # Read SST for selected date
    fig, timelist = OSTIA(userdate, 'mhw')
    # Wrap everything before rendering template
    data = dict(MHW=fig, ini=userdate, timelist=timelist[4::])
    # Return template
    return render_template('mhw-iframe.html', **data)

@app.route('/his', methods=['GET', 'POST'])
def hisframe():

    if request.method == 'POST':

        for key in request.form:
            if 'csv' in key:
                return send_file(key, as_attachment=True)

        # Get position selected on the map 
        lon, lat = float(request.form['longitude']), float(request.form['latitude'])

        # Check marker is inside SST domain
        if lon < -25 or lon > -5 or lat < 46 or lat > 58 :
            error = 'SITE MUST BE WITHIN THE RECTANGLE (46ºN, 25ºW) TO (58ºN, 05ºW). SITE MUST BE AT SEA.'
            return render_template('remote-sensing-historical.html',
                    latitude=52, longitude=-15, polygon=POLYGON, error=error) 

        ''' Find out if the seleted position matches any of the buoys '''
        buoy, insitu = None, False

        for lon_b, lat_b, name in zip(
                CONFIG["longitude_markers"],
                CONFIG["latitude_markers"],
                CONFIG["name_markers"]
        ):
            if lon == lon_b and lat == lat_b:
                buoy, insitu = (lon_b, lat_b, name), True; break


        MHW, CS = 'MHW' in request.form,   'CS' in request.form

        # Produce figure 
        try:
            fig, csvsst, csvclim, csvmhw, csvcs, csvinsitu = historical(lon, lat, MHW, CS, buoy=buoy)
        except RuntimeError:
            error = 'SITE MUST BE AT SEA.'
            return render_template('remote-sensing-historical.html', latitude=52, longitude=-15,
                polygon=json.dumps([[46,-25],[58,-25],[58,-5],[46,-5]]), error=error) 
   
        # Return figure
        return render_template('figure.html', 
                fig=fig,
                MHW=MHW,
                CS=CS,
                insitu=insitu,
                csvsst=csvsst,
                csvclim=csvclim,
                csvmhw=csvmhw,
                csvcs=csvcs,
                csvinsitu=csvinsitu,
                yaxis_range=CONFIG["yaxis_range"]
                )

    else:

        return render_template('remote-sensing-historical.html', 
                latitude=52, longitude=-15, polygon=POLYGON) 

