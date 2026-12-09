from flask import Flask, request, send_file
import io, os, pyexiv2, numpy as np, cv2
from pathlib import Path, PureWindowsPath

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
# Images live on the Windows filesystem. From inside WSL, drive C: is mounted
# at /mnt/c, D: at /mnt/d, etc. You can set these either as WSL paths or as
# normal Windows paths (C:\Users\me\...) -- both work.
#
# Override without editing the file by setting environment variables, e.g.
#   export GEOTAGGED_DIR="C:\Users\me\drone\geotagged_images"
#   export ANNOTATED_DIR="C:\Users\me\drone\annotated_images"
DEFAULT_GEOTAGGED = r"C:\Users\YOUR_USERNAME\drone\geotagged_images"
DEFAULT_ANNOTATED = r"C:\Users\YOUR_USERNAME\drone\annotated_images"


def to_wsl_path(path):
    """Convert a Windows path like C:\\foo\\bar to /mnt/c/foo/bar.
    Paths that are already Linux/WSL paths are returned unchanged."""
    path = os.path.expandvars(path.strip().strip('"\''))
    win = PureWindowsPath(path)
    if win.drive:
        return Path("/mnt", win.drive[0].lower(), *win.parts[1:])
    return Path(path)


IMG_DIR = to_wsl_path(os.environ.get("GEOTAGGED_DIR", DEFAULT_GEOTAGGED))
ANNOTATED_DIR = to_wsl_path(os.environ.get("ANNOTATED_DIR", DEFAULT_ANNOTATED))

# Constants -- subject to change
SENSOR_FOV_VERTICAL = np.radians(55.072)
SENSOR_FOV_HORIZONTAL = np.radians(69.72)
SIDE_LENGTH = 1


def inversed_georef(x_dist, y_dist, drone_height, pitch, img_width, img_height):
    SO = img_height / (2 * np.tan(SENSOR_FOV_VERTICAL / 2))
    SO_x = img_width / (2 * np.tan(SENSOR_FOV_HORIZONTAL / 2))
    y = np.tan(np.arctan(y_dist / drone_height) - (np.pi / 2 + pitch)) * SO
    x = x_dist * np.sqrt(SO_x**2 + y**2) / np.sqrt(drone_height**2 + y_dist**2)
    # shift coor of x,y from center origin to top left origin
    x = x + (img_width / 2)
    y = (img_height / 2) - y

    return int(x), int(y)


@app.route('/render')
def render_box():
    # Parameters sent from QGIS Map Tip
    img_name = request.args.get('img')
    if not img_name or request.args.get('x') is None or request.args.get('y') is None:
        return "Missing img, x or y parameter", 400

    # QGIS on Windows may send a full path or backslashes; keep only the file name
    img_name = PureWindowsPath(img_name).name

    local_x = float(request.args.get('x'))
    local_y = float(request.args.get('y'))

    img_path = IMG_DIR / img_name
    annotated_path = ANNOTATED_DIR / img_name

    if not img_path.exists():
        return f"Image not found: {img_path}", 404

    # Extract metadata from image
    with pyexiv2.Image(str(img_path)) as meta:
        xmp = meta.read_xmp()
        exif = meta.read_exif()

        # Get pitch and altitude
        pitch = np.radians(float(xmp.get('Xmp.drone-dji.GimbalPitchDegree', 0)))
        altitude = float(xmp.get('Xmp.drone-dji.RelativeAltitude', 10)) + 1
        yaw = np.radians(90 - float(xmp.get('Xmp.drone-dji.FlightYawDegree')))

        width = float(exif.get('Exif.Photo.PixelXDimension'))
        height = float(exif.get('Exif.Photo.PixelYDimension'))

    # Read image (prefer the annotated copy, fall back to the original)
    img = cv2.imread(str(annotated_path))
    if img is None:
        img = cv2.imread(str(img_path))
    if img is None:
        return f"Could not read image: {annotated_path}", 500

    # Calculate the 4 corners of cell on image
    top_left = inversed_georef(local_x - SIDE_LENGTH / 2, local_y + SIDE_LENGTH / 2, altitude, pitch, width, height)
    top_right = inversed_georef(local_x + SIDE_LENGTH / 2, local_y + SIDE_LENGTH / 2, altitude, pitch, width, height)
    bottom_right = inversed_georef(local_x + SIDE_LENGTH / 2, local_y - SIDE_LENGTH / 2, altitude, pitch, width, height)
    bottom_left = inversed_georef(local_x - SIDE_LENGTH / 2, local_y - SIDE_LENGTH / 2, altitude, pitch, width, height)

    # Draw cell
    print(f"drone_alt: {altitude} img_heigh: {height} img_width: {width}")
    print([top_left, top_right, bottom_right, bottom_left])
    print(f"pitch for img: {pitch}")
    pts = np.int32([top_left, top_right, bottom_right, bottom_left])
    cv2.polylines(img, [pts], isClosed=True, color=(0, 0, 255), thickness=13)

    # Convert to JPEG for the web browser/QGIS
    _, buffer = cv2.imencode('.jpg', img)
    return send_file(io.BytesIO(buffer), mimetype='image/jpeg')


if __name__ == '__main__':
    print(f"Geotagged images dir: {IMG_DIR} (exists: {IMG_DIR.is_dir()})")
    print(f"Annotated images dir: {ANNOTATED_DIR} (exists: {ANNOTATED_DIR.is_dir()})")
    app.run(host='0.0.0.0', port=5000)
