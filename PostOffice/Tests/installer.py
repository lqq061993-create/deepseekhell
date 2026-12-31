"""Exercise the real Windows script in new, isolated test profiles only."""
import tempfile,subprocess,shutil,sys,hashlib
from pathlib import Path
original=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="postal-check-",dir=Path.cwd()) as tmp:
    profile=Path(tmp).resolve()/'blank-test'
    script=original/'Installer'/'Native.ps1'
    dest=profile/'ImportedData'
    sentinel=dest/'WhaleBayCity'/'untouched.Prefab'
    sentinel.parent.mkdir(parents=True)
    sentinel.write_bytes(b'existing')
    def run(action,expected=True,ps=script):
        proc=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ps),'-Action',action,'-ProfileRoot',str(profile)],capture_output=True)
        assert (proc.returncode==0)==expected,(action,proc.returncode,proc.stdout,proc.stderr)
        assert sentinel.read_bytes()==b'existing'
        print(action,proc.returncode,'as expected',flush=True)
    run('check')
    run('status',False)
    checkfile=next((original/'Native').glob('*.Surface'))
    alien=dest/checkfile.name
    alien.write_bytes(b'foreign')
    run('install',False)
    assert alien.read_bytes()==b'foreign'
    alien.unlink()
    run('install');run('status');run('install')
    for f in (original/'Native').rglob('*'):
        if f.is_file():assert f.read_bytes()==(dest/f.relative_to(original/'Native')).read_bytes()
    alien.write_bytes(b'modified')
    run('restore',False)
    assert alien.read_bytes()==b'modified'
    shutil.copyfile(checkfile,alien)
    run('restore')
    assert [f for f in dest.rglob('*') if f.is_file()]==[sentinel]
    shadow=Path(tmp)/'test-payload'
    for k in ('Installer','Native'):shutil.copytree(original/k,shadow/k)
    (shadow/'Native'/checkfile.name).write_bytes(b'corrupt')
    run('check',False,shadow/'Installer'/'Native.ps1')
    print('PASS: isolated install, existing file guard, status, idempotency, restore, tamper')
