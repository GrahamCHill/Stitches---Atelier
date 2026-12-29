"""Verify that the packaged panel generator reproduces every accessory in the delivery."""
import sys,os,zipfile,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory(dir=os.getcwd()) as root:
    with zipfile.ZipFile('stitch_studio-3.9.0.zip') as z:
        z.extractall(Path(root)/'stitch_studio')
    sys.path.insert(0,root)
    from stitch_studio.trim_fit import attachments
    import sys,os,numpy as np,glob,json
    sys.path.insert(0, os.path.abspath("blender"))
    
    os.chdir('frames/game')
    groups=json.load(open('groups.json'))
    T={}
    for file in glob.glob('top*.npz'):
        with np.load(file) as d:T[str(d['name'])]=d['tri']
    faces=dict(np.load('faces39.npz'))
    materials=dict(np.load('mats39.npz'))
    uvs=dict(np.load('uv39.npz'))
    count=0
    for f in range(17,103):
        with np.load('final39/%d.npz'%f) as P:
            for c,(n,_,parts,_) in groups.items():
                if not parts:continue
                panels=attachments(c,P[n],T[n],np.load(c+'.npy'))
                for name,panel in zip(parts,panels,strict=True):
                    xyz,tri,m,uv=panel.result()
                    assert np.array_equal(xyz,P[name]),(f,n,np.max(abs(xyz-P[name])))
                    assert np.array_equal(tri,faces[name])
                    assert np.array_equal(m,materials[name])
                    assert np.array_equal(uv,uvs[name])
                    count+=1
    os.chdir('../..')
    print('Verified panel samples',count)
    assert count==86*9
