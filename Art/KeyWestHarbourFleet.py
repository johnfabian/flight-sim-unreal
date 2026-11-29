"""Place existing Blender boat meshes in the additive Key West harbour map."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import random
import tempfile

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.prepared import prep

import KeyWestBoats as boats


ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / 'Art/KeyWest/Data/scene.json'
BASE = ROOT / 'Art/KeyWestDetail/Data/fleet.json'
OUTPUT = ROOT / 'Art/KeyWestHarbour/Data/fleet.json'
SEED = 20261117
DOCKED_TARGET = 168


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def harbour_obstacles(scene):
    obstacles = boats._obstacles(scene)
    # Closed OSM pier outlines have solid deck interiors. Inland ponds inside
    # islands also look like open water to a coastline-only point test.
    solids = [obstacles['blocked']]
    for pier in scene['piers']:
        points = pier['points']
        if len(points) >= 4 and points[0] == points[-1]:
            solids.append(Polygon(points).buffer(boats.CLEARANCE['pier_m']))
    for land in scene['land_polygons']:
        solids.extend(Polygon(hole).buffer(boats.CLEARANCE['coast_m']) for hole in land.get('holes', []))
    obstacles['blocked'] = unary_union(solids)
    obstacles['prepared'] = prep(obstacles['blocked'])
    return obstacles


def pier_segments(scene):
    for pier in scene['piers']:
        points = pier['points']
        if pier['kind'] != 'pier' or points[0] == points[-1] or pier.get('bridge'):
            continue
        for index, (a, b) in enumerate(zip(points, points[1:])):
            length = math.dist(a, b)
            if length >= 9.5:
                yield pier['id'], index, a, b, length, float(pier['width_m'])


def build(scene, base):
    rng = random.Random(SEED)
    obstacles = harbour_obstacles(scene)
    models = {m['asset']: m for m in base['models']}
    placements, footprints = [], []

    def try_place(record):
        footprint = boats._world_footprint(models[record['asset']], record)
        if boats._reason(footprint, obstacles, footprints):
            return False
        placements.append(record)
        footprints.append(footprint)
        return True

    # Keep the existing tour close-up intact as well as safe outlying boats.
    for record in base['placements']:
        try_place(record)
    segments = sorted(pier_segments(scene), key=lambda s: (s[0], s[1]))
    rng.shuffle(segments)
    docked = 0
    for fraction in (.5, .2, .8):
        for pier_id, index, a, b, length, width in segments:
            if docked >= DOCKED_TARGET:
                break
            dx, dy = (b[0]-a[0])/length, (b[1]-a[1])/length
            # A short finger suits a skiff, while longer quay faces can take
            # a charter or fishing boat. Keep the stern and bow inside its ends.
            names = [name for name, model in models.items()
                     if model['dimensions_m'][0] * 1.07 / 2 + .5 <= min(fraction, 1-fraction)*length]
            if not names:
                continue
            for side in rng.sample((-1, 1), 2):
                model = models[rng.choice(names)]
                scale = round(rng.uniform(.87, 1.07), 4)
                offset = width/2 + boats.CLEARANCE['pier_m'] + model['dimensions_m'][1]*scale/2 + rng.uniform(.18, 1.0)
                n = a[0] + (b[0]-a[0])*fraction - dy*side*offset
                e = a[1] + (b[1]-a[1])*fraction + dx*side*offset
                yaw = math.degrees(math.atan2(dy, dx)) + rng.choice((0, 180))
                record = dict(id=f'berth-{docked:03d}', asset=model['asset'],
                              position_m=[round(n, 4), round(e, 4), 0], yaw_deg=round(yaw % 360, 4),
                              scale=[scale]*3, state='moored', route=[], placement_zone='mapped_pier',
                              pier_id=pier_id, segment_index=index, placement_source='Inferred berth beside a mapped pier')
                if try_place(record):
                    docked += 1
                    break

    # Southern approach fishing grounds and the waters north of Old Town.
    # Distinct concentrations and prevailing bow headings read better at altitude
    # than uniform random sprinkling. These are illustrative, stationary craft.
    for zone, center, spread, heading, wanted, names in (
        ('airport_offshore_fishing', (-2420, 1600), (250, 590), 76, 18,
         ('CenterConsole', 'Sportfisher', 'WorkFishing', 'CenterConsole')),
        ('western_anchorage', (480, -3640), (290, 240), 80, 28,
         ('Sailboat', 'Sailboat', 'MotorCruiser', 'CenterConsole')),
    ):
        accepted = 0
        for attempt in range(1600):
            if accepted >= wanted:
                break
            n, e = [round(rng.gauss(c, s), 4) for c, s in zip(center, spread)]
            scale = round(rng.uniform(.85, 1.08), 4)
            record = dict(id=f'{zone}-{accepted:03d}', asset='KWB_'+rng.choice(names),
                          position_m=[n, e, 0], yaw_deg=round(rng.gauss(heading, 18) % 360, 4),
                          scale=[scale]*3, state='anchored', route=[], placement_zone=zone,
                          placement_source='Inferred stationary offshore vessel')
            if try_place(record):
                accepted += 1
    zones = Counter(r['placement_zone'] for r in placements)
    fleet = dict(schema=1, units=base['units'], axes=base['axes'], seed=SEED,
                 models=base['models'], clearance_m=boats.CLEARANCE, hero_cluster=base['hero_cluster'],
                 placements=placements, statistics=dict(placements=len(placements), zones=dict(sorted(zones.items())),
                        types=dict(sorted(Counter(r['asset'] for r in placements).items())),
                        distinct_used_piers=len({r['pier_id'] for r in placements if 'pier_id' in r})),
                 provenance=base['provenance'].copy())
    return fleet


def validate(scene, base, fleet):
    models = {m['asset']: m for m in boats.make_models(boats._TestBatch, lambda *args, **kwargs: None)}
    if fleet['models'] != base['models'] or list(models.values()) != fleet['models']:
        raise ValueError('Fleet footprint catalog differs from authored boat geometry')
    obstacles = harbour_obstacles(scene)
    accepted, ids = [], set()
    segments = {(s[0], s[1]): s for s in pier_segments(scene)}
    zones = Counter(r['placement_zone'] for r in fleet['placements'])
    if not (300 <= len(fleet['placements']) <= 360 and 150 <= zones['mapped_pier'] <= DOCKED_TARGET):
        raise ValueError(f'Insufficient or over-budget working harbour: {zones}')
    min_gap = math.inf
    for record in fleet['placements']:
        name = record['asset']
        scale = record['scale']
        if (name not in models or record['id'] in ids or record['route'] or
                len(scale) != 3 or len(set(scale)) != 1 or not (.80 <= scale[0] <= 1.10) or
                len(record['position_m']) != 3 or record['position_m'][2] != 0 or
                not all(math.isfinite(v) for v in [*record['position_m'], record['yaw_deg']])):
            raise ValueError('Invalid boat transform, asset, ID or route')
        ids.add(record['id'])
        hull = boats._world_footprint(models[name], record)
        reason = boats._reason(hull, obstacles, [])
        gap = min((hull.distance(other) for other in accepted), default=math.inf)
        if reason or gap < boats.CLEARANCE['between_boats_m']:
            raise ValueError(f"Invalid boat {record['id']}: {reason or 'separation'}")
        min_gap = min(gap, min_gap)
        accepted.append(hull)
        if record['placement_zone'] == 'mapped_pier':
            _, _, a, b, length, width = segments[record['pier_id'], record['segment_index']]
            along = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
            angle = (record['yaw_deg'] - along + 90) % 180 - 90
            pier = LineString([a,b])
            gap_to_deck = hull.distance(pier) - width/2
            if (record['state'] != 'moored' or abs(angle) > .01 or
                    not boats.CLEARANCE['pier_m'] <= gap_to_deck <= boats.CLEARANCE['pier_m'] + 3 or
                    not 0 < pier.project(Point(*record['position_m'][:2])) < length):
                raise ValueError('Moored vessel is misplaced at its surveyed pier segment')
        elif record['state'] != 'anchored':
            raise ValueError('Offshore vessel should be anchored')
    if not set(base['hero_cluster']['placement_ids']).issubset(ids):
        raise ValueError('A tour close-up vessel was removed')
    return dict(passed=True, checked_placements=len(accepted), minimum_pair_separation_m=min_gap,
                full_rotated_all_parts_footprint=True, closed_decks_and_inland_ponds_excluded=True,
                mapped_pier_alignment_checked=True, moving_routes=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    scene = json.loads(SCENE.read_bytes())
    base = json.loads(BASE.read_bytes())
    source = dict(source_scene_sha256=digest(SCENE), source_fleet_sha256=digest(BASE),
                  boat_generator_sha256=digest(Path(boats.__file__)), placement_generator_sha256=digest(Path(__file__)))
    if base['source_scene_sha256'] != source['source_scene_sha256']:
        raise ValueError('Baseline fleet comes from different geography')
    fleet = dict(build(scene, base), **source)
    fleet['validation'] = validate(scene, base, fleet)
    if args.verify:
        if json.loads(args.output.read_bytes()) != fleet:
            raise ValueError('Saved fleet differs from the validated, reproducible fleet')
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=args.output.parent, delete=False) as staged:
            try:
                json.dump(fleet, staged, sort_keys=True, indent=2)
                staged.write('\n')
                staged.close()
                os.replace(staged.name, args.output)
            finally:
                staged.close()
                Path(staged.name).unlink(missing_ok=True)
    print(json.dumps(dict(statistics=fleet['statistics'], validation=fleet['validation']), sort_keys=True))


if __name__ == '__main__':
    main()
