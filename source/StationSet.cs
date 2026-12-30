// Transport station setup for DFY_WhaleBay: vanilla train-station gameplay plus built-in tracks,
// stops, platform areas and native game props, derived from the repository CSVs.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Colossal.Mathematics;
using Colossal.IO.AssetDatabase;
using Game;
using Game.Prefabs;
using Unity.Entities;
using Unity.Mathematics;

namespace Dafeiyu.Pavilion
{
    public sealed partial class PavilionSystem
    {
        private const int StationCost = 2500000;
        private const int StationUpkeep = 80000;
        private const int StationXP = 5000;

        private static Bezier4x3 StationStraight(float3 a, float3 d)
        {
            var c = new Bezier4x3();
            c.a = a;
            c.b = math.lerp(a, d, 1f / 3f);
            c.c = math.lerp(a, d, 2f / 3f);
            c.d = d;
            return c;
        }

        private void DumpAllPrefabs()
        {
            try
            {
                var all = All().ToArray();
                var buildings = all.Where(p => p is BuildingPrefab).ToArray();
                string s = "== BuildingPrefab " + buildings.Length + " ==\n";
                foreach (var p in buildings)
                {
                    var bp = p as BuildingPrefab;
                    bool av = false;
                    try { av = registry.IsAvailable(bp); } catch { }
                    s += bp.name + " | builtin=" + bp.isBuiltin + " | user=" + (bp.asset != null && bp.asset.database == AssetDatabase.user) + " | avail=" + av + "\n";
                }
                var nets = all.OfType<NetPrefab>().ToArray();
                s += "== NetPrefab " + nets.Length + " ==\n";
                foreach (var p in nets) if (p != null) s += p.name + "\n";
                var areas = all.OfType<AreaPrefab>().ToArray();
                s += "== AreaPrefab " + areas.Length + " ==\n";
                foreach (var p in areas) if (p != null) s += p.name + "\n";
                s += "== ObjectPrefab hints ==\n";
                foreach (var p in all.OfType<ObjectPrefab>())
                {
                    if (p == null || p.name == null) continue;
                    string n = p.name;
                    if (n.IndexOf("Tree", StringComparison.OrdinalIgnoreCase) < 0 && n.IndexOf("Bush", StringComparison.OrdinalIgnoreCase) < 0
                        && n.IndexOf("Bench", StringComparison.OrdinalIgnoreCase) < 0 && n.IndexOf("Light", StringComparison.OrdinalIgnoreCase) < 0
                        && n.IndexOf("Stop", StringComparison.OrdinalIgnoreCase) < 0 && n.IndexOf("Access", StringComparison.OrdinalIgnoreCase) < 0
                        && n.IndexOf("Spawn", StringComparison.OrdinalIgnoreCase) < 0 && n.IndexOf("Kiosk", StringComparison.OrdinalIgnoreCase) < 0
                        && n.IndexOf("Trash", StringComparison.OrdinalIgnoreCase) < 0 && n.IndexOf("Flower", StringComparison.OrdinalIgnoreCase) < 0) continue;
                    s += n + "\n";
                }
                File.WriteAllText(Paths.In("prefab-dump.txt"), s, System.Text.Encoding.UTF8);
                Paths.Note("DUMPED", "prefab-dump.txt written: prefabs=" + all.Length + " buildings=" + buildings.Length + " nets=" + nets.Length + " areas=" + areas.Length);
            }
            catch (Exception e) { Paths.Note("DUMP_WARN", e.Message); }
        }

        private static ObjectSubObjectInfo StopObject(ObjectPrefab prefab, float3 pos, float yaw)
        {
            var o = new ObjectSubObjectInfo();
            o.m_Object = prefab;
            o.m_Position = pos;
            o.m_Rotation = quaternion.RotateY(math.radians(yaw));
            o.m_ParentMesh = 0;
            o.m_GroupIndex = -1;
            o.m_Probability = 100;
            return o;
        }


        private readonly List<ObjectSubObjectInfo> details = new List<ObjectSubObjectInfo>();
        private readonly List<ObjectSubNetInfo> networks = new List<ObjectSubNetInfo>();
        private readonly List<ObjectSubAreaInfo> areas = new List<ObjectSubAreaInfo>();
        private PrefabBase[] catalog;

        private T BuiltIn<T>(string name) where T : PrefabBase
        {
            var result = catalog.OfType<T>().FirstOrDefault(a => a.isBuiltin && a.name == name);
            if (result == null) throw new InvalidOperationException("Missing built-in prefab " + name);
            return result;
        }

        private void Place(string name, float3 position, float yaw, float age)
        {
            var prop = StopObject(BuiltIn<ObjectPrefab>(name), position, yaw);
            if (name == "Pedestrian Access Location" && position.y == 0f) prop.m_ParentMesh = -1;
            prop.m_Age = age;
            prop.m_PreserveAge = age > 0;
            details.Add(prop);
        }

        private void Track(string name, float3 a, float3 b, int i, int j)
        {
            networks.Add(new ObjectSubNetInfo {
                m_NetPrefab = BuiltIn<NetPrefab>(name), m_NodeIndex = new int2(i,j),
                m_BezierCurve = StationStraight(a,b), m_ParentMesh = new int2(0,0)
            });
        }

        private void Area(string name, float3 a, float3 b, float3 c, float3 d)
        {
            areas.Add(new ObjectSubAreaInfo {
                m_AreaPrefab = BuiltIn<AreaPrefab>(name), m_NodePositions = new [] {a,b,c,d},
                m_ParentMeshes = name == "Walking Area" ? new int[] {-1,-1,-1,-1} : new int[4]
            });
        }

        private void AttachProps(BuildingPrefab p, bool station)
        {
            catalog = All().ToArray();
            details.Clear();
            if(station) StationDetails();
            else if (current != null && current.IsDragon) {
                DragonDetails();
                areas.Clear();
                DragonFront();
                p.AddOrGetComponent<ObjectSubAreas>().m_SubAreas = areas.ToArray();
            }
            else {
                PavilionDetails();
                areas.Clear();
                PavilionFront();
                p.AddOrGetComponent<ObjectSubAreas>().m_SubAreas = areas.ToArray();
            }
            p.AddOrGetComponent<ObjectSubObjects>().m_SubObjects = details.ToArray();
            catalog = null;
        }

        private void ConfigureStation(BuildingPrefab p)
        {
            SameComponentGuard(p, original);
            Paths.Note("CONFIGURING", p.name + " / " + p.asset.subPath);
            foreach (var c in p.components.Where(c => c != null).ToArray())
            {
                switch (c.GetType().Name)
                {
                    case "ObjectSubObjects": case "ObjectSubLanes": case "ObjectSubAreas": case "ObjectSubNets":
                    case "EffectSource": case "ObsoleteIdentifiers": case "ActivityLocation": case "SpawnableObject":
                    case "Unlockable": case "UnlockOnBuild": case "CompanyObject": case "BuildingTerraformOverride":
                        p.Remove(c.GetType()); break;
                }
            }
            p.m_LotWidth = current.LotW;
            p.m_LotDepth = current.LotD;
            p.m_AccessType = BuildingAccessType.Front;
            var ui = Part<UIObject>(p);
            if (ui == null || ui.m_Group == null)
                throw new InvalidOperationException(Mod.Text("游戏未复制必要的车站组件。", "The game did not copy the required station components."));
            ui.m_IsDebugObject = false;
            ui.m_Priority = 245;
            var price = Part<PlaceableObject>(p);
            if (price != null) { price.m_ConstructionCost = StationCost; price.m_XPReward = StationXP; }
            var service = Part<ServiceConsumption>(p);
            if (service != null) service.m_Upkeep = StationUpkeep;


            catalog = All().ToArray();
            networks.Clear();
            areas.Clear();
            TrackLayout();
            int first = TrackNodes;
            var path = BuiltIn<NetPrefab>("Invisible Pedestrian Path");
            for (int k=0; k<BayPaths.Links.Length; k+=2)
            {
                int i=BayPaths.Links[k], j=BayPaths.Links[k+1];
                var a=BayPaths.Nodes[i]; var b=BayPaths.Nodes[j];
                if (math.distance(a.xz,b.xz)<0.1f) throw new InvalidOperationException("Vertical path");
                networks.Add(new ObjectSubNetInfo {
                    m_NetPrefab=path, m_NodeIndex=new int2(first+i,first+j),
                    m_BezierCurve=StationStraight(a,b), m_ParentMesh=new int2(a.y==0f ? -1 : 0,b.y==0f ? -1 : 0)
                });
            }
            PlatformLayout();
            AttachProps(p,true);
            p.AddOrGetComponent<ObjectSubAreas>().m_SubAreas=areas.ToArray();
            p.AddOrGetComponent<ObjectSubNets>().m_SubNets=networks.ToArray();
            ui.m_Icon = AddIcon(p);
            for(int i=0;i<current.Locales.Length;i++)
                AddLocale(p,current.Locales[i],current.Titles[i],current.Descs[i]);
            registry.UpdatePrefab(p);
            p.asset.MarkDirty();
            p.asset.Save(force:true);
            Paths.Note("SAVED", current.Id+" / networks="+networks.Count+" / areas="+areas.Count);
            readback=true;
        }
    }
}
