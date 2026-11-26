"""Dry Run Blender pipeline library (docs/ART_PIPELINE.md).

Run only inside Blender in background mode:
    blender.exe --background --factory-startup --python <batch build.py> -- <args>

Axes: models are authored in Blender with X = east, Y = north, Z = up, metres. That frame is congruent with
Unity's (X = east, Z = north, Y = up); the FBX export (export.py) writes it so Unity reads the same shape.
"""

VERSION = "1.0"
