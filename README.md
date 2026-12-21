# Cell Drawer for Imported Map in QGIS
Make sure we are working in WSL. 

# Initial set up
Create a python virtual environment
```bash
python3 -m virtualenv <your_env_name>
```
Activate the environment
```bash
source <your_env_name>/bin/activate
```
Download libraries and dependencies
```bash
pip install -r requirements_windows.txt
```

# Configuration
## Image folders
Set these variables before starting the server. Windows-style or WSL-style paths both work. Use literal paths, not `%USERPROFILE%`.
```bash
DEFAULT_GEOTAGGED="<geotagged_images_folder_path>"
DEFAULT_ANNOTATED="<annotated (inferenced)_folder_images>"
```
## QGIS initial setup (DO ONLY ONCE)
1. Go to Web > QuickMapServices > Search NextGIS QMS
![qgis_qms](readme_graphics/qgis_qms.png)
2. In the search bar search for "Google Satellite Hybrid" and install
![qgis_qms_installation](readme_graphics/qgis_qms_installation.png)

## QGIS setup (import map using csv file)
1. Create a new project
2. Go to Layer > Add Layer > Add Deliminated Text Layer... (refer to the image below)
![qgis_layer_csv](readme_graphics/qgis_layer_csv.png)
3. Once chosen, set the correct path and click Add
![qgis_layer_path_config](readme_graphics/qgis_layer_path_config.png)

## QGIS setup (Layer)
1. Double click on the layer and click on the "Symbology" tab and choose the following configurations
![qgis_symbology](readme_graphics/qgis_symbology.png)
2. From the same menu choose "Display" tab 
3. Under **HTML Map Tip**, paste the contents of `code_qgis.txt`.
4. Make sure the URL in it points to `http://localhost:<PORT>/render?...` with the same port as the server, and that it sends the parameters `img`, `x` and `y` filled from your layer's fields. 
5. Click Apply, then enable **View > Show Map Tips**.