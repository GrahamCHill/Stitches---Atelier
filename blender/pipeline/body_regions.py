import bpy,numpy as np
for o in bpy.context.scene.objects:
    if not any(m.type=='COLLISION' for m in o.modifiers):continue
    p=np.array([v.co[:] for v in o.data.vertices])
    x,y,z=(p/p[:,2].max()).T
    x=np.abs(x)
    # Fixed rest-pose inner torso and armpit region, away from neckline and hems.
    covered=(z>.676)&(z<.813)&(x>.045)&(x<.151)
    if o.name=='caucasian-male':
        covered|=(z>.135)&(z<.54)&(x<.139)
    covered|=z<.029
    t=np.array([tr.vertices[:] for tr in o.data.loop_triangles])
    np.save('frames/game/'+o.name+'.npy',~covered[t].all(axis=1))
    print(o.name,covered.sum())
