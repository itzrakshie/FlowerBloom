"""Scene timing and camera path. Times are in film seconds."""
import numpy as np
from scipy.interpolate import PchipInterpolator

DURATION = 24.0
#        time  azimuth elevation distance  target x, y, z
KEYS = [(0.0,   -10,    8,   10.5,  0.0,  0.2,  0.0),
        (3.5,     4,   18,   11.5,  0.0,  0.2,  0.0),
        (7.5,    24,   36,   12.0,  0.0,  0.1,  0.0),
        (10.4,   42,   30,   13.0,  0.0, -0.4,  0.0),
        (13.0,   60,   17,   17.0,  0.0, -1.7,  0.0),
        (14.7,   88,   36,    2.5,  0.0,  0.1,  1.6),
        (16.3,  112,   42,    2.2,  0.0,  0.3,  1.3),
        (17.8,  140,   66,    4.6,  0.0,  0.4,  0.0),
        (19.4,  160,   44,    9.5,  0.0, -0.1,  0.0),
        (21.6,  178,   26,   16.0,  0.0, -2.6,  0.0),
        (24.0,  190,   24,   16.6,  0.0, -2.7,  0.0)]
K = np.array(KEYS, float)
_path = PchipInterpolator(K[:, 0], K[:, 1:], axis=0)

def camera(t):
    az, el, d, x, y, z = _path(np.clip(t, 0, DURATION))
    az, el = np.radians(az), np.radians(el)
    if 13.6 < t < 17.2:                      # keep the macro pass in front of the camera
        w = min((t - 13.6) / 1.0, (17.2 - t) / 1.0, 1.0)
        x, z = x + (np.cos(az) * 1.35 - x) * w, z + (np.sin(az) * 1.35 - z) * w
    tgt = np.array([x, y, z])
    eye = tgt + d * np.array([np.cos(el) * np.cos(az), np.sin(el), np.cos(el) * np.sin(az)])
    return eye, tgt

def title_alpha(t):
    return float(np.clip((t - 21.0) / 1.2, 0, 1))
