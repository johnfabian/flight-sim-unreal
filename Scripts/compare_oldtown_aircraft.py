"""Capture the two aircraft on the same Old Town route using the standalone Windows game."""
import json
from datetime import datetime
from pathlib import Path
import re
import subprocess

import numpy as np
from PIL import Image

from waterfront_media import WIDTH, HEIGHT, HEADER, PUBLISHED, check_png, heading


ROOT = Path(__file__).resolve().parents[1]
WINDOWS = ROOT/'Builds/KeyWestOldTown/Windows'
GAME = WINDOWS/'Aeronaut/Binaries/Win64/Aeronaut.exe'
MAP = '/Game/KeyWestOldTown/KeyWestOldTown'
OLD_MODE = '/Game/Showcase/Blueprints/BP_CoastalGameMode.BP_CoastalGameMode_C'
CHASE_CM = 1520
VIEWS = [('chase','Chase camera'), ('cockpit','Pilot seat'),
         ('wing','Wing camera'), ('exterior','Front quarter')]


def capture(folder, url, matched_chase=None):
    folder.mkdir(parents=True)
    log = folder/'capture.log'
    args = [str(GAME),url,'-dx11','-windowed','-ResX=1280','-ResY=720','-ForceRes',
            '-RenderOffScreen','-unattended','-nosplash','-nosound','-usefixedtimestep','-fps=30',
            '-AeronautPreset=Quality','-AeronautAutoTour','-AeronautBenchmark','-AeronautShots',
            '-AeronautCaptureOnly','-AeronautAircraftReview',f'-userdir={folder}',f'-abslog={log}']
    if matched_chase is not None:
        args.append(f'-AircraftReviewChaseCm={matched_chase}')
    subprocess.run(args,cwd=WINDOWS,check=True,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW)
    lines = log.read_text(encoding='utf-8-sig',errors='replace')
    if 'AERONAUT_CAPTURE_COMPLETE' not in lines or 'AERONAUT_RENDER_RESOLUTION internal=1280x720 output=1280x720' not in lines:
        raise ValueError(f'Incomplete native 720p game capture in {log}')
    if re.search(r'Failed to compile Material|Default Material will be used in game|Fatal error:',lines,re.I):
        raise ValueError(f'Render failure in {log}')
    asset = re.search(r'AERONAUT_AIRCRAFT_REVIEW pawn=(\S+) airframe=(\S+) configured_chase_cm=([\d.]+) captured_chase_cm=([\d.]+)',lines)
    poses = re.findall(r'AERONAUT_AIRCRAFT_REVIEW_POSE (.+)',lines)
    if not asset or [p.split()[0] for p in poses] != ['1','2','3','4']:
        raise ValueError(f'Missing aircraft identity or review poses in {log}')
    images = sorted((folder/'Saved/ShowcaseCaptures/AircraftReview').glob('view-*.png'))
    if len(images)!=len(VIEWS):
        raise ValueError(f'Expected four game screenshots in {folder}')
    for path in images:
        check_png(path)
    return dict(pawn=asset[1],mesh=asset[2],configured_chase_cm=float(asset[3]),
                captured_chase_cm=float(asset[4]),poses=poses),images


def main():
    if not GAME.is_file():
        raise FileNotFoundError(GAME)
    run = ROOT/'artifacts/aircraft-review'/datetime.now().strftime('%Y%m%d-%H%M%S')
    print(f'Review evidence: {run}',flush=True)
    before,old_shots = capture(run/'previous',MAP+'?game='+OLD_MODE,matched_chase=CHASE_CM)
    after,new_shots = capture(run/'updated',MAP)
    if before['captured_chase_cm']!=CHASE_CM or after['configured_chase_cm']!=CHASE_CM or after['captured_chase_cm']!=CHASE_CM:
        raise ValueError('The captured chase distance must match the authored Sandpiper distance')
    if before['mesh'] == after['mesh'] or before['pawn'] == after['pawn']:
        raise ValueError(f'Expected different aircraft. Saw {before["mesh"]} and {after["mesh"]}')
    if before['poses'] != after['poses']:
        raise ValueError('The flight state or camera pose differs between recordings')
    counts = {}
    output = run/'comparisons'
    output.mkdir()
    for (name,title),old,new in zip(VIEWS,old_shots,new_shots):
        with Image.open(old) as a, Image.open(new) as b:
            a,b = a.convert('RGB'),b.convert('RGB')
            delta = np.abs(np.asarray(a,dtype=np.int16)-np.asarray(b,dtype=np.int16))
            counts[name] = int((delta.max(axis=2)>15).sum())
            if counts[name]==0:
                raise ValueError(f'Identical screenshots in {title}')
            canvas = Image.new('RGB',(WIDTH*2,HEIGHT+HEADER))
            canvas.paste(heading(title,('Previous aircraft','Updated aircraft')))
            canvas.paste(a,(0,HEADER))
            canvas.paste(b,(WIDTH,HEADER))
            canvas.save(output/f'key-west-aircraft-{name}.jpg',quality=94,subsampling=0)
    (run/'verified.json').write_text(json.dumps(dict(previous=before,updated=after,
        changed_pixels=counts),indent=2)+'\n',encoding='utf-8')
    PUBLISHED.mkdir(parents=True,exist_ok=True)
    for image in output.glob('*.jpg'):
        image.replace(PUBLISHED/image.name)
    print('Matched four views.',counts,flush=True)


if __name__=='__main__':
    main()
