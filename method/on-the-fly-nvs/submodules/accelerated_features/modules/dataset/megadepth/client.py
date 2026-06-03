"""Optional remote dataset client placeholders for the vendored XFeat code.

The on-the-fly NVS reproduction does not use XFeat's MegaDepth training loader.
The upstream helper imports these names for internal S3-backed datasets, so this
shim keeps the vendored package importable in offline benchmark environments.
"""

MEGADEPTH_CLIENT = None
SCANNET_CLIENT = None
