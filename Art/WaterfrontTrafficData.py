"""Validate two short harbour circuits and sample NOAA's local seafloor survey."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
import rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer
from shapely import contains_xy
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
import KeyWestHarbourFleet as fleet_source
import KeyWestBoats as boats

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'Art/KeyWestWaterfront/Data'
SOURCE = 'https://noaa-nos-coastal-lidar-pds.s3.us-east-1.amazonaws.com/dem/NGS_FL_key_west_DEM_2016_6366/2016_key_west_mosaic_m6366.tif'
METADATA = 'https://www.fisheries.noaa.gov/inport/item/48372'
BOUNDS = (-1060.,-4380.,-292.,-3612.)  # north-min, east-min, north-max, east-max, metres


def sample_circuit(n,e,heading,h,r,d):
    d %= 4*h+2*math.pi*r
    if d<2*h: x,y=-h+d,-r
    elif d<2*h+math.pi*r:
        t=(d-2*h)/r
        x,y=h+r*math.sin(t),-r*math.cos(t)
    elif d<4*h+math.pi*r: x,y=h-(d-2*h-math.pi*r),r
    else:
        t=(d-4*h-math.pi*r)/r
        x,y=-h-r*math.sin(t),r*math.cos(t)
    a=math.radians(heading)
    return n+x*math.cos(a)-y*math.sin(a), e+x*math.sin(a)+y*math.cos(a)


def routes(scene,fleet):
    obstacle=fleet_source.harbour_obstacles(scene)['blocked']
    models={m['asset']:m for m in fleet['models']}
    vessels=unary_union([boats._world_footprint(models[r['asset']],r) for r in fleet['placements']])
    circuits=[]
    occupied=[]
    for name,asset,n,e,yaw,h,r,speed in (
        ('Outbound fishing boat','KWB_WorkFishing',-765,-3977,-14,65,26,3.2),
        ('Channel cruiser','KWB_MotorCruiser',-540,-4090,23,85,33,4.1)):
        length,beam,_=models[asset]['dimensions_m']
        lap=4*h+2*math.pi*r
        # Conservative envelope encloses the full hull and both wake shoulders,
        # including the curved, 1 m chord approximation to the runtime circuit.
        envelope=max(length*.6,beam*.46+7*speed*.22)+.20
        found=False
        for dn,de in [(0,0),(0,-20),(0,-40),(20,-40),(-20,-55),(0,-70),(40,-20)]:
            center=(n+dn,e+de)
            points=[sample_circuit(*center,yaw,h,r,lap*i/math.ceil(lap)) for i in range(math.ceil(lap))]
            path=LineString(points+[points[0]])
            area=path.buffer(envelope)
            if area.distance(obstacle)<1 or area.distance(vessels)<8 or any(area.distance(o)<8 for o in occupied):
                continue
            occupied.append(area)
            circuits.append(dict(label=name,asset=asset,center_m=center,yaw=yaw,half_m=h,radius_m=r,speed_mps=speed,
                                 initial_distance_m=h,beam_m=beam,length_m=length,lap_m=lap,
                                 footprint_clearances_m=dict(buffered_hazards=area.distance(obstacle),boats=area.distance(vessels))))
            found=True
            break
        if not found: raise ValueError('No verified wet circuit for '+asset)
    moorings=sorted((r for r in fleet['placements'] if r['state']=='moored'),
                    key=lambda r:math.dist(r['position_m'][:2],(-737,-3742)))[:5]
    return dict(circuits=circuits,rocking_moorings=[{k:r[k] for k in ('asset','id','position_m','yaw_deg','scale')} for r in moorings],
                between_circuit_envelopes_m=occupied[0].distance(occupied[1]))


def local_survey(scene,fetch):
    clip=OUT/'NOAA_2016_Waterfront.tif'
    project=scene['projection']
    origin=scene['origin_wgs84']
    n0,e0,n1,e1=BOUNDS
    def wgs(n,e): return origin['lon']+e/project['east_scale'],origin['lat']+n/project['north_scale']
    utm=Transformer.from_crs('EPSG:4326','EPSG:32617',always_xy=True)
    xs,ys=zip(*(utm.transform(*wgs(n,e)) for n in (n0,n1) for e in (e0,e1)))
    if fetch:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='25'):
            with rasterio.open('/vsicurl/'+SOURCE) as dataset:
                if dataset.crs.to_epsg()!=32617 or dataset.res!=(1.,1.) or dataset.nodata!=-9999:
                    raise ValueError('Unexpected NOAA grid')
                window=from_bounds(math.floor(min(xs))-2,math.floor(min(ys))-2,math.ceil(max(xs))+2,math.ceil(max(ys))+2,dataset.transform)
                data=dataset.read(1,window=window)
                with rasterio.open(clip,'w',driver='GTiff',height=data.shape[0],width=data.shape[1],count=1,
                                   dtype=data.dtype,crs=dataset.crs,transform=dataset.window_transform(window),
                                   nodata=dataset.nodata,compress='deflate') as dest:
                    dest.write(data,1)
    with rasterio.open(clip) as dataset:
        resolution=3
        size=int((n1-n0)/resolution)
        rr,cc=np.indices((size,size))
        north=n1-(rr+.5)*resolution
        east=e0+(cc+.5)*resolution
        lon,lat=wgs(north,east)
        x,y=utm.transform(lon,lat)
        cols,rows=~dataset.transform*(x,y)
        values=dataset.read(1)[np.floor(rows).astype(int),np.floor(cols).astype(int)]
        land=unary_union([Polygon(p['outer'],p.get('holes',[])) for p in scene['land_polygons']])
        water=~contains_xy(land,north,east)
        valid=water & np.isfinite(values) & (values!=dataset.nodata) & (values<-.25) & (values>-35)
        if valid.sum()<200: raise ValueError('Insufficient measured submerged coverage')
        # A local negative orthometric elevation is an optical-depth proxy, never a tide-corrected sounding.
        texture=np.zeros((size,size,3),dtype=np.uint8)
        texture[:,:,0]=np.where(valid,np.clip(-values/7,0,1)*255,0).astype(np.uint8)
        texture[:,:,1]=valid.astype(np.uint8)*255
        Image.fromarray(texture).save(OUT/'WaterfrontSurveyMask.png')
    return dict(source=SOURCE,metadata=METADATA,acquired='2016-04-19/2016-04-25',
                source_projection='EPSG:32617, 1 metre',source_vertical='Orthometric metres via GEOID12B, per NOAA processing step 3',
                local_bounds_ne=BOUNDS,output_pixel_metres=resolution,wet_pixels=int(water.sum()),
                submerged_sample_pixels=int(valid.sum()),wet_coverage=float(valid.sum()/water.sum()),
                min_max_submerged_elevation_m=[float(values[valid].min()),float(values[valid].max())],
                clip_sha256=hashlib.sha256(clip.read_bytes()).hexdigest(),
                mask_sha256=hashlib.sha256((OUT/'WaterfrontSurveyMask.png').read_bytes()).hexdigest(),
                use='Red=depth proxy divided by 7m. Green=valid wet sample. Missing survey cells retain the authored optical water model.')


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--fetch-depth',action='store_true',help='Fetch exactly the waterfront window from NOAA')
    args=args.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    scene=json.loads(fleet_source.SCENE.read_bytes())
    fleet=json.loads(fleet_source.OUTPUT.read_bytes())
    data=routes(scene,fleet)
    data['depth']=local_survey(scene,args.fetch_depth)
    (OUT/'waterfront-traffic.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(data['depth']))
