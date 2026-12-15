"""LOD reconstruction and rail support seating for the locked inputs."""

MAN = "baked/manifest.json"
RAIL = "rail_clearance_map.gd"
GLB = "models/railway/railway.glb"
BRIDGE = "models/bridges/build-estuary-truss.glb"
LAYERS = ("path", "lod1_path", "lod2_path", "lod3_path")
TILES = ["tile_" + s for s in ("-4_-1", "-3_-1", "-2_-1", "-1_-1", "0_-1", "1_-1", "1_0", "2_0", "3_0")]
