"""Refine lining clearance only on unresolved poses and retest adjacent frames."""
import bpy,sys,os,json
sys.path.insert(0, os.path.abspath("blender"))
from stitch.shell import contacts
ctx=bpy.context
sc=ctx.scene
shells={o['shell']:o for o in sc.objects if o.get('shell')}
with open('Fit37-checks.json') as src:
    results={int(k):v for k,v in json.load(src).items()}
assert sorted(results)==list(range(17,103))
assert all(set(row)==set(shells) for row in results.values())

def score(name):
    return list(contacts(shells[name],ctx.evaluated_depsgraph_get(),shells['CARGO'] if name=='TEE' else None))

def keys(o):
    return [(o.modifiers['Lining clearance'],'offset',.0035),
            (o.modifiers['Fabric'],'thickness',.009),
            (o.modifiers['Continuous shell'],'voxel_size',.0048)]

def apply(o,frame,values):
    for (m,prop,default),value in zip(keys(o),values):
        setattr(m,prop,value)
        m.keyframe_insert(prop,frame=frame)

def adjust(name,frame):
    o=shells[name]
    options=[(d,.009,.0048) for d in (.005,.0043,.0025,.0058,.0065,.007,.003,.008)]
    options.extend((d,t,r) for t in (.008,.010,.0075) for r in (.0045,.0049) for d in (.0035,.005,.006))
    for values in options:
        apply(o,frame,values)
        if not any(score(name)):
            print('Adjusted',name,frame,values,flush=True)
            return
    raise ValueError(f'No clean clearance for {name} at {frame}')

bad={f for f,row in results.items() if any(any(x) for x in row.values())}
check={g for f in bad for g in (f-1,f,f+1) if g in results}
for f in sorted(check):
    for name in shells:
        if any(results[f][name]):
            o=shells[name]
            for i in (f-1,f,f+1):
                if i in results and (i>=f or not any(results[i][name])):
                    apply(o,i,[d for m,p,d in keys(o)])
for f in sorted(check):
    sc.frame_set(f)
    changed=False
    for name in sorted(shells):
        if any(score(name)):
            if not any(results[f][name]):
                for adjacent in (f-1,f+1):
                    if adjacent in results and adjacent not in bad:
                        apply(shells[name],adjacent,[d for m,p,d in keys(shells[name])])
            adjust(name,f)
            changed=True
    sc.frame_set(f)
    row={key:score(key) for key in sorted(shells)}
    print('Rechecked',f,row,flush=True)
    assert not any(any(h) for h in row.values())
    results[f]=row
    if f in bad or changed:
        sc.render.filepath=os.path.abspath('frames/fit37_%03d.png'%f)
        bpy.ops.render.render(write_still=True)
with open('Fit37-verified.json','w') as out:json.dump(results,out)
exec(compile(open('blender/pipeline/finalize_fit.py').read(),'blender/pipeline/finalize_fit.py','exec'))
