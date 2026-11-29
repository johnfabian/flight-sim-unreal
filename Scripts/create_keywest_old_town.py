"""Save an inland flypast over the new blocks and a matching previous-scenery map."""
import json
from pathlib import Path
import sys
import unreal as u

ROOT = Path(u.Paths.project_dir()).resolve()
sys.path.insert(0,str(ROOT/'Scripts'))
from create_keywest_harbour import mesh_import, v
from create_keywest_waterfront import activate, make_materials
from showcase_material_api import checked

SOURCE = '/Game/KeyWestWaterfront/KeyWestWaterfront'
DEST = '/Game/KeyWestOldTown'
ART = ROOT/'Art/KeyWestOldTown'
EVIDENCE = ROOT/'artifacts/keywest-old-town'
OWNER = 'OldTownBlocks'
ROUTE = [(-60,-4240,108),(-270,-3965,98),(-437,-3800,94),(-539,-3747,92),
         (-642,-3751,92),(-757,-3762,96),(-894,-3806,100),(-1060,-3880,107)]
VIEWS = [
    ((-726,-3748,53),(-681,-3678,6),55),
    ((-667,-3706,53),(-622,-3636,6),55),
    ((-713.1,-3644.8,3.68),(-701.4,-3654.7,4.0),92),
    ((-915,-4200,91),(-785,-3835,1),58),
]


def course(scene,label,streets=()):
    spline = scene.tour
    spline.clear_spline_points(False)
    for point in ROUTE:
        spline.add_spline_point(v(point),u.SplineCoordinateSpace.WORLD,False)
    spline.set_closed_loop(False,True)
    scene.set_editor_property('tour_duration',30.)
    scene.set_editor_property('track_cockpit_landmark',True)
    scene.set_editor_property('cockpit_landmark',v((-649,-3653,11)))
    scene.set_editor_property('approach_landmark',v((-737,-3741,16)))
    scene.set_editor_property('landmark_transition_seconds',u.Vector2D(13,19))
    scene.set_editor_property('evidence_subdirectory',label)
    scene.set_editor_property('briefing_title','Old Town from the water')
    scene.set_editor_property('briefing_subtitle','T / View starts the 30-second approach over Old Town.')
    scene.set_editor_property('region_label','KEY WEST  /  OLD TOWN')
    views = []
    for i,(eye,look,fov) in enumerate(VIEWS):
        view = u.CoastalCaptureView()
        view.set_editor_property('world_camera',True)
        view.set_editor_property('camera_location',v(eye))
        view.set_editor_property('camera_target',v(look))
        view.set_editor_property('field_of_view',fov)
        if label=='KeyWestOldTown' and i==2:
            view.set_editor_property('place_name','Greene Street | The Baklava')
        views.append(view)
    # A level camera uses the real aircraft position and animated interior.
    view = u.CoastalCaptureView()
    view.set_editor_property('camera_mode',1)
    view.set_editor_property('tour_seconds',17.)
    view.set_editor_property('field_of_view',78.)
    views.append(view)
    waterline = u.CoastalCaptureView()
    waterline.set_editor_property('world_camera',True)
    waterline.set_editor_property('camera_location',v((-805,-3875,9)))
    waterline.set_editor_property('camera_target',v((-794,-3846,.6)))
    waterline.set_editor_property('field_of_view',60.)
    views.append(waterline)
    # The earlier museum captures used these exact lenses and poses.
    for name,eye,look,fov in [
        ('',(-785,-3810,48),(-737,-3742,12),55),
        ('Custom House',(-762,-3776,10),(-735,-3742,6),62),
        ('Audubon House & Tropical Gardens',(-752,-3676,14),(-739,-3655,7),62),
        ('Oldest House',(-831,-3433,10),(-850,-3449,5),62),
        ('Mallory Square waterfront',(-712,-3691,39),(-668,-3756,10),64),
        ('Key West Aquarium',(-675,-3744,13),(-662.7,-3763,8.4),65),
        ('St. Paul\'s Episcopal Church',(-929.29,-3395.44,17),(-906.46,-3379.67,10),69),
        ('Truman Little White House',(-988,-3785,20),(-970,-3740,6.5),62),
        ('Kino Sandals',(-655.60,-3647.95,6),(-647.58,-3652.02,4.6),68),
        ('Amigos Tortilla Bar',(-672.59,-3591.44,6.3),(-664.03,-3598.4,4.1),67),
        ('Smallest Bar',(-618.36,-3594.34,4.8),(-622.47,-3600.62,3.8),73),
        ('Naval Storehouse',(-707,-3696,18),(-697,-3732,8.8),61),
        ('Shipwreck Treasure Museum',(-680,-3711,14),(-659.55,-3737.86,14.3),66)]:
        view = u.CoastalCaptureView()
        view.set_editor_property('world_camera',True)
        view.set_editor_property('camera_location',v(eye))
        view.set_editor_property('camera_target',v(look))
        view.set_editor_property('field_of_view',fov)
        if label=='KeyWestOldTown':
            view.set_editor_property('place_name',name)
        views.append(view)
    for row in streets:
        view=u.CoastalCaptureView()
        view.set_editor_property('world_camera',True)
        view.set_editor_property('camera_location',v(row['eye']))
        view.set_editor_property('camera_target',v(row['look']))
        view.set_editor_property('field_of_view',row['fov'])
        view.set_editor_property('place_name',row['name'])
        views.append(view)
    if label=='KeyWestOldTown' and streets:
        # Along the Greene sidewalk and across the shaded side gallery on Truman.
        stops=[('Greene Street | Sidewalk',(-709.21,-3653.37,3.62),(-702.99,-3647.62,3.21),58.),
               ('Truman Avenue | Bahama Shutters',(-936.240,-2092.101,3.980),(-933.804,-2107.381,4.640),70.)]
        for name,eye,look,fov in stops:
            view=u.CoastalCaptureView()
            view.set_editor_property('world_camera',True)
            view.set_editor_property('camera_location',v(eye))
            view.set_editor_property('camera_target',v(look))
            view.set_editor_property('field_of_view',fov)
            view.set_editor_property('place_name',name)
            views.append(view)
    scene.set_editor_property('capture_views',views)
    checked(scene.validate_tour(6000),'60 m obstacle clearance on the inland approach')


def find_scene(actors):
    scene, = [actor for actor in actors.get_all_level_actors() if isinstance(actor,u.CoastalScene)]
    return scene


def add_foliage(actors,records):
    groups = {}
    for r in records:
        groups.setdefault(r['asset'],[]).append(r)
    for name,group in groups.items():
        folder = 'KeyWestDetail' if name.startswith('KWD_') else 'KeyWestHarbour'
        mesh = checked(u.load_asset(f'/Game/{folder}/Meshes/{name}'),name)
        actor = actors.spawn_actor_from_class(u.InstancedScenery,u.Vector())
        actor.set_actor_label('Old Town canopy '+name)
        actor.set_editor_property('tags',[OWNER])
        actor.set_editor_property('allow_density_scaling',True)
        comp = actor.instances
        comp.set_static_mesh(mesh)
        comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        comp.set_cull_distances(110000,165000)
        comp.add_instances([u.Transform(location=v(r['position_m']),rotation=u.Rotator(yaw=r['yaw_deg']),
                                        scale=u.Vector(*r['scale'])) for r in group],False,False)
        checked(comp.get_instance_count()==len(group),'Missing tree '+name)


def reconcile_empty_dock_tiles(existing, hidden):
    tag = 'OldTownEmptyDockTile'
    seen = set()
    for mesh, group in existing.items():
        for actor in group:
            tags = list(map(str,actor.tags))
            suppress = mesh in hidden
            if not suppress and tag not in tags:
                continue
            comp = actor.static_mesh_component
            checked(len(group)==1 and comp.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION,
                    'Expected one decorative dock tile for '+mesh)
            comp.set_visibility(not suppress)
            comp.set_hidden_in_game(suppress)
            actor.set_editor_property('tags',[t for t in tags if t!=tag]+([tag] if suppress else []))
            if suppress:
                seen.add(mesh)
                u.log('AERONAUT_OLDTOWN_RETIRED_DOCK '+mesh)
    checked(seen==set(hidden),'Missing obsolete dock tiles '+str(set(hidden)-seen))


def author():
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    for folder in ('','/Meshes','/Materials','/Textures'):
        u.EditorAssetLibrary.make_directory(DEST+folder)
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    activate(levels,DEST+'/WaterfrontReference',SOURCE)
    course(find_scene(actors),'WaterfrontReference')
    checked(levels.save_current_level(),'Save original scenery on new route')
    if '-OldTownReferenceOnly' in u.SystemLibrary.get_command_line().split():
        u.log('AERONAUT_OLDTOWN_REFERENCE_READY')
        return
    catalog = json.loads((ART/'Exports/assets.json').read_bytes())
    from oldtown_building_materials import building_surface
    def old_town_surface(mat,name,base,rough):
        base,rough = building_surface(mat,name,base,rough)
        if not catalog['pilot']:
            from oldtown_street_materials import oldtown_surface
            base,rough = oldtown_surface(mat,name,base,rough)
            if name.startswith('KWP_'):
                from oldtown_people_materials import finish
                base,rough=finish(mat,name,base,rough,ROOT/'Art',DEST)
        return base,rough
    activate(levels,DEST+'/KeyWestOldTown',SOURCE)
    # The sun's cascades cover the flying area. Trace a short distance at
    # street scale to pick up shoe soles, porch slats and window casings.
    sun,=[a for a in actors.get_all_level_actors() if isinstance(a,u.DirectionalLight)]
    sun.light_component.set_editor_property('contact_shadow_length_in_ws',True)
    sun.light_component.set_editor_property('contact_shadow_length',35.)
    sun.light_component.set_editor_property('contact_shadow_casting_intensity',.78)
    # Open-sky fill keeps faces and painted siding readable in the side streets.
    sky,=[a for a in actors.get_all_level_actors() if isinstance(a,u.SkyLight)]
    sky.light_component.set_intensity(.62)
    from keywest_city_surfaces import restore,install as install_city_surfaces
    restore(actors,DEST)
    mats = make_materials(catalog,DEST,old_town_surface)
    scene = find_scene(actors)
    probes = [p for p in scene.collision_probes if not str(p.name).startswith('Old Town ')]
    probe_sites = {'way/337780988/0':('Old Town Audubon House',-739,-3655),
                   'way/495297681/0':('Old Town Oldest House',-850,-3450),
                   'way/461412552/0':('Old Town St Pauls Church',-893.809,-3359.469),
                   'way/83424979/0':('Old Town Truman Little White House',-968.6,-3742.7),
                   'way/878225346/0':('Old Town Greene Street shop',-694.3,-3653.6),
                   'way/495332225/0':('Old Town Duval frontage',-648.6,-3586.9)}
    previous = json.loads((ROOT/'Art/KeyWestWaterfront/Exports/assets.json').read_bytes())
    previous_tiles = {entry['metadata']['replaces_mesh']:entry['name'] for entry in previous['assets']
                      if entry['role']=='block_replacement'}
    existing = {}
    for actor in actors.get_all_level_actors():
        if OWNER in map(str,actor.tags):
            actors.destroy_actor(actor)
        elif isinstance(actor,u.StaticMeshActor):
            mesh = actor.static_mesh_component.get_editor_property('static_mesh')
            if mesh:
                existing.setdefault(mesh.get_name(),[]).append(actor)
    reconcile_empty_dock_tiles(existing,catalog['docks'].get('hidden_source_meshes',[]))
    retained={s['name'] for s in catalog['assets'] if s['role']=='block_replacement'}
    for name,group in list(existing.items()):
        if not name.startswith('KWQ_Filtered_') or name in retained:
            continue
        actor,=group
        comp=actor.static_mesh_component
        if not comp.static_mesh.get_path_name().startswith(DEST+'/Meshes/'):
            continue
        original=name.replace('KWQ_Filtered_','KWD_',1)
        inherited=previous_tiles.get(original)
        folder='KeyWestWaterfront' if inherited else ('KeyWestHarbour' if 'Roofscape' in original else 'KeyWestDetail')
        mesh=checked(u.load_asset('/Game/'+folder+'/Meshes/'+(inherited or original)),original)
        comp.set_static_mesh(mesh)
        if not original.startswith('KWD_City_'):
            comp.set_editor_property('override_materials',[])
        del existing[name]
        existing.setdefault(mesh.get_name(),[]).append(actor)
    replacements={s['name']:s['metadata']['replaces_mesh'] for s in catalog['assets'] if s['role']=='landmark_replacement'}
    # Restore inherited landmarks when a reduced catalog is used on a full map.
    for name,source in [('KWO_CustomHouseApproach','KWQ_CustomHouse'),('KWO_PortAquarium','KWQ_Aquarium'),
                        ('KWO_PortStorehouse','KWQ_NavalStorehouse'),('KWO_PortShipwreck','KWQ_ShipwreckMuseum')]:
        if name in existing and name not in replacements:
            actor,=existing[name]
            actor.static_mesh_component.set_static_mesh(checked(u.load_asset('/Game/KeyWestWaterfront/Meshes/'+source),source))
            actor.static_mesh_component.set_editor_property('override_materials',[])
    crowd_meshes={}
    for spec in catalog['assets']:
        mesh = mesh_import(spec,mats,ART,DEST,bind_by_name=True)
        if spec['role']=='pedestrian_part':
            outfit=spec['metadata']['outfit']
            crowd_meshes.setdefault(outfit,{})[spec['metadata']['part']]=mesh
            continue
        if spec['role']=='landmark_replacement':
            source = spec['metadata']['replaces_mesh']
            matches = existing.get(spec['name'],[]) + existing.get(source,[])
            checked(len(matches)==1,'Expected one inherited landmark actor for '+source)
            actor = matches[0]
            checked((actor.get_actor_location()-v(spec['position_m'])).length()<4.,source+' pivot moved')
            comp = actor.static_mesh_component
            comp.set_static_mesh(mesh)
            comp.set_editor_property('override_materials',[])
            if not any(p.target==actor for p in probes):
                n,e={'KWQ_NavalStorehouse':(-686.96,-3739.96),'KWQ_Aquarium':(-656.18,-3771.19),
                     'KWQ_ShipwreckMuseum':(-664,-3736)}.get(source,spec['position_m'][:2])
                probe=u.CoastalCollisionProbe()
                probe.set_editor_property('name','Old Town '+source)
                probe.set_editor_property('target',actor)
                probe.set_editor_property('start',v((n,e,52)))
                probe.set_editor_property('end',v((n,e,3.4)))
                probes.append(probe)
            continue
        if spec['role']=='block_replacement':
            original = spec['metadata']['replaces_mesh']
            inherited = previous_tiles.get(original,original)
            matches = existing.get(spec['name']) or existing.get(inherited) or existing.get(original,[])
            checked(len(matches)==1,'Expected exactly one retained tile for '+original)
            comp = matches[0].static_mesh_component
            overrides = {str(s):comp.get_material(i) for i,s in enumerate(comp.get_material_slot_names())}
            comp.set_static_mesh(mesh)
            for i,s in enumerate(comp.get_material_slot_names()):
                comp.set_material(i,checked(overrides.get(str(s)),'Missing original slot '+str(s)))
            continue
        actor = actors.spawn_actor_from_class(u.StaticMeshActor,v(spec['position_m']))
        actor.set_editor_property('tags',[OWNER])
        actor.set_actor_label(spec['name'])
        comp = actor.static_mesh_component
        comp.set_static_mesh(mesh)
        comp.set_mobility(u.ComponentMobility.STATIC)
        comp.set_collision_profile_name('BlockAll' if spec['collision'] else 'NoCollision')
        comp.set_cull_distance(spec['metadata'].get('cull_distance_m',2300)*100)
        site = probe_sites.get(spec['metadata'].get('osm_feature'))
        if site:
            label,n,e = site
            probe = u.CoastalCollisionProbe()
            probe.set_editor_property('name',label)
            probe.set_editor_property('target',actor)
            probe.set_editor_property('start',v((n,e,50)))
            probe.set_editor_property('end',v((n,e,3.5)))
            probes.append(probe)
    scene.set_editor_property('collision_probes',probes)
    trees = catalog['street']['foliage']+[tree for house in catalog['houses'] for tree in house.get('foliage',[])]
    from oldtown_inherited_trees import reconcile
    reconcile(actors,catalog['pilot'])
    add_foliage(actors,trees)
    from oldtown_pedestrians import install as install_pedestrians
    people=install_pedestrians(actors,OWNER,crowd_meshes,catalog['street'].get('pedestrians',[]),
                               catalog['crowd_models'].get('outfits',[]))
    from oldtown_water import author_water
    water = author_water(ROOT,actors,DEST)
    surfaces=install_city_surfaces(actors,DEST) if not catalog['pilot'] else {}
    course(scene,'KeyWestOldTown',catalog['neighborhoods']['views'])
    checked(levels.save_current_level(),'Save Old Town map')
    evidence = dict(buildings=catalog['buildings'],houses=catalog['houses'],port=catalog['port'],walkers=people,street=catalog['street'],water=water,docks=catalog['docks'],
                    city_surfaces=surfaces,neighborhoods=catalog['neighborhoods'],
                    route_m=ROUTE,length_m=scene.tour.get_spline_length()/100,tree_instances=len(trees))
    (EVIDENCE/'authored.json').write_text(json.dumps(evidence,indent=2))
    if not (catalog['pilot'] or catalog['blocks_only']):
        from install_oldtown_aircraft import install
        install()
    marker = 'AERONAUT_OLDTOWN_CORNER_READY' if catalog['pilot'] else 'AERONAUT_OLDTOWN_READY'
    u.log('AERONAUT_OLDTOWN_BLOCKS_PREVIEW' if catalog['blocks_only'] else marker)


if __name__=='__main__':
    author()
