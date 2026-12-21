#!/usr/bin/env python3

from datetime import date, timedelta
from pathlib import Path
import os
import shutil

import copernicusmarine as cm
from netCDF4 import Dataset, num2date

from log import set_logger, now

logger = set_logger()


def configuration():
    """Read configuration from environment variables."""

    return {
        "west": float(os.getenv("WEST", "-15")),
        "east": float(os.getenv("EAST", "5")),
        "south": float(os.getenv("SOUTH", "45")),
        "north": float(os.getenv("NORTH", "65"),
        ),
        "username": os.environ["CMEMS_USERNAME"],
        "password": os.environ["CMEMS_PASSWORD"],
        "dataset_id": os.environ["CMEMS_DATASET"],
        "dataset_file": os.environ["DATASET_NC"],
        "climatology_file": os.environ["CLIMATOLOGY_NC"],
    }


def cf2date(cf_time):
    """Convert CF time object to Python date."""
    return date(cf_time.year, cf_time.month, cf_time.day)


def ensure_file_in_shared_volume(filename, ncpath):
    """
    Ensure a file exists in the shared volume.

    If still present in the local image filesystem,
    move it to the shared volume.
    """

    src = Path(filename)
    dst = ncpath / filename

    if src.is_file() and not dst.is_file():
        logger.info(f"{now()} Moving {filename} to shared volume")
        shutil.move(str(src), str(dst))

    if not dst.is_file():
        raise FileNotFoundError(
            f"Required file '{filename}' not found. "
            "Either include it during image build or place it in /data/netcdf."
        )

    return dst


def download_ostia(config, start_date):
    """Download OSTIA data from Copernicus Marine."""

    output_dir = Path("/tmp")
    output_file = "OSTIA-TMP.nc"
    output_path = output_dir / output_file

    if output_path.exists():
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
                start_datetime=start_date.strftime("%Y-%m-%dT00:00:00"),
                end_datetime=date.today().strftime("%Y-%m-%dT00:00:00"),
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

            return output_path

        except Exception as e:

            logger.error(
                f"{now()} Download failed: {e}"
            )

    logger.error(
        f"{now()} Unable to download Copernicus Marine Service file"
    )

    return None


def main():

    logger.info(f"{now()} STARTING OSTIA OPERATIONS")

    config = configuration()
    today = date.today()

    ncpath = Path("/data/netcdf")
    ncpath.mkdir(parents=True, exist_ok=True)

    historical_file = ensure_file_in_shared_volume(
        config["dataset_file"],
        ncpath,
    )

    ensure_file_in_shared_volume(
        config["climatology_file"],
        ncpath,
    )

    #
    # Inspect historical database
    #
    with Dataset(historical_file, "r") as nc:

        time_var = nc.variables["time"]

        series = num2date(
            time_var[:],
            time_var.units,
        )

        first_date = cf2date(series[0])
        last_date = cf2date(series[-1])

        last_index = len(series) - 1

    logger.info(
        f"{now()} HISTORICAL dataset runs from "
        f"{first_date:%Y-%b-%d} to {last_date:%Y-%b-%d}"
    )

    download_start = last_date + timedelta(days=1)

    if download_start >= today:

        logger.info(
            f"{now()} Yesterday SST already downloaded. Exiting."
        )

        return

    logger.info(
        f"{now()} Starting download from "
        f"{download_start:%Y-%b-%d}"
    )

    tmp_file = download_ostia(
        config,
        download_start,
    )

    if tmp_file is None:
        return

    #
    # Read downloaded dataset
    #
    with Dataset(tmp_file) as nc:

        timestamp = nc.variables["time"][:]

        time = num2date(
            timestamp,
            nc.variables["time"].units,
        )

        sst = nc.variables["analysed_sst"][:]

    tmp_start = cf2date(time[0])
    tmp_end = cf2date(time[-1])

    logger.info(
        f"{now()} TMP dataset runs from "
        f"{tmp_start:%Y-%b-%d} to {tmp_end:%Y-%b-%d}"
    )

    #
    # Validate continuity
    #
    dt_days = (tmp_start - last_date).days

    logger.info(
        f"{now()} Time difference between "
        f"END of HISTORICAL and START of TMP is "
        f"{dt_days} day(s)"
    )

    if dt_days < 1:
        raise RuntimeError(
            "Downloaded dataset overlaps existing database "
            f"(DT={dt_days})"
        )

    write_start = last_index + dt_days
    write_end = write_start + len(time)

    logger.info(
        f"{now()} Writing from "
        f"{tmp_start:%Y-%b-%d} ({write_start}) "
        f"to "
        f"{tmp_end:%Y-%b-%d} ({write_end})"
    )

    #
    # Append new data
    #
    with Dataset(historical_file, "a") as nc:

        logger.info(f"{now()} Writing time")

        nc.variables["time"][
            write_start:write_end
        ] = timestamp

        logger.info(f"{now()} Writing SST")

        nc.variables["analysed_sst"][
            write_start:write_end, :, :
        ] = sst

    #
    # Delete temporary download only after successful append
    #
    tmp_file.unlink()

    logger.info(f"{now()} FINISHED")


if __name__ == "__main__":
    try:
        main()

    except Exception as e:
        logger.exception(
            f"{now()} Fatal error: {e}"
        )
