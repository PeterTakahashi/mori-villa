"""
Every dimension of the house, in metres.

Blender convention: X = east/west (long axis), Y = north/south, Z = up.
+Y faces the valley view (pool side); -Y is the arrival side.
These are the same numbers as src/world/dims.ts, with the web build's Y/Z
swapped to match Blender's Z-up world.
"""

# floating floor slab / deck
DECK_X = 11.6
DECK_Y0 = -6.4
DECK_Y1 = 8.4
DECK_Z = 3.6
SLAB_BOTTOM = 3.12

# glazed envelope
GLASS_X = 8.0
GLASS_Y0 = -4.4
GLASS_Y1 = 4.4
FLOOR_Z = 3.62
CEIL_Z = 6.8
GLASS_TOP = 6.72

# roof of level one — also the structural slab of the floor above
ROOF_BOTTOM = 6.86
ROOF_TOP = 7.26
ROOF_X = 12.4
ROOF_Y0 = -7.2
ROOF_Y1 = 9.2

# stair well cut through the level-one roof
WELL_X0 = -7.7
WELL_X1 = -5.5
WELL_Y0 = -3.9
WELL_Y1 = 1.2

# level two: a smaller volume set back over the western half, so the eastern
# half of the roof becomes an open terrace
L2_FLOOR_Z = 7.30
L2_CEIL_Z = 10.20
L2_GLASS_TOP = 10.12
L2_X0 = -8.0
L2_X1 = 1.6
L2_Y0 = -4.4
L2_Y1 = 4.4
L2_ROOF_BOTTOM = 10.26
L2_ROOF_TOP = 10.62
L2_ROOF_X0 = -9.8
L2_ROOF_X1 = 3.4
L2_ROOF_Y0 = -6.0
L2_ROOF_Y1 = 6.2

# roof terrace on the eastern half of the level-one roof
TERRACE_X0 = 2.2
TERRACE_X1 = 11.6
TERRACE_Y0 = -6.4
TERRACE_Y1 = 8.4
TERRACE_Z = 7.30

# external stair from the level-one deck up to the terrace
EXT_STAIR_X = 10.4
EXT_STAIR_Y0 = -6.0
EXT_STAIR_Y1 = -0.4

# closed corten sleeping volume
BED_X0 = 2.2
BED_X1 = 8.0

# infinity pool
POOL_X0 = -8.0
POOL_X1 = 1.0
POOL_Y0 = 5.2
POOL_Y1 = 8.2
WATER_Z = 3.63
POOL_FLOOR_Z = 2.15

# glass sauna pavilion on the west deck
SAUNA_X0 = -11.2
SAUNA_X1 = -8.6
SAUNA_Y0 = -1.3
SAUNA_Y1 = 1.3
SAUNA_TOP = 6.0

# arrival stair
STAIR_Y_TOP = -6.4
STAIR_Y_BOTTOM = -11.6
STAIR_HALF_W = 0.9

# support grid under the slab
COLUMN_XS = (-9.6, -4.8, 0.0, 4.8, 9.6)
COLUMN_YS = (-5.0, 6.8)

# roof columns standing on the deck
ROOF_COLUMNS = (
    (-10.6, -6.0), (-5.3, -6.0), (0.0, -6.0), (5.3, -6.0), (10.6, -6.0),
    (-10.6, 8.0), (-5.3, 8.0), (0.0, 8.0), (5.3, 8.0), (10.6, 8.0),
    (-10.6, 1.0), (10.6, 1.0),
)

SITE_SIZE = 300.0

# --- approach road and parking court -------------------------------------
# The road climbs out of the valley from the north-east and ends at a gravel
# court short of the house, so the last 12 m are walked.
ROAD_WIDTH = 4.6
ROAD_NODES = (
    (26.0, -132.0),
    (18.0, -96.0),
    (12.5, -70.0),
    (9.0, -50.0),
    (5.5, -36.0),
    (4.0, -27.5),
)
PARK_X0 = 0.4
PARK_X1 = 8.2
PARK_Y0 = -27.4
PARK_Y1 = -21.4
CAR_POS = (6.4, -24.6)
CAR_HEADING = 1.42
