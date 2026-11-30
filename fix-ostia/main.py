from netCDF4 import Dataset, num2date
from datetime import date
import numpy as np
import copernicus
import glob
import os

from log import set_logger, now
logger = set_logger()

def configuration():
    ''' Read configuration file '''
    config = {}
    with open('config', 'r') as f:
        for line in f:
            if line[0] == '!': continue
            key, val = line.split()[0:2]
            # Save as environment variable
            config[key]= val
    return config

def remove_temporal_file():
    files = glob.glob('tem*.nc')
    for f in files:
        os.remove(f)

def test_temporal_file(target):

    with Dataset('temp.nc', 'r') as nc:

        time = nc.variables['time']; time = num2date(time[:], time.units)

        if len(time) != 1:
            msg = 'Unexpected length of time dimension.'
            return 1, msg

        time = date(time[0].year, time[0].month, time[0].day).strftime('%Y-%m-%d')

        if time != target:
            msg = 'Downloaded file time does not match target date.'
            return 1, msg

        mask = nc.variables['analysed_sst'][:].mask
        if mask[0, 0, 0]:
            msg = 'SST missing in downloaded file.'
            return 1, msg

    return 0, ''

def main():

    # Read configuration
    config = configuration()

    # Copernicus credentials
    USER, PSWD = config.get('USERNAME'), config.get('PASSWORD')

    # Geographical boundaries
    w, e = float(config.get('w')), float(config.get('e'))
    s, n = float(config.get('s')), float(config.get('n'))

    # OSTIA associated product and service ID's
    copernicus_dataset = config.get('dataset-id')

    # Set variable to download
    var = 'analysed_sst'

    # Name of local SST database
    f = config.get('sst-database')

    with Dataset(f, 'r') as nc:
        # Read time
        time = num2date(nc.variables['time'][:],
                nc.variables['time'].units)
        # Read SST
        sst = nc.variables[var][:, 0, 0]

    mask = np.ma.getmaskarray(sst)
    # Find masked indices
    masked_idx = np.flatnonzero(mask)

    if masked_idx.size:

        for i in masked_idx:
            # Get date of missing values
            date_i = date(time[i].year, time[i].month, time[i].day)
            # Convert date to string for logging
            datestr = date_i.strftime('%Y-%m-%d')

            logger.info(f'{now()} Missing values for {datestr}')
            
            n_trials = 0 # Number of trials to download file

            while 1:

                n_trials += 1
                if n_trials > 5:
                    logger.info(f'{now()} Maximum number of allowed trials has been exceeded.')
                    remove_temporal_file(); break

                # Download
                copernicus.Copernicus_Marine_Service_Download(USER, PSWD, copernicus_dataset, 
                        './', 'temp.nc', w, e, s, n, date_i.strftime('%Y-%m-%dT%H:%M:%S'), 
                        date_i.strftime('%Y-%m-%dT%H:%M:%S'), var)

                if os.path.isfile('temp.nc'):
                    logger.info(f'{now()} Download for {datestr} successful')
                else:
                    logger.info(f'{now()} Download failed! Try again'); continue

                err, msg = test_temporal_file(datestr)
                if err:
                    logger.info(f'{now()} {msg}')
                    remove_temporal_file()
                else:
                    break

            if not os.path.isfile('temp.nc'):
                logger.info(f'{now()} Download failed after 5 trials. Not good news. EXIT')
            else:
                logger.info(f'{now()} Download successful and all tests passed')

                # Read SST
                with Dataset('temp.nc', 'r') as nc:
                    sst = nc.variables[var][:]
                # Write SST
                with Dataset(f, 'a') as nc:
                    nc.variables[var][i, :, :] = sst

                # Check
                with Dataset(f, 'r') as nc:
                    sst = nc.variables[var][:, 0, 0]

                mask = np.ma.getmaskarray(sst)
                # Find masked indices
                masked_idx = np.flatnonzero(mask)

                if masked_idx.size:
                    logger.info(f'{now()} FAILURE: There are still missing values in database.')
                else:
                    logger.info(f'{now()} SUCCESS: OSTIA database is now all good.')

                remove_temporal_file()

    else:
        logger.info(f'{now()} OSTIA database is all good: END')

if __name__ == '__main__':
    main()
