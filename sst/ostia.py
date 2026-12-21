from datetime import date, timedelta
from netCDF4 import Dataset, num2date
from subset_sst import subset_sst
from math import nan
import copernicusmarine as cm
import os

from pathlib import Path

from log import set_logger, now
logger = set_logger()

def configuration():
    """Read configuration from environment variables."""

    return {
        "number_of_days_in_slider": int(os.getenv("NDAYS", "7")
        ),
        "west": float(os.getenv("WEST", "-15")),
        "east": float(os.getenv("EAST", "5")),
        "south": float(os.getenv("SOUTH", "45")),
        "north": float(os.getenv("NORTH", "65"),
        ),
        "username": os.environ["CMEMS_USERNAME"],
        "password": os.environ["CMEMS_PASSWORD"],
        "dataset_id": os.environ["CMEMS_DATASET"],
    }

def OSTIA():

    config = configuration()

    # Number of days back in time to download
    N = config["number_of_days_in_slider"]

    # Date range to download  
    idate, edate = date.today() - timedelta(days=N+4), date.today()

    # Prepare directory tree and set output file name to download from CMEMS
    output_dir = Path("/data/SST")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = "OSTIA-MHW.nc"
    output_path = output_dir / output_file
    if output_path.is_file():
        output_path.unlink()

    for attempt in range(1, 6):

        logger.info(
            f"{now()} Trial {attempt}/5 to download SST data"
        )

        try:

            cm.subset(
                username=config["username"],
                password=config["password"],
                dataset_id=config["dataset_id"],
                output_directory=str(output_dir),
                output_filename=output_file,
                variables=["analysed_sst"],
                minimum_longitude=config["west"],
                maximum_longitude=config["east"],
                minimum_latitude=config["south"],
                maximum_latitude=config["north"],
                start_datetime=idate.strftime("%Y-%m-%dT00:00:00"),
                end_datetime=edate.strftime("%Y-%m-%dT00:00:00"),
                force_download=True,
            )

            if not output_path.is_file():
                raise RuntimeError("Download completed but output file missing")

            #
            # Validate NetCDF before accepting download
            #
            with Dataset(output_path):
                pass

            logger.info(
                f"{now()} Successfully downloaded {output_path}"
            )

            break

        except Exception as e:

            logger.error(
                f"{now()} Download failed: {e}"
            )

        if attempt == 5:

            raise RuntimeError(
                "Unable to download Copernicus Marine Service file"
            )
            
            return

    subset_sst() # Subset from MHW file (N + 4 days) to new file (N days)

    # File name to read from 
    input_path = Path("/data/SST") / "OSTIA.nc"

    # Read SST
    with Dataset(input_path) as nc:
        # Read coordinates
        lon, lat = nc.variables["lon"][:], nc.variables["lat"][:]
        # Read time
        time = num2date(nc.variables["time"][:], nc.variables["time"].units)
        # Read SST. Convert to Celsius
        sst = nc.variables["analysed_sst"][:] - 273.15

    # Mask missing values
    sst = sst.filled(nan)

    return lon, lat, time, sst 
