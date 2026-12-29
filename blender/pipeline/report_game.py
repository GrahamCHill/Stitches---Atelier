from pathlib import Path
import json
folder=Path('frames/game')
data={f:json.loads((folder/f'checks{f}.json').read_text()) for f in range(17,103)}
groups=json.loads((folder/'groups.json').read_text())
summary={}
for cut,(name,body,parts,shoes) in groups.items():
    def total(get):return sum(get(frame) for frame in data.values())
    for item in [name,*parts,*shoes]:
        summary[item]=dict(self_pairs=total(lambda r:r['self'][item]),body_pairs=total(lambda r:r['contacts'][body+' / '+item]),unmasked_body_pairs=total(lambda r:r['unmasked'][item]))
    print(cut,summary[name], 'before',total(lambda r:r['baseline'][cut][0]))
print('accessories',len(summary), 'pairs', len(data[17]['contacts']))
print('body hit frames',sum(any(r['contacts'][g[1]+' / '+g[0]] for g in groups.values()) for r in data.values()))
print('layer',sum(r['contacts'].get('Stitch | TEE / Stitch | CARGO',0)+r['contacts'].get('Stitch | CARGO / Stitch | TEE',0) for r in data.values()))
Path('Game38/contacts.json').write_text(json.dumps(dict(groups=groups,totals=summary,frames=data),indent=2))
