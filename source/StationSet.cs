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

        private static PrefabBase FindByName(PrefabBase[] all, string name)
        {
            return all.Where(p => p != null && string.Equals(p.name, name, StringComparison.OrdinalIgnoreCase)).FirstOrDefault();
        }

        private static PrefabBase FindFirstByName(PrefabBase[] all, string[] names)
        {
            foreach (var name in names)
            {
                var p = FindByName(all, name);
                if (p != null) return p;
            }
            return null;
        }

        private static string NamesWhere(PrefabBase[] all, string filter)
        {
            string s = "";
            foreach (var p in all)
            {
                if (p == null || p.name == null) continue;
                if (filter != null && p.name.IndexOf(filter, StringComparison.OrdinalIgnoreCase) < 0) continue;
                s += p.name + " [" + p.GetType().Name + "]\n";
            }
            return s;
        }

        private void DumpStationDiagnostics(PrefabBase[] all)
        {
            try
            {
                string s = "== BuildingPrefab containing Station ==\n" + NamesWhere(all.Where(p => p is BuildingPrefab).ToArray(), "Station");
                s += "== NetPrefab names ==\n" + NamesWhere(all.Where(p => p is NetPrefab).ToArray(), null);
                s += "== AreaPrefab names ==\n" + NamesWhere(all.Where(p => p is AreaPrefab).ToArray(), null);
                s += "== ObjectPrefab hint names ==\n";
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
            }
            catch (Exception e) { Paths.Note("DUMP_WARN", e.Message); }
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

        private static ObjectSubObjectInfo GroundObject(ObjectPrefab prefab, float3 pos, float yaw)
        {
            var o = new ObjectSubObjectInfo();
            o.m_Object = prefab;
            o.m_Position = pos;
            o.m_Rotation = quaternion.RotateY(math.radians(yaw));
            o.m_ParentMesh = -1;
            o.m_GroupIndex = -1;
            o.m_Probability = 100;
            return o;
        }

        private static float Lenght2(float3 a, float3 b)
        {
            float dx = a.x - b.x, dy = a.y - b.y, dz = a.z - b.z;
            return dx * dx + dy * dy + dz * dz;
        }

        private static float HorizontalDist2(float3 a, float3 b)
        {
            float dx = a.x - b.x, dz = a.z - b.z;
            return dx * dx + dz * dz;
        }

        private static void AddAccess(List<ObjectSubObjectInfo> objList, List<float3> used, ObjectPrefab prefab, float3 pos, float yaw)
        {
            if (prefab == null) return;
            foreach (var p in used)
                if (math.abs(p.x - pos.x) < 0.05f && math.abs(p.y - pos.y) < 0.1f && math.abs(p.z - pos.z) < 0.05f) return;
            used.Add(pos);
            objList.Add(StopObject(prefab, pos, yaw));
        }

        // Chooses a point on the border of the ground Walking Area (x +-150, z -155..160) so a
        // link to pborder keeps a walkable slope: horizontal run >= 4 * |dy| (max rise 25 %).
        private static float3 GroundBorderPoint(float3 pborder)
        {
            float dy = pborder.y - 0.16f;
            if (dy < 0f) dy = -dy;
            float need2 = dy * 4f * dy * 4f;
            var front = new float3(pborder.x, 0.16f, 160f);
            if (HorizontalDist2(front, pborder) >= need2) return front;
            var left = new float3(-150f, 0.16f, pborder.z);
            var right = new float3(150f, 0.16f, pborder.z);
            var back = new float3(pborder.x, 0.16f, -155f);
            float3 best = left; float bestD = HorizontalDist2(left, pborder);
            float d = HorizontalDist2(right, pborder);
            if (d > bestD) { best = right; bestD = d; }
            d = HorizontalDist2(back, pborder);
            if (d > bestD) { best = back; bestD = d; }
            // among candidates far enough for the slope limit, choose the nearest one.
            float dl = HorizontalDist2(left, pborder);
            if (dl >= need2 && dl <= bestD) { best = left; bestD = dl; }
            float dr = HorizontalDist2(right, pborder);
            if (dr >= need2 && dr <= bestD) { best = right; bestD = dr; }
            float db = HorizontalDist2(back, pborder);
            if (db >= need2 && db <= bestD) { best = back; bestD = db; }
            return best;
        }

        private static bool InsidePlatform(StationPlatformInfo pf, float3 n)
        {
            float y = pf.TrackY + 0.85f;
            if (math.abs(n.y - y) > 0.6f) return false;
            float x0, x1, z0, z1;
            if (pf.NorthSouth)
            {
                x0 = pf.Center - 4.5f; x1 = pf.Center + 4.5f; z0 = pf.Along0; z1 = pf.Along1;
            }
            else
            {
                x0 = pf.Along0; x1 = pf.Along1; z0 = pf.Center - 4.5f; z1 = pf.Center + 4.5f;
            }
            return n.x >= x0 - 0.6f && n.x <= x1 + 0.6f && n.z >= z0 - 0.6f && n.z <= z1 + 0.6f;
        }

        private static bool NearAny(List<float3> used, float3 pos, float radius)
        {
            float r2 = radius * radius;
            foreach (var p in used)
            {
                float dx = p.x - pos.x, dy = p.y - pos.y, dz = p.z - pos.z;
                if (dx * dx + dy * dy + dz * dz < r2) return true;
            }
            return false;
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

            var all = All().ToArray();
            DumpStationDiagnostics(all);
            var trainNet = FindByName(all, "Twoway Train Track") as NetPrefab;
            var metroNet = FindByName(all, "Twoway Subway Track") as NetPrefab;
            var tramNet = FindFirstByName(all, new string[] { "Oneway Tram Track", "Double Tram Track", "Oneway Tram Track - Inside" }) as NetPrefab;
            var hangArea = FindByName(all, "Hangaround Area") as AreaPrefab;
            var trainStop = FindByName(all, "Integrated Passenger Train Stop") as ObjectPrefab;
            var metroStop = FindByName(all, "Integrated Subway Stop - Middle") as ObjectPrefab;
            var tramStop = FindFirstByName(all, new string[] { "Integrated Passenger Tram Stop", "Integrated Tram Stop" }) as ObjectPrefab;
            var spawnObj = FindByName(all, "Pedestrian Spawn Location") as ObjectPrefab;
            var accessObj = FindByName(all, "Pedestrian Access Location") as ObjectPrefab;
            var pedNet = FindByName(all, "Invisible Pedestrian Path") as NetPrefab;
            string note = "";

            // ---- built-in tracks (Network/tracks.csv) ----
            var netList = new List<ObjectSubNetInfo>();
            int nodeIndex = 0;
            foreach (var netInfo in StationData.Nets)
            {
                NetPrefab net = netInfo.Mode == "rail" ? trainNet : netInfo.Mode == "metro" ? metroNet : tramNet;
                if (net == null) { note += "no " + netInfo.Mode + " net; "; continue; }
                var sn = new ObjectSubNetInfo();
                sn.m_NetPrefab = net;
                sn.m_BezierCurve = StationStraight(netInfo.A, netInfo.D);
                sn.m_NodeIndex = new int2(nodeIndex, nodeIndex + 1);
                sn.m_ParentMesh = new int2(0, 0);
                netList.Add(sn);
                nodeIndex += 2;
            }

            // ---- all CSV walking links as Invisible Pedestrian Path sub-nets (walk, stairs, lift, platform, skywalk, crossing) ----
            int[] pedDegree = new int[BayPaths.Nodes.Length];
            if (pedNet != null)
            {
                int count = BayPaths.Links.Length / 2;
                for (int i = 0; i < count; i++)
                {
                    int s = BayPaths.Links[i * 2], e = BayPaths.Links[i * 2 + 1];
                    if (s < 0 || e < 0 || s >= BayPaths.Nodes.Length || e >= BayPaths.Nodes.Length) continue;
                    float3 pa = BayPaths.Nodes[s], pb = BayPaths.Nodes[e];
                    if (Lenght2(pa, pb) < 0.0001f) continue;           // merged duplicate / zero-length edge
                    var pn = new ObjectSubNetInfo();
                    pn.m_NetPrefab = pedNet;
                    pn.m_BezierCurve = StationStraight(pa, pb);
                    pn.m_NodeIndex = new int2(1000 + s, 1000 + e);
                    pn.m_ParentMesh = new int2(0, 0);
                    netList.Add(pn);
                    pedDegree[s]++;
                    pedDegree[e]++;
                }
            }
            else note += "no pedestrian net; ";

            // ---- stops on each platform face (offsets from the cs2-mcp station recipe) ----
            var objList = new List<ObjectSubObjectInfo>();
            var accessPos = new List<float3>();
            foreach (var pf in StationData.Platforms)
            {
                float alongMid = (pf.Along0 + pf.Along1) * 0.5f;
                float platY = pf.TrackY + 0.85f;
                float3 pborder = pf.NorthSouth
                    ? new float3(pf.Center, platY, pf.Along1)
                    : new float3(alongMid, platY, pf.Center + 4.5f);
                if (accessObj != null)
                {
                    AddAccess(objList, accessPos, accessObj, pborder, 0f);
                }
                ObjectPrefab stopPrefab = pf.Mode == "rail" ? trainStop : pf.Mode == "metro" ? metroStop : tramStop;
                if (stopPrefab == null) { note += "no " + pf.Mode + " stop; "; continue; }
                float offset = pf.Mode == "rail" ? 2.5f : pf.Mode == "metro" ? 1.5f : 1.5f;
                float dy = pf.Mode == "metro" ? 1.0f : -0.2f;
                foreach (var t in pf.Tracks)
                {
                    float side = pf.Center >= t ? 1f : -1f;
                    float3 pos = pf.NorthSouth
                        ? new float3(t + side * offset, pf.TrackY + dy, alongMid)
                        : new float3(alongMid, pf.TrackY + dy, t + side * offset);
                    float yaw = pf.NorthSouth ? (side < 0f ? 90f : -90f) : (side < 0f ? 0f : 180f);
                    objList.Add(StopObject(stopPrefab, pos, yaw));
                    if (spawnObj != null)
                    {
                        float3 sp = pf.NorthSouth
                            ? new float3(pos.x, pos.y, pos.z + (side > 0 ? 1.8f : -1.8f))
                            : new float3(pos.x + (side > 0 ? 1.8f : -1.8f), pos.y, pos.z);
                        objList.Add(StopObject(spawnObj, sp, yaw));
                    }
                }
            }
            if (accessObj != null)
            {
                // Markers inside every Hangaround Area (join the platform area with the CSV pedestrian network).
                foreach (var pf in StationData.Platforms)
                {
                    int added = 0;
                    for (int i = 0; i < BayPaths.Nodes.Length && added < 4; i++)
                    {
                        if (pedDegree[i] <= 0) continue;
                        var wn = BayPaths.Nodes[i];
                        if (!InsidePlatform(pf, wn)) continue;
                        AddAccess(objList, accessPos, accessObj, wn, 0f);
                        added++;
                    }
                }
                // Markers at every path end not sitting on the lot border.
                for (int i = 0; i < BayPaths.Nodes.Length; i++)
                {
                    if (pedDegree[i] != 1) continue;                  // Access markers only at path ends
                    var wn = BayPaths.Nodes[i];
                    if (math.abs(wn.x) >= 159.9f || math.abs(wn.z) >= 159.9f) continue;
                    AddAccess(objList, accessPos, accessObj, wn, 0f);
                }
                // Street link: 0.5 m inside the front lot edge (vanilla rule), next to the South node.
                AddAccess(objList, accessPos, accessObj, new float3(0f, 0.16f, 159.5f), 180f);
            }

            // ---- native game trees and street props on the CSV walking nodes (ground) ----
            string[] treeNames = new string[] { "TreeCityRandom01", "NA_LondonPlaneTree01", "NA_LindenTree01" };
            string[] bushNames = new string[] { "BushCityRandom01", "GreenBushWild01", "GreenBushWild02", "FlowerBushWild01", "FlowerBushWild02" };
            string[] benchNames = new string[] { "GardenBench03", "GardenBenchRandom01" };
            string[] lampNames = new string[] { "LightpolePark03", "StreetlightDouble01", "StreetlightSingle03" };
            string[] binNames = new string[] { "Trashbin01", "TrashbinRandom01" };
            string[] kioskNames = new string[] { "Kiosk01", "KioskRandom01" };
            var treeP = FindFirstByName(all, treeNames) as ObjectPrefab;
            var bushP = FindFirstByName(all, bushNames) as ObjectPrefab;
            var benchP = FindFirstByName(all, benchNames) as ObjectPrefab;
            var lampP = FindFirstByName(all, lampNames) as ObjectPrefab;
            var binP = FindFirstByName(all, binNames) as ObjectPrefab;
            var kioskP = FindFirstByName(all, kioskNames) as ObjectPrefab;
            note += "trees=" + (treeP != null ? treeP.name : "none") + " bushs=" + (bushP != null ? bushP.name : "none") + " ";
            int[] spot = new int[] { 3, 4, 5, 6, 19, 20, 21, 22, 55, 56, 59, 60, 73, 76, 77, 79 };
            var propPos = new List<float3>();
            int qi = 0;
            foreach (var idx in spot)
            {
                if (idx < 0 || idx >= BayPaths.Nodes.Length) continue;
                float3 pos = BayPaths.Nodes[idx];
                if (pos.y < -0.5f || pos.y > 2.5f) continue;
                if (NearAny(accessPos, pos, 1.2f) || NearAny(propPos, pos, 1.2f)) continue;
                ObjectPrefab prop = null;
                if (qi == 8) prop = kioskP;
                else if (qi == 13) prop = binP;
                else if (qi % 5 == 2) prop = benchP;
                else if (qi % 5 == 4) prop = lampP;
                else if (qi % 3 == 1) prop = bushP;
                else prop = treeP;
                qi++;
                if (prop == null) continue;
                objList.Add(GroundObject(prop, pos, (qi * 47) % 360));
                propPos.Add(pos);
            }

            var subNets = p.AddOrGetComponent<ObjectSubNets>();
            subNets.m_SubNets = netList.ToArray();
            var subObjects = p.AddOrGetComponent<ObjectSubObjects>();
            subObjects.m_SubObjects = objList.ToArray();

            // ---- platform hangaround areas (N+1 clockwise polygon nodes, parent mesh 0) ----
            var areaList = new List<ObjectSubAreaInfo>();
            if (hangArea != null)
            {
                foreach (var pf in StationData.Platforms)
                {
                    float hw = 4.5f;
                    float y = pf.TrackY + 0.85f;
                    float x0, x1, z0, z1;
                    if (pf.NorthSouth)
                    {
                        x0 = pf.Center - hw; x1 = pf.Center + hw;
                        z0 = pf.Along0; z1 = pf.Along1;
                    }
                    else
                    {
                        x0 = pf.Along0; x1 = pf.Along1;
                        z0 = pf.Center - hw; z1 = pf.Center + hw;
                    }
                    var ar = new ObjectSubAreaInfo();
                    ar.m_AreaPrefab = hangArea;
                    ar.m_NodePositions = new float3[]
                    {
                        new float3(x0, y, z1), new float3(x1, y, z1), new float3(x1, y, z0),
                        new float3(x0, y, z0), new float3(x0, y, z1)
                    };
                    ar.m_ParentMeshes = new int[] { 0, 0, 0, 0, 0 };
                    areaList.Add(ar);
                }
            }
            else note += "no Hangaround Area; ";
            var walkArea = FindByName(all, "Walking Area") as AreaPrefab;
            if (walkArea != null)
            {
                // Ground concourse reaches the lot front edge (z=160) so the CSV South lane end and the street access marker connect.
                var ar = new ObjectSubAreaInfo();
                ar.m_AreaPrefab = walkArea;
                ar.m_NodePositions = new float3[]
                {
                    new float3(-150f, 0.16f, 160f), new float3(150f, 0.16f, 160f),
                    new float3(150f, 0.16f, -155f), new float3(-150f, 0.16f, -155f), new float3(-150f, 0.16f, 160f)
                };
                ar.m_ParentMeshes = new int[] { 0, 0, 0, 0, 0 };
                areaList.Add(ar);
            }
            else note += "no Walking Area; ";
            var subAreas = p.AddOrGetComponent<ObjectSubAreas>();
            subAreas.m_SubAreas = areaList.ToArray();

            // Pedestrian links are ObjectSubNets with Invisible Pedestrian Path (above); no ObjectSubLanes are added.

            ui.m_Icon = AddIcon(p);
            for (int i = 0; i < current.Locales.Length; i++)
                AddLocale(p, current.Locales[i], current.Titles[i], current.Descs[i]);
            registry.UpdatePrefab(p);
            p.asset.MarkDirty();
            p.asset.Save(force: true);
            Paths.Note("SAVED", Mod.Text("已保存车站 " + current.Id + "：内置子网 " + netList.Count + "，停靠点/物件 " + objList.Count + "，站台区 " + areaList.Count + "；" + note,
                "Saved station " + current.Id + ": sub-nets " + netList.Count + ", stops/props " + objList.Count + ", platform areas " + areaList.Count + "; " + note));
            readback = true;
        }
    }
}
