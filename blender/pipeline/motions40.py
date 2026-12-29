import sys,os,numpy as np,glob,json
sys.path.insert(0, os.path.abspath("blender"))
from stitch.game_fit import tree,pairs
os.chdir('frames/game')
groups=json.load(open('groups.json'))
T={}
for file in glob.glob('top*.npz'):
    with np.load(file) as d:T[str(d['name'])]=d['tri']

# Two extra upper-body stress clips. Feet stay planted in a split stance.
def ease(t):
    u=np.clip(t,0,1)
    return u*u*(3-2*u)

def action(p,origin,top,bend,yaw,lean):
    x,y,z=(p.astype(float)-origin).T
    h=z/top
    # Share the deformation through the spine, with a softer transition at the hips.
    pitch=bend*ease((h-.452)/.205)
    yaw=yaw*(.70*ease((h-.415)/.24)+.30*ease((h-.455)/.21))
    lean=lean*ease((h-.35)/.29)
    # Rotate torso and upper limbs, then carry the head with the shoulders.
    level=top*.51
    y,z=y*np.cos(pitch)-(z-level)*np.sin(pitch),level+y*np.sin(pitch)+(z-level)*np.cos(pitch)
    x,y=x*np.cos(yaw)-y*np.sin(yaw),x*np.sin(yaw)+y*np.cos(yaw)
    x,z=x*np.cos(lean)+(z-level)*np.sin(lean),level+(z-level)*np.cos(lean)-x*np.sin(lean)
    return (np.stack([x,y,z],axis=1)+origin).astype('f')

for cut,frame in dict(HOODIE=17,JACKET=26,CARGO=25,GOWN=24).items():
    n,b,parts,shoes=groups[cut]
    P=dict(np.load('final40/%d.npz'%frame))
    members=[n,b,*parts,*shoes]
    if cut=='CARGO':members.append(groups['TEE'][0])
    if cut=='HOODIE':clips={f:{} for f in range(103,175)}
    origin=np.array([np.mean(P[b][:,0]),-.04,0.])
    h=P[b][:,2].max()
    for f in clips:
        if f<135:
            moment=np.sin((f-103)*np.pi/31)**2
            params=(.54*moment,.10*moment,0)
        else:
            t=(f-135)/39
            sweep=np.sin(2*np.pi*t)*np.sin(np.pi*t)**.48
            params=(.095*abs(sweep),.88*sweep,-.16*sweep)
        for key in members:
            clips[f][key]=action(P[key],origin,h,*params)
for f,d in clips.items():
    assert len(d)==26
    np.savez('final40/%d.npz'%f,**d)
