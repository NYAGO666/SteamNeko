"""The public build excludes the design module entirely."""
from importlib.util import find_spec

AUTHOR = find_spec("neko.media.image.border_design") is not None
