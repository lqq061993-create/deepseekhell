"""Exercise a real legacy install and reversal, all in a temporary profile."""
from pathlib import Path
import tempfile,subprocess,sys,hashlib,json
old=Path(sys.argv[1]).resolve()
new=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(old/'Installer/native.json')=='3dc8c89757aa88bf96f9c4f1463a80e3569cd1c4be7d5d441b7039d4db4abcdc'

with tempfile.TemporaryDirectory(prefix='post-update-') as tmp:
    profile=Path(tmp)
    sentinel=profile/'ImportedData'/'WhaleBayCity'/'keep.Prefab'
    sentinel.parent.mkdir(parents=True)
    sentinel.write_bytes(b'untouched')
    def run(src,action,expected=True):
        p=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',
                          str(src/'Installer/Native.ps1'),'-Action',action,'-ProfileRoot',tmp],capture_output=True)
        assert sentinel.read_bytes()==b'untouched'
        assert (p.returncode==0)==expected,(action,p.stdout,p.stderr)
        print(src.name,action,p.returncode,'as expected',flush=True)
    def verify(src):
        for item in json.loads((src/'Installer/native.json').read_bytes()):
            assert sha(profile/item['path'])==item['after'],item['path']
    run(old,'install')
    verify(old)
    oldjournal=profile/'ModBackups/DFY-WhaleBayPost/active.json'
    original=sha(oldjournal)
    run(new,'check')
    verify(old)
    run(new,'install')
    run(new,'status')
    verify(new)
    assert original==sha(oldjournal)
    run(new,'install')
    changed=[r for r in json.loads((new/'Installer/native.json').read_bytes()) if r['before']]
    assert changed
    p=profile/changed[0]['path']
    data=p.read_bytes()
    p.write_bytes(b'local')
    run(new,'restore',False)
    assert p.read_bytes()==b'local'
    p.write_bytes(data)
    verify(new)
    record,=[f for f in profile.glob('ModBackups/*/active.json') if f!=oldjournal]
    backup=record.parent/json.loads(record.read_text(encoding='utf-8-sig'))['id']/(changed[0]['before']+'.bak')
    data=backup.read_bytes()
    backup.write_bytes(b'bad backup')
    run(new,'restore',False)
    verify(new)
    backup.write_bytes(data)
    run(new,'restore')
    verify(old)
    assert original==sha(oldjournal)
    run(old,'status')
    run(old,'restore')
    assert [f for f in (profile/'ImportedData').rglob('*') if f.is_file()]==[sentinel]
    print('Upgrade and two-step recovery passed,',len(changed),'changed hashes')
