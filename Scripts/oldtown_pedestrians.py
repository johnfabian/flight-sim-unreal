"""Install instanced walkers with saved meshes and a reproducible initial pose."""
import unreal as u
from create_keywest_harbour import v
from showcase_material_api import checked


def install(actors, owner, library, routes, outfits):
    counts={}
    for idx,outfit in enumerate(outfits):
        selected=routes[idx::len(outfits)]
        if not selected:
            continue
        origin=v(selected[0]['start'])
        actor=actors.spawn_actor_from_class(u.OldTownPedestrians,origin)
        actor.set_actor_label('Sidewalk pedestrians - '+outfit)
        actor.set_editor_property('tags',[owner])
        walks=[]
        for route in selected:
            walk=u.OldTownWalk()
            walk.set_editor_property('start',v(route['start'])-origin)
            walk.set_editor_property('end',v(route['end'])-origin)
            walk.set_editor_property('speed',route['speed']*100)
            walk.set_editor_property('phase',route['phase'])
            walk.set_editor_property('height_scale',route['scale'])
            walks.append(walk)
        actor.set_editor_property('walks',walks)
        for part,mesh in library[outfit].items():
            actor.get_editor_property(part.lower()).set_static_mesh(mesh)
        actor.preview_pose(0)
        for part in ('body','arm','forearm','thigh','shin','shoe'):
            count=actor.get_editor_property(part).get_instance_count()
            checked(count==len(walks)*(1 if part=='body' else 2),f'{outfit} {part} missing pedestrian instances')
        counts[outfit]=len(walks)
    checked(sum(counts.values())==len(routes),'All walking routes must be populated')
    u.log('AERONAUT_PEDESTRIANS_READY '+str(counts))
    return counts
