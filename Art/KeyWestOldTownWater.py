"""Author the Old Town optical water atlas from local imagery and NOAA chart bands."""
import argparse
from datetime import datetime,timezone
import hashlib
import html
import json
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
from PIL import Image, ImageFilter
from rasterio.features import rasterize
from rasterio.transform import from_origin
from shapely.geometry import box, shape, mapping, Polygon, LineString
from shapely import transform


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'Art/KeyWestOldTown/Data'
IMAGE_INDEX = ROOT/'Art/KeyWestDetail/Ground/Data/imagery.json'
SCENE = ROOT/'Art/KeyWest/Data/scene.json'
BOUNDS = (-1200., -4428.8, 28.8, -3200.)  # north/east metres
SIZE = 1024
PIXEL = 1.2
TILES = [f'oldtown_r{r}_c{c}' for r in range(2) for c in range(2)]
SERVICE = 'https://encdirect.noaa.gov/arcgis/rest/services/encdirect/enc_harbour/MapServer'
EDITION_LIST = 'https://www.charts.noaa.gov/ENCs/ENCsIndvDole.shtml'
CHART = 'NOAA-ENC-local-depth.geojson'
ATLAS = 'OldTownWaterOptics.png'
VIEW = {'eye_neu_m': [-915,-4200,91], 'target_neu_m': [-785,-3835,1], 'fov': 58}
LOW_VIEW = {'eye_neu_m': [-805,-3875,9], 'target_neu_m': [-794,-3846,.6], 'fov': 60}
GRID = from_origin(BOUNDS[1],BOUNDS[2],PIXEL,PIXEL)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download_chart(scene,folder):
    lat,lon = (scene['origin_wgs84'][axis] for axis in ('lat','lon'))
    north,east = (scene['projection'][axis] for axis in ('north_scale','east_scale'))
    s,w,n,e = BOUNDS
    bbox = box(lon+w/east,lat+s/north,lon+e/east,lat+n/north)
    features = []
    for layer in (227,228):
        params = dict(geometry=','.join(map(str,bbox.bounds)),geometryType='esriGeometryEnvelope',
                      inSR=4326,outSR=4326,spatialRel='esriSpatialRelIntersects',where='1=1',
                      outFields='OBJECTID,DRVAL1,DRVAL2,DSNM',returnGeometry='true',
                      maxAllowableOffset=.000003,geometryPrecision=7,f='geojson')
        url = f'{SERVICE}/{layer}/query?'+urlencode(params)
        with urlopen(url,timeout=40) as reader:
            data = json.load(reader)
        if 'features' not in data or data.get('exceededTransferLimit') or data.get('properties',{}).get('exceededTransferLimit'):
            raise ValueError('Incomplete NOAA response for layer '+str(layer)+': '+str(data.get('error')))
        for f in data['features']:
            clipped = shape(f['geometry']).intersection(bbox)
            if clipped.area<=0:
                continue
            props = dict(f['properties'],layer=layer)
            features.append(dict(type='Feature',properties=props,geometry=mapping(clipped)))
    if not features:
        raise ValueError('No NOAA depth areas in this harbour window')
    features.sort(key=lambda f:(f['properties']['layer'],f['properties']['OBJECTID']))
    with urlopen(EDITION_LIST,timeout=40) as reader:
        catalogue = reader.read().decode('utf-8','replace')
    cell_versions = {}
    charts = {str(f['properties']['DSNM']).split('.')[0] for f in features}
    for row in re.findall(r'<tr\b[^>]*>.*?</tr>',catalogue,flags=re.I|re.S):
        fields = [html.unescape(re.sub('<[^>]+>','',item)).strip() for item in
                  re.findall(r'<td\b[^>]*>(.*?)</td>',row,flags=re.I|re.S)]
        if len(fields)>=5 and fields[0] in charts:
            cell_versions[fields[0]]=dict(edition=fields[1],edition_date=fields[2],
                update=fields[3],update_date=fields[4])
    if set(cell_versions)!=charts:
        raise ValueError('Missing NOAA edition-list entry for '+str(charts))
    (folder/CHART).write_text(json.dumps(dict(type='FeatureCollection',features=features,
        attribution='NOAA Office of Coast Survey, ENC Direct to GIS, harbour depth/dredged areas',
        source=SERVICE,queried_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
        catalogue_source=EDITION_LIST,catalogue_entries=cell_versions),separators=(',',':'))+'\n')


def paint(items,fill=0,dtype='uint8'):
    return rasterize(items,out_shape=(SIZE,SIZE),fill=fill,transform=GRID,dtype=dtype) if items else np.full((SIZE,SIZE),fill,dtype=dtype)


def geo_east_north(geom):
    # Dataset convention is north/east; rasterio expects east/north.
    return transform(geom,lambda n,e:(e,n),interleaved=False)


def blur(array,radius):
    image = Image.fromarray(np.uint8(np.clip(array,0,1)*255+.5))
    return np.asarray(image.filter(ImageFilter.GaussianBlur(radius)),dtype=np.float32)/255


def generate(folder=OUT):
    scene = json.loads(SCENE.read_bytes())
    image_data = json.loads(IMAGE_INDEX.read_bytes())
    tiles = {t['id']:t for t in image_data['tiles']}
    photo = np.zeros((SIZE,SIZE,3),dtype=np.uint8)
    for name in TILES:
        t = tiles[name]
        filename = ROOT/t['file']
        if digest(filename)!=t['sha256'] or t['acquisition_date']!='2023-01-16':
            raise ValueError('Unexpected registered aerial source '+name)
        n,e,N,E = t['bounds_ne']
        row,col = round((BOUNDS[2]-N)/PIXEL),round((e-BOUNDS[1])/PIXEL)
        if abs((E-e)/PIXEL-512)>.001 or abs((N-n)/PIXEL-512)>.001:
            raise ValueError('Unexpected aerial registration')
        with Image.open(filename) as source:
            photo[row:row+512,col:col+512] = source.convert('RGB').resize((512,512),Image.Resampling.BOX)
    land = paint([(geo_east_north(Polygon(p['outer'],p.get('holes',[]))),1) for p in scene['land_polygons']])
    wet = land==0
    structures = []
    for p in scene['piers']:
        coords = p['points']
        footprint = Polygon(coords) if coords[0]==coords[-1] else LineString(coords).buffer(p['width_m']/2)
        structures.append((geo_east_north(footprint.buffer(4)),1))
    # Broad water-only optical contrast, excluding pale roofs, white boats,
    # dark jetties and bright wakes. Individual photographic objects never render.
    r,g,b = np.moveaxis(photo.astype(np.float32),-1,0)
    clean = wet & (paint(structures)==0) & (g>r+14) & (b>r+7) & (g>106) & (g<227)
    brightness = np.clip((g-152)/52,0,1)
    def local_average(radius):
        count = blur(clean,radius)
        return np.where(count>.035,blur(clean*brightness,radius)/np.maximum(count,.035),.47)
    local,regional = local_average(7),local_average(33)
    sand = np.clip(.47+(local-regional)*2.5+(regional-.5)*.66,.02,.98)

    # Terrain shelters the surface downwind. Six finite upwind distances span
    # up to 230 m. Outside the square use unblocked water, never a wrapped coast.
    solid = np.pad(land,220,mode='constant')
    shade = np.zeros((SIZE,SIZE),dtype=np.float32)
    for distance,weight in [(8,.27),(20,.23),(42,.18),(80,.14),(140,.11),(230,.07)]:
        # Source wind from ENE. North increases upward and east to the right.
        row = 220-round(distance*.383/PIXEL)
        col = 220+round(distance*.924/PIXEL)
        shade += weight*solid[row:row+SIZE,col:col+SIZE]
    shelter = blur(shade,4)

    chart_path = folder/CHART
    chart_source = json.loads(chart_path.read_bytes())
    fts = chart_source['features']
    lat,lon = (scene['origin_wgs84'][i] for i in ('lat','lon'))
    north,east = (scene['projection'][i] for i in ('north_scale','east_scale'))
    def convert(x,y):
        return (np.asarray(x)-lon)*east,(np.asarray(y)-lat)*north
    zones = []
    for f in fts:
        p = f['properties']
        lo,hi = p.get('DRVAL1'),p.get('DRVAL2')
        if lo is None or not (-5<=lo<=100):
            continue
        # A conservative interpolation of each chart interval; not point depths.
        proxy = max(0,lo) + min(max(0,(hi or lo)-lo)*.4,1.0)
        geom = transform(shape(f['geometry']),convert,interleaved=False)
        zones.append((p['layer'],lo,geom,np.clip(proxy/12,0,1)))
    zones.sort(key=lambda z:(z[0],-z[1]))
    chart = paint([(z[2],float(z[3])) for z in zones],fill=-1,dtype='float32')
    known = (chart>=0)&wet
    if not np.any(known):
        raise ValueError('Registered chart has no submerged coverage')
    # Smooth contour transitions without extending a value into unknown water.
    coverage = blur(known,4)
    depth = blur(np.where(known,chart,0),4)/np.maximum(coverage,.008)
    chart_percentiles=(12*np.percentile(depth[known],[10,50,90])).round(2).tolist()

    # Preserve prior measured NOAA samples. The source survey is a separate,
    # validated 2016 orthometric-elevation proxy in the inherited water material.
    prev = ROOT/'Art/KeyWestWaterfront/Data'
    survey = json.loads((prev/'waterfront-traffic.json').read_bytes())['depth']
    surveyfile = prev/'WaterfrontSurveyMask.png'
    if digest(surveyfile)!=survey['mask_sha256']:
        raise ValueError('Unexpected waterfront survey')
    survey_pixels = np.asarray(Image.open(surveyfile))
    valid = survey_pixels[:,:,1]>0
    s,w,n,e = survey['local_bounds_ne']
    yy,xx = np.indices((SIZE,SIZE))
    ns = BOUNDS[2]-(yy+.5)*PIXEL
    es = BOUNDS[1]+(xx+.5)*PIXEL
    sy = np.floor((n-ns)/(n-s)*valid.shape[0]).astype(int)
    sx = np.floor((es-w)/(e-w)*valid.shape[1]).astype(int)
    inside = (sy>=0)&(sy<valid.shape[0])&(sx>=0)&(sx<valid.shape[1])
    measured = np.zeros_like(wet)
    measured[inside] = valid[sy[inside],sx[inside]]
    measured &= wet
    use_chart = known & ~measured
    # Both survey and chart share a 12 m optical scale in this atlas. In the
    # separate source survey texture, red=1 represents 7 m, not 12 m.
    depth[measured] = survey_pixels[sy[measured],sx[measured],0]/255*(7/12)
    valid_optics = use_chart|measured
    channels = np.stack((np.where(valid_optics,depth,0),sand,shelter,valid_optics),axis=-1)
    encoded = np.uint8(np.clip(channels,0,1)*255+.5)
    folder.mkdir(parents=True,exist_ok=True)
    Image.fromarray(encoded).save(folder/ATLAS)
    record = dict(bounds_ne_m=list(BOUNDS),pixel_m=PIXEL,size=SIZE,mask_sha256=digest(folder/ATLAS),
        depth_source=SERVICE,chart_sha256=digest(chart_path),chart_features=len(fts),
        chart_query_utc=chart_source['queried_utc'],catalogue_entries=chart_source['catalogue_entries'],
        catalogue_source=chart_source['catalogue_source'],
        chart_cells=sorted({f['properties'].get('DSNM') for f in fts}),
        wet_pixels=int(wet.sum()),chart_coverage_wet_pixels=int(known.sum()),eligible_aerial_pixels=int(clean.sum()),
        previous_survey_wet_pixels=int((measured&wet).sum()),chart_applied_wet_pixels=int(use_chart.sum()),
        optical_bottom_percentiles=np.percentile(sand[clean],[10,50,90]).round(3).tolist(),
        shelter_percentiles=np.percentile(shelter[wet],[10,50,90]).round(3).tolist(),
        wet_chart_depth_proxy_percentiles_m=chart_percentiles,
        imagery=[{k:tiles[name][k] for k in ('file','id','sha256','acquisition_date','export_url','license')} for name in TILES],
        chart_attribution='NOAA Office of Coast Survey, United States government work. ENC Direct data is not for navigation.',
        channels='R=optical depth proxy / 12 m premultiplied by A; G=inferred light-bottom response; B=modeled wind shelter; A=chart or earlier valid survey coverage. UV east/right and north/up.',
        source_geometry='OpenStreetMap contributors, ODbL; land and pier footprint masks from cached project map',
        limits='Chart depth intervals are optical proxies, not navigation or point soundings. Light/dark shallow-bottom color is inferred from filtered water pixels, not a surveyed sand or seagrass classification. Wind shelter is modeled for a fixed ENE breeze. Source survey takes precedence over chart areas.',
        high_camera=VIEW,low_camera=LOW_VIEW)
    (folder/'water-optics.json').write_text(json.dumps(record,indent=2)+'\n')
    return record


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch-chart',action='store_true',help='Refresh the clipped NOAA depth-band cache')
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    if args.fetch_chart:
        download_chart(json.loads(SCENE.read_bytes()),OUT)
    r=generate()
    print({k:r[k] for k in ('wet_pixels','chart_coverage_wet_pixels','eligible_aerial_pixels','chart_cells')})
