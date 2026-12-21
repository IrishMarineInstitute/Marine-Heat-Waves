#!/usr/bin/env python3

from datetime import date
from pathlib import Path
import os

import copernicusmarine as cm
import numpy as np
from netCDF4 import Dataset, num2date

from log import set_logger, now

logger = set_logger()


TEMP_FILE = Path("temp.nc")


def configuration():
    """Read configuration from environment variables."""

    return {
        "west": float(os.getenv("WEST", "-15")),
        "east": float(os.getenv("EAST", "5")),
        "south": float(os.getenv("SOUTH", "45")),
        "north": float(os.getenv("NORTH", "65")),
        "username": os.environ["CMEMS_USERNAME"],
        "password": os.environ["CMEMS_PASSWORD"],
        "dataset_id": os.environ["CMEMS_DATASET"],
        "dataset_file": os.environ["DATASET_NC"],
    }


def remove_temp_file():
    """Remove temporary download file if present."""

    if TEMP_FILE.exists():
        TEMP_FILE.unlink()


def download_day(config, target_date):
    """Download one OSTIA day."""

    cm.subset(
        username=config["username"],
        password=config["password"],
        dataset_id=config["dataset_id"],
        output_directory=".",
        output_filename=TEMP_FILE.name,
        variables=["analysed_sst"],
        minimum_longitude=config["west"],
        maximum_longitude=config["east"],
        minimum_latitude=config["south"],
        maximum_latitude=config["north"],
        start_datetime=target_date.strftime("%Y-%m-%dT%H%M%S"),
        end_datetime=target_date.strftime("%Y-%m-%dT%H%M%S"),
    )


def test_temp_file(target_datestr, reference_mask, jgrid, igrid):
    """
    Validate downloaded file.

    Tests:
      1. One time record only.
      2. Date matches requested date.
      3. Test wet point is valid.
      4. Land-sea mask matches reference mask.
    """

    try:
        with Dataset(TEMP_FILE, "r") as nc:

            time_var = nc.variables["time"]
            time = num2date(time_var[:], time_var.units)

            if len(time) != 1:
                return 1, "Unexpected length of time dimension."

            downloaded_date = date(
                time[0].year,
                time[0].month,
                time[0].day,
            ).strftime("%Y-%m-%d")

            if downloaded_date != target_datestr:
                return 1, "Downloaded date does not match target date."

            sst = nc.variables["analysed_sst"][0, :, :]

            if np.isnan(sst[jgrid, igrid]):
                return 1, "Reference wet point is NaN."

            downloaded_mask = np.isnan(sst)

            if not np.array_equal(downloaded_mask, reference_mask):
                return 1, "Downloaded SST mask differs from database mask."

    except Exception as exc:
        return 1, f"Validation failed: {exc}"

    return 0, ""


def main():

    config = configuration()

    fullpath = Path("/data/netcdf") / config["dataset_file"]

    logger.info(f"{now()} Opening SST database {fullpath}")

    with Dataset(fullpath, "r") as nc:

        time = num2date(
            nc.variables["time"][:],
            nc.variables["time"].units,
        )

        sst0 = nc.variables["analysed_sst"][0, :, :]

        valid_points = np.argwhere(~np.isnan(sst0))

        if valid_points.size == 0:
            logger.error(f"{now()} Could not find any valid SST point.")
            return

        jgrid, igrid = valid_points[0]

        reference_mask = np.isnan(sst0)

        sst_series = nc.variables["analysed_sst"][:, jgrid, igrid]

    mask = np.ma.getmaskarray(sst_series)

    missing_time_idx = np.flatnonzero(mask)

    if not missing_time_idx.size:
        logger.info(f"{now()} SST database is all good: END")
        return

    logger.info(
        f"{now()} Found {len(missing_time_idx)} missing timesteps"
    )

    with Dataset(fullpath, "a") as nc_out:

        for time_idx in missing_time_idx:

            target_date = date(
                time[time_idx].year,
                time[time_idx].month,
                time[time_idx].day,
            )

            datestr = target_date.strftime("%Y-%m-%d")

            logger.info(
                f"{now()} Missing values detected for {datestr}"
            )

            download_ok = False

            for attempt in range(1, 6):

                remove_temp_file()

                logger.info(
                    f"{now()} Download attempt {attempt}/5"
                )

                try:

                    download_day(config, target_date)

                except Exception as exc:

                    logger.warning(
                        f"{now()} Download failed: {exc}"
                    )

                    continue

                if not TEMP_FILE.exists():

                    logger.warning(
                        f"{now()} Download produced no file"
                    )

                    continue

                logger.info(
                    f"{now()} Download completed"
                )

                err, msg = test_temp_file(
                    datestr,
                    reference_mask,
                    jgrid,
                    igrid,
                )

                if err:

                    logger.warning(
                        f"{now()} Validation failed: {msg}"
                    )

                    continue

                download_ok = True
                break

            if not download_ok:

                logger.error(
                    f"{now()} Could not recover {datestr}"
                )

                remove_temp_file()
                continue

            logger.info(
                f"{now()} Download successful and all tests passed"
            )

            with Dataset(TEMP_FILE, "r") as temp_nc:

                sst = temp_nc.variables["analysed_sst"][:]

            nc_out.variables["analysed_sst"][
                time_idx, :, :
            ] = sst

            logger.info(
                f"{now()} Database repaired for {datestr}"
            )

            remove_temp_file()

    with Dataset(fullpath, "r") as nc:

        sst_series = nc.variables["analysed_sst"][:, jgrid, igrid]

    mask = np.ma.getmaskarray(sst_series)

    remaining = np.flatnonzero(mask)

    if remaining.size:

        logger.error(
            f"{now()} FAILURE: "
            f"{len(remaining)} missing records remain."
        )

    else:

        logger.info(
            f"{now()} SUCCESS: SST database is now all good."
        )


if __name__ == "__main__":
    try:
        main()

    except Exception as e:
        logger.exception(
            f"{now()} Fatal error: {e}"
        )
