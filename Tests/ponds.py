"""Verify dependencies on the installed/native data, independently of the builder."""
import sys,json,re
from collections import Counter
from pathlib import Path
from tracks import root,station
native=Path(sys.argv[1]) if len(sys.argv)>1 else root/'Native'
j,c=station(native)
ids=json.loads((root/'Network/vanilla.json').read_text())
refs=Counter(re.findall(r'UnityGUID:([a-f0-9]{32})',json.dumps(j)))
blocked='7f82f8dd3400c694cb974ba002ad17df'
assert not refs[blocked],f'ParkReflectionPond01 unavailable, {refs[blocked]} instances'
assert blocked not in ids.values()
assert refs[ids['LargeFountain01']]+refs[ids['LargeFountain02']]>=6
assert not any('ParkReflectionPond01' in p.read_text(encoding='utf8') for p in [root/'source/StationData.cs',root/'build/gardens.py'])
print('PASS: fountain pools present, unavailable dependency absent in prefab, generator and editor source')
