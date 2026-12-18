# Offline depth asset

This directory is shipped with Floor Engine so panorama floor-mask analysis is
fully offline. `local_depth.py` verifies model availability and exposes a
normalized relative-depth map plus depth edges. If the file is damaged or
missing, geometry analysis reports the model as unavailable and routes the
result to local calibration instead of silently treating depth as valid.
