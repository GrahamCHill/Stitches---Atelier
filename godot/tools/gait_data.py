"""Generate fixed topology locomotion targets from the Game40 garment tracks."""
from pathlib import Path
import numpy as np,json
ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'godot/live'
TAGS=['HOODIE','JACKET','CARGO','GOWN']
FRAMES=list(range(17,39))+list(range(67,80))

def load(tag):
    parts={}
    shin={}
    with (DATA/(tag+'.dat')).open('rb') as f:
        def n():return int.from_bytes(f.read(4),'little')
        def arr(cols=1,dtype='<f4'):
            return np.frombuffer(f.read(n()),dtype).reshape(-1,cols)
        proxies=arr(8)
        arr(2,'<i4')
        for i in range(n()):
            name=f.read(n()).decode()
            p,normal,ids,w=arr(3),arr(3),arr(4).astype(int),arr(4)
            tris=[]
            for k in range(n()):
                arr(4)
                tris.append(arr(3,'<i4'))
            parts[name]=(p,ids,w,np.concatenate(tris).tolist())
    for j in range(2):parts[tag+'_Sock'+str(j)]=parts[tag+'_Shoe'+str(j)]
    return proxies,parts

def layers(p,leg,tag):
    ring=p.reshape(10,32,3)
    c=ring.mean(1)
    up=np.cross(ring[0,0]-ring[0,16],ring[0,8]-ring[0,24])
    up/=np.linalg.norm(up)
    if up[1]<0:up=-up
    # The fitted inner last forms the knit foot. Keep the rolled cuff.
    sock=ring.copy()
    # Follow the shin as the heel lifts. Keep the cuff below the cargo hem.
    axis=leg-c[7]
    axis/=np.linalg.norm(axis)
    if tag!='CARGO':
        extent=.05 if tag=='JACKET' else .043
        for k,lift,scale in [(8,extent,.99),(9,extent-.003,.94)]:
            radial=ring[7]-c[7]
            sock[k]=c[7]+axis*lift+(scale+(.045 if tag=='JACKET' else 0))*radial
    outer=ring.copy()
    outer[7]=ring[6]*.37+ring[7]*.63
    outer[8]=ring[6]*.24+ring[7]*.76
    outer[9]=ring[6]*.29+ring[7]*.71
    if tag=='JACKET':
        for k,lift in [(7,.006),(8,.024),(9,.021)]:
            outer[k]=ring[7]+axis*lift
    outer+=.082*(outer-outer.mean(1,keepdims=True))
    outer[:3]-=up*.004
    outer[4:]+=up*.003
    outer[9]+=.025*(outer[9].mean(0)-outer[9])
    return outer.reshape(-1,3),sock.reshape(-1,3)

def export(tag):
    folder=ROOT/'frames/game'
    groups=json.loads((folder/'groups.json').read_text(encoding='utf8'))
    base,body,trim,shoes=groups[tag]
    proxies,parts=load(tag)
    names=[base,*trim,body,*shoes]
    if tag=='CARGO':names.insert(0,groups['TEE'][0])
    keys=list(parts)
    # Bind solver goals to vertices of the corresponding moving panels.
    rest=np.vstack([p for key,(p,*_) in parts.items() if key in (tag,'TEE')])
    anchors=[np.argmin(((rest-v[:3])**2).sum(1)) for v in proxies]
    shin={}
    with (DATA/(tag+'_stride.dat')).open('wb') as out:
        for frame in FRAMES:
            with np.load(folder/f'final40/{frame}.npz') as inp:
                q={}
                for key,name in zip(keys,names):
                    p=inp[name].copy()
                    p[:,0]-=(TAGS.index(tag)-1.5)*1.29
                    q[key]=np.column_stack([p[:,0],p[:,2],-p[:,1]])
            for j in ('0','1'):
                key=tag+'_Shoe'+j
                avatar=q[tag+'_Model']
                if j not in shin:
                    shin[j]=(np.abs(avatar[:,1]-.39)<.055)&(avatar[:,0]*(1 if j=='0' else -1)>.035)
                q[key],q[tag+'_Sock'+j]=layers(q[key],avatar[shin[j]].mean(0),tag)
            panels=np.vstack([q[key] for key in keys if key in (tag,'TEE')])
            for a in [panels[anchors],*(q[key] for key in keys)]:
                out.write(a.astype('<f4').tobytes())

if __name__=='__main__':
    for tag in TAGS:export(tag)

