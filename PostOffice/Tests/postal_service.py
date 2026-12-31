"""Test the serialized post office, without claiming to simulate the game."""
import sys, json, math, copy, zipfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
ROAD='UnityGUID:81c9e0309f4803a4a954aff614f9e944'
VAN='UnityGUID:6a9b131729aa90b45882ee0416056815'
SERVICE='UnityGUID:f1e68be9e9035b9408973131096ac7a8'
NAMES=('WhaleBayPost','WhaleBayPostHD')

def parse(raw):
    return json.loads(raw.decode('utf-8-sig').replace('$fstrref:',''))

def shipped(name):
    path,=(ROOT/'Native'/name).glob(name+'_'+'?'*32+'.Prefab')
    return parse(path.read_bytes())

def components(obj):
    return {o['name']:o for o in obj['components']['$rcontent']}

def edges(c):
    return c['ObjectSubNets']['m_SubNets']['$rcontent']

def markers(c):
    return [m for m in c['ObjectSubObjects']['m_SubObjects']['$rcontent'] if m['m_Object']==VAN]

def vector(p):
    return np.array([p[k] for k in 'xyz'],dtype=float)

def curve(edge):
    return np.stack([vector(edge['m_BezierCurve'][k]) for k in 'abcd'])

def sample(edge):
    # Bound each interval by 0.5 m using the maximum derivative of a cubic.
    p=curve(edge)
    n=math.ceil(6*max(np.linalg.norm(np.diff(p,axis=0),axis=1)))
    t=np.linspace(0,1,n+1)[:,None]
    a,b,d,e=p
    pos=(1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*d+t**3*e
    tan=(1-t)**2*(b-a)+2*t*(1-t)*(d-b)+t*t*(e-d)
    assert np.all(np.linalg.norm(tan,axis=1)>1e-5)
    return pos,tan/np.linalg.norm(tan,axis=1)[:,None]

def check_marker(m,roads,tolerance=.001):
    assert m['m_Probability']==100
    p=vector(m['m_Position'])
    q=m['m_Rotation']['value']
    x,y,z,w=[q[k] for k in 'xyzw']
    assert abs(x)+abs(z)<1e-5 and abs(y*y+w*w-1)<1e-5
    forward=np.array([2*y*w,0,w*w-y*y])
    # Only a straight section, comfortably inside the ends of the segment.
    for r in roads:
        if r['m_NetPrefab']!=ROAD:continue
        a,b,d,e=curve(r)
        axis=(e-a)/np.linalg.norm(e-a)
        if any(np.linalg.norm(np.cross(t-a,axis))>.005 for t in (b,d)):continue
        if np.linalg.norm(np.cross(p-a,axis))>tolerance:continue
        if min((p-a)@axis,(e-p)@axis)<3:continue
        # Match the rotation relative to the PostOffice01 service lane.
        assert forward@axis<-.999,'marker rotation diverges from reference'
        return
    raise AssertionError('spawn off straight section or on junction: '+str(p))

def check(obj,reference=False):
    c=components(obj)
    for k in ('PostFacility','CityServiceBuilding','ServiceObject','ServiceCoverage','Workplace',
              'ObjectSubNets','ObjectSubLanes','ObjectSubObjects','ServiceConsumption'):
        assert c[k]['active'] and ('Game.Prefabs.'+k+', Game') in str(c[k]['$type']),k
    assert obj['m_AccessType']==7 and c['ObjectSubNets']['m_InvertWhen']==0
    assert c['ServiceObject']['m_Service']==SERVICE
    assert c['UIObject']['m_Group']=='UnityGUID:27055373da14b604f989d5e5650bd74f'
    f=c['PostFacility']
    values=tuple(f['m_'+k] for k in ['PostVanCapacity','MailStorageCapacity','MailBoxCapacity',
                                    'PostTruckCapacity','SortingRate'])
    assert values==((20,100000,500,0,0) if reference else (40,300000,1500,0,0))
    assert c['Workplace']['m_Workplaces']==(40 if reference else 80)
    assert all(c['ServiceCoverage']['m_'+k]>0 for k in ['Range','Magnitude','Capacity'])
    ms=markers(c)
    assert len(ms)==(1 if reference else 2)
    for m in ms:check_marker(m,edges(c),.12 if reference else .001)
    if reference:return
    assert np.linalg.norm(vector(ms[0]['m_Position'])-vector(ms[1]['m_Position']))>6
    assert len(edges(c))==c['ObjectSubNets']['m_SubNets']['$rlength']==7
    previous=None
    for i,e in enumerate(edges(c)):
        assert e['m_NetPrefab']==ROAD
        assert tuple(e['m_NodeIndex'][a] for a in 'xy')==(i,i+1)
        pos,tan=sample(e)
        if previous is None:
            assert np.allclose(pos[0],[-43.4,0,40]) and tan[0,2]<-.99
        else:
            assert np.linalg.norm(previous-pos[0])<.001 and last@tan[0]>.999
        previous,last=pos[-1],tan[-1]
        assert np.all((np.abs(pos[:,0])>=40)|(pos[:,2]<-28))
    assert np.allclose(previous,[43.4,0,40]) and last[2]>.99

def reject_mutations(obj):
    faults=[
        lambda c:c['PostFacility'].update(m_PostVanCapacity=0),
        lambda c:c['PostFacility'].update(m_MailStorageCapacity=0),
        lambda c:c['PostFacility'].update(m_MailBoxCapacity=0),
        lambda c:c['ServiceObject'].update(active=False),
        lambda c:c['ServiceObject'].update(m_Service=None),
        lambda c:edges(c).pop(0),
        lambda c:edges(c).pop(),
        lambda c:edges(c)[2]['m_NodeIndex'].update(x=4),
        lambda c:markers(c)[0]['m_Position'].update(z=-29),
        lambda c:markers(c)[0]['m_Position'].update(x=-15),
        lambda c:markers(c)[0].update(m_Probability=0),
        lambda c:markers(c)[0]['m_Rotation']['value'].update(y=.70710678)]
    for i,mutate in enumerate(faults):
        broken=copy.deepcopy(obj)
        mutate(components(broken))
        try:check(broken)
        except AssertionError:continue
        raise AssertionError('accepted fault '+str(i))
    return len(faults)

if __name__=='__main__':
    if len(sys.argv)>1:
        with zipfile.ZipFile(sys.argv[1]) as db:
            check(parse(db.read('Game.Prefabs.BuildingPrefab/PostOffice01/PostOffice01.Prefab')),True)
        print('PostOffice01 reference OK')
    for name in NAMES:
        obj=shipped(name)
        check(obj)
        print(name,'postal configuration and route OK, rejected',reject_mutations(obj),'faults')
