"""Build portable demo and FBX archives using tested outputs only."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
src=Path('godot/playback')
reports=Path('Game40')
assert json.loads((reports/'contacts.json').read_text())['summary']['contacts']==0
assert json.loads((reports/'godot.json').read_text())['summary']['contacts']==0
checks=json.loads((reports/'roundtrip.json').read_text())
assert len(checks)==8 and not any(v['contact_count'] for v in checks.values())
for ext,archive in [('glb','Stitch-Godot40.zip'),('fbx','Game40-FBX.zip')]:
    with ZipFile(archive,'w',compression=ZIP_DEFLATED,compresslevel=1) as out:
        if ext=='glb':
            for f in ['project.godot','main.tscn','stage.gd','README.md','outfits/.gdignore']:
                out.write(src/f,f)
        for tag in ('HOODIE','JACKET','CARGO','GOWN'):
            f=tag+'.'+ext
            out.write(src/'outfits'/f,'outfits/'+f)
        for f in ['contacts.json','godot.json','roundtrip.json']:
            out.write(reports/f,'reports/'+f)
    with ZipFile(archive) as z:assert z.testzip() is None
    print(archive,Path(archive).stat().st_size,flush=True)
