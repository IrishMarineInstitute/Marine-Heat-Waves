from pathlib import Path
from netCDF4 import Dataset, num2date
import numpy as np
import csv
import wget

from log import set_logger, now

logger = set_logger()


def erddap():
    """Download ERDDAP temperature data and generate NetCDF and CSV files."""

    # Configuration
    idate = "1950-01-01"

    netcdf_dir = Path("/data/netcdf")
    csv_dir = Path("/data/csv")

    # Create directories if they don't exist
    netcdf_dir.mkdir(parents=True, exist_ok=True)
    csv_dir.mkdir(parents=True, exist_ok=True)

    # ERDDAP datasets
    stations = {}

    # Irish Weather Buoy Network
    for station in ("M2", "M3", "M4", "M5", "M6"):

        stations[station] = {
            "url": (
                "https://erddap.marine.ie/erddap/tabledap/IWBNetwork.nc?"
                "station_id%2Ctime%2CSeaTemperature%2CQC_Flag"
                f"&station_id=%22{station}%22&time%3E={idate}"
            ),
            "temperature_variable": "SeaTemperature",
            "qc": True,
            "mask_zero": True,
            "decimals": 2,
        }

    # Mace Head
    stations["Mace-Head"] = {
        "url": (
            "https://erddap.marine.ie/erddap/tabledap/compass_mace_head.nc?"
            f"time%2Clatitude%2Clongitude%2Csbe_temp_avg&time%3E={idate}"
        ),
        "temperature_variable": "sbe_temp_avg",
        "qc": False,
        "mask_zero": False,
        "decimals": 2,
    }

    # Lough Feeagh
    stations["Lough-Feeagh"] = {
        "url": (
            "https://erddap.marine.ie/erddap/tabledap/MillRaceTemperature.nc?"
            f"time%2Clatitude%2Clongitude%2Ctemp&time%3E={idate}"
        ),
        "temperature_variable": "temp",
        "qc": False,
        "mask_zero": False,
        "decimals": 1,
    }

    # Process all stations
    failed = []

    for station, config in stations.items():

        netcdf_file = netcdf_dir / f"{station}.nc"
        csv_file = csv_dir / f"{station}.csv"

        # Temporary files
        netcdf_tmp = netcdf_dir / f"{station}.tmp.nc"
        csv_tmp = csv_dir / f"{station}.tmp.csv"

        try:

            logger.info(f"{now()} Downloading {station}")

            # Remove old temporary files
            netcdf_tmp.unlink(missing_ok=True)
            csv_tmp.unlink(missing_ok=True)

            # Download directly to temporary destination
            wget.download(config["url"], out=str(netcdf_tmp))

            # Process NetCDF
            with Dataset(netcdf_tmp, "r+") as nc:

                # Rename temperature variable if necessary
                old_name = config["temperature_variable"]

                if old_name != "temp":
                    nc.renameVariable(old_name, "temp")

                # Read temperature
                temp = np.ma.array(
                    nc.variables["temp"][:],
                    copy=True
                )

                # Mask zero temperatures if required
                if config["mask_zero"]:

                    logger.info(
                        f"{now()} Masking zero temperatures for {station}"
                    )

                    temp = np.ma.masked_where(
                        temp == 0,
                        temp
                    )

                    # Ensure missing values are written correctly
                    var = nc.variables["temp"]

                    fill_value = getattr(
                        var,
                        "_FillValue",
                        None
                    )

                    if fill_value is None:
                        fill_value = np.ma.default_fill_value(
                            np.empty((), dtype=var.dtype)
                        )

                    var[:] = temp.filled(fill_value)

                # Read time
                time_var = nc.variables["time"]

                time = num2date(
                    time_var[:],
                    units=time_var.units,
                    calendar=getattr(
                        time_var,
                        "calendar",
                        "standard"
                    )
                )

                # Read QC if available
                QC = (
                    nc.variables["QC_Flag"][:]
                    if config["qc"]
                    else None
                )

            # Create CSV
            logger.info(f"{now()} Creating CSV file {csv_file}")

            with csv_tmp.open(
                "w",
                newline="",
                encoding="utf-8"
            ) as f:

                writer = csv.writer(f)

                # Header
                writer.writerow([
                    f"Seawater temperature at {station.replace('-', ' ')}"
                ])

                if config["qc"]:

                    writer.writerow([
                        "QC flag values: 0, 1, 9"
                    ])

                    writer.writerow([
                        "QC flag meanings: unknown, good, missing"
                    ])

                writer.writerow([])

                columns = [
                    "Date",
                    "in-situ seawater temperature (ºC)"
                ]

                if config["qc"]:
                    columns.append("quality flag")

                writer.writerow(columns)

                # Write data
                decimals = config["decimals"]

                for i, (t, T) in enumerate(zip(time, temp)):

                    date = t.strftime("%Y-%m-%d %H:%M")

                    # Missing temperatures become empty CSV fields
                    if np.ma.is_masked(T) or not np.isfinite(T):
                        temperature = ""
                    else:
                        temperature = f"{float(T):.{decimals}f}"

                    row = [date, temperature]

                    if config["qc"]:

                        qc = QC[i]

                        if np.ma.is_masked(qc):
                            qc = ""
                        else:
                            qc = int(qc)

                        row.append(qc)

                    writer.writerow(row)

            # Replace final files only after successful processing
            netcdf_tmp.replace(netcdf_file)
            csv_tmp.replace(csv_file)

            logger.info(f"{now()} Finished processing {station}")

        except Exception:

            logger.exception(
                f"{now()} Error processing {station}"
            )

            failed.append(station)

            # Remove incomplete temporary files
            netcdf_tmp.unlink(missing_ok=True)
            csv_tmp.unlink(missing_ok=True)

    # Final status
    if failed:

        logger.error(
            f"{now()} Failed stations: {', '.join(failed)}"
        )

        raise RuntimeError(
            f"ERDDAP processing failed for: {', '.join(failed)}"
        )

    logger.info(f"{now()} FINISHED...")


if __name__ == "__main__":

    try:
        erddap()

    except Exception as e:

        logger.exception(
            f"{now()} Fatal error: {e}"
        )

        raise
