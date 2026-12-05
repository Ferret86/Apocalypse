"""Shared constants of the isometric asset pipeline.

These values MUST stay in sync with game/scripts/iso/iso.gd.

World convention (Blender and game):
    1 unit = 1 metre, X = east, Y = north, Z = up.
    The camera looks from south-east (+X, -Y) towards north-west.
    Visible facades are the +X (east) and -Y (south) faces.
"""
import math

# 2:1 dimetric projection: camera tilted 60 deg from straight down, turned 45 deg.
CAM_ROT_X = math.radians(60.0)
CAM_ROT_Z = math.radians(45.0)

# One 2 x 2 m ground tile is 256 px wide at zoom 1:1.
TILE_SIZE_M = 2.0
TILE_WIDTH_PX = 256
PPM = TILE_WIDTH_PX / (TILE_SIZE_M * 2.0 * math.cos(math.radians(45.0)))  # ~90.51 px per metre

# Fixed key light ("sun"). Shadows are baked for this direction, so it never changes
# in game; only its colour and strength follow the time of day.
SUN_AZIMUTH_DEG = 215.0    # compass direction the light COMES FROM (0 = north, clockwise)
SUN_ELEVATION_DEG = 40.0
SUN_ANGLE_DEG = 1.5        # angular diameter -> softness of baked shadows


def sun_direction():
    """Unit vector pointing from the ground TOWARDS the sun."""
    az = math.radians(SUN_AZIMUTH_DEG)
    el = math.radians(SUN_ELEVATION_DEG)
    return (math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el))


# Height channel: 16 bit split into R (high byte) and G (low byte).
HEIGHT_RANGE_M = 128.0     # 0 .. 128 m  -> ~2 mm precision

# Render quality
SAMPLES_MAIN = 64
SAMPLES_SUN = 32
AO_DISTANCE_M = 1.2
EDGE_MARGIN_PX = 4
