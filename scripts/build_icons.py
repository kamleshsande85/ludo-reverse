"""Generate consistent install icons from the approved Ludo Reverse artwork."""
import sys
from pathlib import Path
from PIL import Image

source = Image.open(sys.argv[1]).convert("RGB")
target = Path(sys.argv[2])
target.mkdir(parents=True, exist_ok=True)
for filename, size in (("icon-192.png",192),("icon-512.png",512),("apple-touch-icon.png",180)):
    source.resize((size,size),Image.Resampling.LANCZOS).save(target/filename,optimize=True)
# Keep all artwork within the circular maskable safe zone.
mask = Image.new("RGB",(512,512),"#0e1424")
art = source.resize((350,350),Image.Resampling.LANCZOS)
mask.paste(art,(81,81))
mask.save(target/"icon-maskable-512.png",optimize=True)
