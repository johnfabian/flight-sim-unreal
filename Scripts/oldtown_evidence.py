"""Verify packaged camera poses and frame statistics, then identify times for visual review."""
import csv
import json
import math
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import polygonize, unary_union

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'artifacts/keywest-old-town'
SAVED = ROOT/'Builds/KeyWestOldTown/Windows/Aeronaut/Saved'
CASES = [('previous_scenery_on_inland_route','WaterfrontReference','Reference-Quality'),
         ('old_town','KeyWestOldTown','Quality')]
W,H = 320,180


def read_poses(log):
    poses = []
    for line in log.read_text(encoding='utf-8-sig',errors='replace').splitlines():
        if 'FLYPAST_CAMERA ' not in line:
            continue
        index,*vectors,fov = line.split('FLYPAST_CAMERA ')[1].split(' | ')
        if int(index)!=len(poses):
            raise ValueError('Nonconsecutive camera frame in '+str(log))
        vectors = [[float(x) for x in re.findall(r'[XYZ]=([-\d.]+)',v)] for v in vectors]
        poses.append((*vectors,float(fov)))
    if len(poses)!=450:
        raise ValueError('Expected 450 camera poses in '+str(log))
    return poses


def blocks():
    scene = json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
    roads = [LineString(r['points']) for r in scene['roads'] if r['name'] in
             ('Whitehead Street','Fitzpatrick Street','Duval Street','Front Street','Greene Street')]
    parcels = list(polygonize(unary_union(roads)))
    result = []
    for where,count in [((-681,-3678),6),((-622,-3636),8)]:
        block, = [p for p in parcels if p.contains(Point(where))]
        selected = [b for b in scene['buildings'] if block.contains(Polygon(b['outer']).representative_point())]
        if len(selected)!=count:
            raise ValueError('Unexpected source footprint count')
        result.append([np.array([(n,e,b['height_m']*.8+b['ground_m']) for n,e in b['outer']]) for b in selected])
    return result


def projection(roof,pose):
    eye,forward,right,up,fov = pose
    rel = roof-np.asarray(eye)
    depth = rel@forward
    if depth.min()<=1.:
        return []
    focal = (W/2)/math.tan(math.radians(fov/2))
    xy = np.column_stack((W/2+focal*(rel@right)/depth,H/2-focal*(rel@up)/depth))
    return [tuple(p) for p in xy.tolist()]


def screen_change(poses):
    roofs = blocks()
    scores = [[],[]]
    for frame,pose in enumerate(poses):
        images = []
        for _,level,_ in CASES:
            path = SAVED/'FlypastFrames'/level/f'frame-{frame:04d}.png'
            with Image.open(path) as image:
                images.append(np.asarray(image.convert('RGB').resize((W,H)),dtype=np.int16))
        different = np.max(np.abs(images[0]-images[1]),axis=2)>20
        for j,block in enumerate(roofs):
            mask = Image.new('L',(W,H),0)
            draw = ImageDraw.Draw(mask)
            for roof in block:
                xy = projection(roof,pose)
                if xy:
                    draw.polygon(xy,fill=255)
            pixels = np.asarray(mask)>0
            scores[j].append(int((different & pixels).sum()))
    windows = []
    for j,series in enumerate(scores):
        # Favor continuous evidence over one strong frame around a cockpit strut.
        start = max(range(len(series)-29),key=lambda i:min(series[i:i+30]))
        minimum = min(series[start:start+30])
        if minimum<25:
            raise ValueError('Insufficient sustained change in the projected footprint of block '+str(j+1))
        # Review three real frame pairs. The old footprint is marked on the left;
        # the new render on the right stays clear for judging struts and roof lines.
        sheet = Image.new('RGB',(960,810))
        for row,frame in enumerate((start,start+15,start+29)):
            for column,(_,level,_) in enumerate(CASES):
                with Image.open(SAVED/'FlypastFrames'/level/f'frame-{frame:04d}.png') as shot:
                    thumb = shot.convert('RGB').resize((480,270))
                if column==0:
                    draw = ImageDraw.Draw(thumb)
                    for roof in roofs[j]:
                        poly = [(x*1.5,y*1.5) for x,y in projection(roof,poses[frame])]
                        if poly:
                            draw.line(poly+[poly[0]],fill=(255,187,62),width=1)
                sheet.paste(thumb,(column*480,row*270))
        sheet.save(OUT/f'cockpit-window-{j+1}.jpg',quality=94)
        windows.append(dict(start_frame=start,end_frame=start+29,start_seconds=round(start/15,2),
                            minimum_changed_pixels_at_320x180=minimum))
    return windows


def verified_benchmark(bench):
    stats = json.loads((bench/'Quality.json').read_bytes())
    checks = json.loads((bench/'ShowcaseChecks.json').read_bytes())
    rows = csv.DictReader((bench/'Quality-frames.csv').read_text(encoding='utf-8-sig').splitlines())
    timings = sorted(float(row['frame_ms']) for row in rows)
    n = len(timings)
    count = max(1,n//100)
    metrics = {'average_fps':1000*n/sum(timings),'p95_ms':timings[int(n*.95)],
               'one_percent_low_fps':1000*count/sum(timings[-count:]),
               'hitches_over_100ms':sum(ms>100 for ms in timings)}
    if not (n==stats['frames'] and checks['passed'] and stats['tour_clearance_pass'] and
            stats['tour_uninterrupted'] and stats['measured_simulation_seconds']>=60 and
            stats['verified_output']==stats['internal_resolution']=='1280x720' and
            all(abs(stats[k]-v)<.002 for k,v in metrics.items())):
        raise ValueError('Invalid packaged flight evidence for '+str(bench))
    stats['flight_checks'] = len(checks['checks'])
    stats['meets_average_target'] = stats['average_fps']>=28.5
    return stats


def main():
    report = {'previous_waterfront_original_route':verified_benchmark(
        OUT/'previous-route/Saved/Benchmarks/KeyWestWaterfront')}
    poses = []
    for key,level,stem in CASES:
        poses.append(read_poses(OUT/(stem+'-Frames.log')))
        stats = verified_benchmark(SAVED/'Benchmarks'/level)
        log = (OUT/(stem+'-Benchmark.log')).read_text(encoding='utf-8-sig',errors='replace')
        if re.search('Texture stream(?:ing)? pool.*over budget|Failed to compile Material|Default Material will be used in game',log,re.I):
            raise ValueError('Rendering or streaming error in '+level)
        with (OUT/(stem+'-Benchmark-gpu.csv')).open(encoding='utf-8-sig') as f:
            rows = list(csv.reader(f))[1:]
        stats['peak_sampled_device_mib'] = max(int(row[2].split()[0]) for row in rows)
        report[key]=stats
    if poses[0]!=poses[1]:
        raise ValueError('The logged camera poses do not match')
    report['candidate_cockpit_windows']=screen_change(poses[1])
    (OUT/'verified.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
