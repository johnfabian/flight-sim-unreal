"""Rebuild the shipped atlas from the two credited tone-mapped JPG downloads."""
import hashlib
import json
from pathlib import Path
import sys
from PIL import Image


def build(source):
    here=Path(__file__).resolve().parent
    manifest=json.loads((here/'retail_rooms.json').read_bytes())
    atlas=Image.new('RGB',(2048,2048))
    for i,entry in enumerate(manifest['rows']):
        file=source/(entry['asset']+'.jpg')
        if hashlib.sha256(file.read_bytes()).hexdigest()!=entry['sha256']:
            raise ValueError('Source checksum mismatch for '+file.name)
        with Image.open(file) as im:
            atlas.paste(im.convert('RGB').resize((2048,1024),Image.Resampling.LANCZOS),(0,i*1024))
    atlas.save(here/manifest['atlas'],quality=92,subsampling=0,optimize=True)


if __name__=='__main__':
    build(Path(sys.argv[1]))
