import copernicusmarine as cm

def Copernicus_Marine_Service_Download(user, pswd, dataset, 
        localpath, filename, lonmin, lonmax, latmin, latmax, idate, edate, var):
    
    '''
            This function downloads, as a NetCDF file, the variable from the
            specified dataset. 
    '''

    f = localpath + filename;
        
    cm.subset(
            username=user,
            password=pswd,
            dataset_id=dataset,
            output_directory=localpath,
            output_filename=filename,
            variables=[var],
            minimum_longitude=lonmin,
            maximum_longitude=lonmax,
            minimum_latitude=latmin,
            maximum_latitude=latmax,
            start_datetime=idate,
            end_datetime=edate,
            )
