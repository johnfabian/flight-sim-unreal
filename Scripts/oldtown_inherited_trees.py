"""Keep the three legacy roadside palms out of the reconstructed Kino roof."""
import json
from pathlib import Path
import unreal as u
from showcase_material_api import checked


TARGETS={
    'KW_Palm0':[(-633.95590,-3637.55444)],
    'KW_Palm1':[(-656.87515,-3621.47004),(-678.51439,-3617.02712)],
}


def reconcile(actors,pilot):
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    checked(world.get_path_name().split('.',1)[0]=='/Game/KeyWestOldTown/KeyWestOldTown',
            'Kino palm changes require the copied Old Town level')
    source=Path(u.Paths.project_dir())/'Art/KeyWest/Exports/assets.json'
    original=json.loads(source.read_bytes())['placements']
    groups={}
    for actor in actors.get_all_level_actors():
        if not isinstance(actor,u.InstancedScenery):continue
        name=next((n for n in TARGETS if actor.get_actor_label()==n+' roadside palms'),None)
        if name is None:continue
        checked(name not in groups,'Duplicate inherited roadside palm group '+name)
        c=actor.instances
        mesh=c.get_editor_property('static_mesh')
        checked(mesh and mesh.get_name()==name.replace('KW_','KWD_'),'Unexpected inherited palm mesh '+name)
        groups[name]=(actor,c)
    checked(set(groups)==set(TARGETS),'Missing inherited roadside palm groups')
    for name,points in TARGETS.items():
        actor,c=groups[name]
        records=[r for r in original if r['asset']==name]
        def locate(n,e):
            matches=[]
            for i in range(c.get_instance_count()):
                p=c.get_instance_transform(i,world_space=True).translation
                if abs(p.x-n*100)<.8 and abs(p.y-e*100)<.8 and abs(p.z-200)<.8:
                    matches.append(i)
            checked(len(matches)<=1,'Duplicate Kino roadside palm '+str((name,n,e)))
            return matches
        hits=[locate(n,e) for n,e in points]
        # Verify the inherited count before mutation, including a repeated
        # full pass or a pilot pass after a full build.
        checked(c.get_instance_count()+sum(not h for h in hits)==len(records),
                'Unexpected inherited roadside palm count '+name)
        if pilot:
            for (n,e),indices in zip(points,hits):
                if indices: continue
                record,=[r for r in records if abs(r['position_m'][0]-n)<.001 and abs(r['position_m'][1]-e)<.001]
                t=u.Transform(location=u.Vector(*(p*100 for p in record['position_m'])),
                              rotation=u.Rotator(yaw=record['yaw_deg']),scale=u.Vector(*record['scale']))
                actor.modify()
                c.modify()
                c.add_instance(t,world_space=True)
        else:
            for i in sorted((h[0] for h in hits if h),reverse=True):
                actor.modify()
                c.modify()
                checked(c.remove_instance(i),'Could not remove intersecting palm instance')
        for n,e in points:
            checked(bool(locate(n,e))==pilot,'Kino palm position verification failed')
            u.log(f'AERONAUT_OLDTOWN_PALM {name} {n:.5f} {e:.5f} '+('present (pilot)' if pilot else 'clear'))
        checked(c.get_instance_count()==len(records)-(0 if pilot else len(points)),'Final inherited palm count '+name)
