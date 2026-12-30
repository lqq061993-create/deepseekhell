// Blue Whale Station & Pavilion. Builds two native user assets in the Cities: Skylines II editor.
// C# 5, no dependency on a network service, Harmony, a custom save type or a DLC model.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading.Tasks;
using Colossal.IO.AssetDatabase;
using Colossal.Logging;
using Colossal.Mathematics;
using Game;
using Game.Modding;
using Game.Prefabs;
using Game.SceneFlow;
using Game.UI.Editor;
using Unity.Entities;
using Unity.Mathematics;

[assembly: AssemblyTitle("DFY_BlueWhale")]
[assembly: AssemblyDescription("Blue Whale Station and Pavilion local editor asset generator")]
[assembly: AssemblyVersion("0.9.1.0")]
[assembly: AssemblyFileVersion("0.9.1.0")]
namespace Dafeiyu.Pavilion
{
    internal static class Mod
    {
        internal static string Text(string zh, string en) =>
            (GameManager.instance?.localizationManager?.activeLocaleId?.StartsWith("zh", StringComparison.OrdinalIgnoreCase) ?? true) ? zh : en;
    }

    public sealed class PavilionMod : IMod
    {
        public void OnLoad(UpdateSystem updates)
        {
            if (Paths.Pending) Paths.Note("WAIT_EDITOR", Mod.Text("请进入空白编辑器，安装期间不要切换地图。", "Enter an empty editor; do not switch maps during the install."));
            else if (File.Exists(Paths.In("built.ok")) && !File.Exists(Paths.In("placed.ok")))
                Paths.Note("WAIT_CITY", Mod.Text("已生成本地建筑，等待进入测试城市复核。", "Local buildings built; enter a test city to verify them."));
            else return;
            updates.UpdateAt<PavilionSystem>(SystemUpdatePhase.MainLoop);
        }
        public void OnDispose() { }
    }

    internal static class Paths
    {
        internal const string Id = "DFY_BlueWhale";
        internal const string PavilionId = "BlueWhalePavilionPark";
        internal const string BayId = "WhaleBayCity";
        internal const string DragonId = "DroolingDragonStatue";
        internal static readonly string Root = Path.Combine(UnityEngine.Application.persistentDataPath, "ModsData", "DFY.PavilionSetup");
        internal static string In(string name) { return Path.Combine(Root, name); }
        internal static bool Pending
        {
            get { return File.Exists(In("install.request")) && !File.Exists(In("built.ok")); }
        }
        internal static void Note(string stage, string message)
        {
            try
            {
                string line = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + " [" + stage + "] " + message;
                File.AppendAllText(In("progress.txt"), line + Environment.NewLine, System.Text.Encoding.UTF8);
                File.WriteAllText(In("status.txt"), line, System.Text.Encoding.UTF8);
            }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }
    }

    public sealed partial class PavilionSystem : GameSystemBase
    {
        private sealed class Target
        {
            internal string Id;
            internal string IconFile;
            internal int LotW, LotD;
            internal int Lanes;
            internal bool IsPavilion;
            internal bool IsDragon;
            internal string[] TemplateNames;
            internal string[] Locales;
            internal string[] Titles;
            internal string[] Descs;
        }

        private bool finished;
        private int idleFrames, searchFrames;
        private Task import;
        private PrefabSystem registry;
        private BuildingPrefab original;
        private NetLanePrefab walkway;
        private string icon;
        private bool readback;
        private int verifyFrames;
        private bool watching, announced;
        private bool? cityCheck;
        private EntityQuery buildings;
        private float stopTime, nextSample;
        private Target[] targets;
        private int targetIndex;
        private Target current;
        private bool dumped;
        private readonly HashSet<string> connected = new HashSet<string>();
        private string[] receipts;
        private const string Signature = "DFY.BlueWhale.0.3";

        private static Target[] CreateTargets()
        {
            var pavilion = new Target();
            pavilion.Id = Paths.PavilionId;
            pavilion.IconFile = Paths.PavilionId + "_Icon.png";
            pavilion.LotW = 8;
            pavilion.LotD = 8;
            pavilion.Lanes = PavilionCount;
            pavilion.IsPavilion = true;
            pavilion.Locales = new string[] { "zh-HANS", "zh-HANT", "en-US" };
            pavilion.Titles = new string[] { "大肥鱼 · 蓝鲸幻想馆", "大肥魚 · 藍鯨幻想館", "Dafeiyu · Blue Whale Pavilion" };
            pavilion.Descs = new string[] {
                "从双鲸尾水庭走入海洋展馆。32 米高的大肥鱼俯瞰广场，为城市吸引游客，提供室内休闲。每座城市限建一座。",
                "從雙鯨尾水庭走入海洋展館。32 公尺高的大肥魚俯瞰廣場，為城市吸引遊客，提供室內休閒。每座城市限建一座。",
                "A 32 m sculpture of Dafeiyu welcomes visitors to the marine pavilion and its twin whale-tail pools. One per city." };
            var bay = new Target();
            bay.Id = Paths.BayId;
            bay.IconFile = Paths.BayId + "_Icon.png";
            bay.LotW = 50;
            bay.LotD = 76;
            bay.Lanes = BayPaths.Links.Length / 2;
            bay.IsPavilion = false;
            bay.TemplateNames = new string[] { "TrainStation01", "TrainStation02", "TrainStation03", "SubwayStationElevated02" };
            bay.Locales = new string[] { "zh-HANS", "zh-HANT", "en-US" };
            bay.Titles = new string[] { "蓝色大肥鱼站 · 新春宫城", "藍色大肥魚站 · 新春宮城", "Blue Whale Bay Station · Spring Palace City" };
            bay.Descs = new string[] {
                "穿过钟楼下的站厅和银杏花园，可沿空中连廊前往后方铁路站台。前部一层设有轨电车，地下设两层地铁。",
                "穿過鐘樓下的站廳和銀杏花園，可沿空中連廊前往後方鐵路月台。前部一樓設有軌電車，地下設兩層地鐵。",
                "Glass walkways span the gardens between the palace and the railway platforms. Trams stop at street level, with two metro levels below." };
            var dragon = new Target();
            dragon.Id = Paths.DragonId;
            dragon.IconFile = Paths.DragonId + "_Icon.png";
            dragon.LotW = 10;
            dragon.LotD = 10;
            dragon.Lanes = DragonCount;
            dragon.IsPavilion = true;
            dragon.IsDragon = true;
            dragon.Locales = new string[] { "zh-HANS", "zh-HANT", "en-US" };
            dragon.Titles = new string[] { "口水龙雕像", "口水龍雕像", "Drooling Dragon Statue" };
            dragon.Descs = new string[] {
                "高达 46 米的圣诞口水龙巨型手办雕像矗立在 10×10 冬日红金雪地广场中央。呆萌死鱼眼与晶莹口水成为城市最吸睛的节庆地标，大幅提升周边吸引力、休闲度与游客到访量。每座城市限建一座。",
                "高達 46 公尺的聖誕口水龍巨型公仔雕像矗立於 10×10 冬日紅金雪地廣場中央。呆萌死魚眼與晶瑩口水成為城市最吸睛的節慶地標，大幅提升周邊吸引力、休閒度與遊客造訪量。每座城市限建一座。",
                "A towering 46 m Christmas chibi dragon figurine statue standing in a 10x10 red-and-gold winter plaza. Its deadpan eyes and sparkling drool draw tourists citywide and boost leisure and attractiveness. One per city." };
            return new Target[] { pavilion, bay, dragon };
        }

        protected override void OnUpdate()
        {
            if (finished) return;
            try
            {
                var app = GameManager.instance;
                if (!cityCheck.HasValue) cityCheck = File.Exists(Paths.In("built.ok"));
                if (cityCheck.Value)
                {
                    if(app != null && !app.isGameLoading && app.gameMode == GameMode.Game) CheckCity();
                    else idleFrames = 0;
                    return;
                }
                if (app == null || app.isGameLoading || app.gameMode != GameMode.Editor)
                {
                    idleFrames = 0;
                    if (import != null || readback) throw new InvalidOperationException(Mod.Text("编辑器已关闭，停止设置。重新打开前请查看状态。", "The editor was closed; configuration stopped. Check the status before reopening."));
                    return;
                }
                if (++idleFrames < 150) return;
                if (registry == null) registry = World.GetOrCreateSystemManaged<PrefabSystem>();
                if (targets == null) { targets = CreateTargets(); receipts = new string[targets.Length]; }
                if (!dumped) { dumped = true; DumpAllPrefabs(); }
                if (readback) { Verify(); return; }
                if (targetIndex >= targets.Length) return;
                if (current == null)
                {
                    if (!Paths.Pending) { finished = true; return; }
                    current = targets[targetIndex];
                    searchFrames = 0;
                }
                if (import == null)
                {
                    if (FindBuilding(current.Id) != null)
                    {
                        Paths.Note("REUSED", Mod.Text("检测到已生成的本地资产 " + current.Id + "，跳过重复导入并校验。", "Found existing local asset " + current.Id + "; skipping the duplicate import and verifying it."));
                        readback = true;
                        return;
                    }
                    Begin();
                    return;
                }
                if (!import.IsCompleted) return;
                if (import.IsCanceled) throw new OperationCanceledException(Mod.Text("导入已取消。", "The import was canceled."));
                if (import.IsFaulted) throw import.Exception.GetBaseException();
                var result = import.GetType().GetProperty("Result");
                if (result != null && result.GetValue(import, null) == null)
                    throw new InvalidOperationException(Mod.Text("游戏导入器未返回结果，请查看 AssetPipeline.log 和 Editor.log。", "The game importer returned no result; see AssetPipeline.log and Editor.log."));
                var candidate = FindBuilding(current.Id);
                if (candidate == null && ++searchFrames < 360) return;
                if (candidate == null) throw new InvalidOperationException(Mod.Text("未找到导入后的建筑 " + current.Id + "。请查看 AssetPipeline.log 和 Editor.log。", "No building was found after import for " + current.Id + "; see AssetPipeline.log and Editor.log."));
                Configure(candidate);
            }
            catch (Exception error)
            {
                finished = true;
                Exception cause = error.GetBaseException();
                Paths.Note("FAILED", cause.GetType().Name + " " + cause.Message + Environment.NewLine + cause.StackTrace);
            }
        }

        // Read-only check on the next launch. Never places, edits or saves a city.
        private void CheckCity()
        {
            if (++idleFrames < 180) return;
            if (targets == null) { targets = CreateTargets(); receipts = new string[targets.Length]; }
            float now = UnityEngine.Time.realtimeSinceStartup;
            if (now < nextSample) return;
            nextSample = now + 8f;
            if (!watching)
            {
                registry = World.GetOrCreateSystemManaged<PrefabSystem>();
                buildings = GetEntityQuery(new EntityQueryDesc
                {
                    All = new[] { ComponentType.ReadOnly<Game.Buildings.Building>(), ComponentType.ReadOnly<PrefabRef>() },
                    None = new[] { ComponentType.ReadOnly<Game.Common.Deleted>(), ComponentType.ReadOnly<Game.Tools.Temp>() }
                });
                stopTime=now+1200f;
                watching=true;
            }
            if (now > stopTime) { Paths.Note("CHECK_ENDED", Mod.Text("本次路网检查结束，重启游戏可再次检测。", "This road check has ended; restart the game to check again.")); finished=true;return; }
            if (!announced)
            {
                string menu = "";
                foreach (var t in targets)
                {
                    BuildingPrefab p = FindBuilding(t.Id);
                    Entity type;
                    if (p == null || !registry.TryGetEntity(p, out type) || !EntityManager.Exists(type))
                        throw new InvalidOperationException(Mod.Text("本次启动未找到已注册的 " + t.Id + "。请检查资产加载日志。", "The registered " + t.Id + " was not found in this session; check the asset loading log."));
                    var ui = Part<UIObject>(p);
                    bool kept = p.m_LotWidth == t.LotW && p.m_LotDepth == t.LotD && ui != null && ui.m_Group != null;
                    if (t.IsPavilion)
                    {
                        var lanes = Part<ObjectSubLanes>(p);
                        int expectedAttr = t.IsDragon ? 120 : 75;
                        kept = kept && lanes != null && lanes.m_SubLanes != null && lanes.m_SubLanes.Length == t.Lanes
                            && Part<UniqueObject>(p) != null && Part<Attraction>(p) != null && Part<Attraction>(p).m_Attractiveness == expectedAttr;
                    }
                    else
                    {
                        var sn = Part<ObjectSubNets>(p); var so = Part<ObjectSubObjects>(p); var sa = Part<ObjectSubAreas>(p);
                        kept = kept && sn != null && sn.m_SubNets != null && sn.m_SubNets.Length == TrackEdges+t.Lanes
                            && so != null && so.m_SubObjects != null && so.m_SubObjects.Length > 0
                            && sa != null && sa.m_SubAreas != null && sa.m_SubAreas.Length > 0;
                    }
                    if (!kept)
                        throw new InvalidOperationException(Mod.Text("重启后 " + t.Id + " 的地块、道路或组件未完整保留。", t.Id + " did not keep its lot, road or components after restart."));
                    if (menu.Length == 0) menu = ui.m_Group.name;
                }
                Paths.Note("RELOADED", Mod.Text("已在城市回读两座建筑组件，菜单组 " + menu + "。请沿道路手动放置。", "Read back both landmark components in the city; menu group " + menu + ". Place them manually by roads."));
                announced=true;
            }
            foreach (var t in targets)
            {
                if(connected.Contains(t.Id)) continue;
                BuildingPrefab p = FindBuilding(t.Id);
                Entity type;
                if (p == null || !registry.TryGetEntity(p, out type) || !EntityManager.Exists(type)) continue;
                // One bulk read instead of a managed component lookup per building.
                using (var refs=buildings.ToComponentDataArray<PrefabRef>(Unity.Collections.Allocator.Temp))
                {
                    for(int i=0;i<refs.Length;i++)
                    {
                        if(refs[i].m_Prefab!=type) continue;
                        using(var instances=buildings.ToEntityArray(Unity.Collections.Allocator.Temp))
                        {
                            if(i>=instances.Length) return;
                            var b=instances[i];
                            if(!EntityManager.Exists(b) || EntityManager.GetComponentData<PrefabRef>(b).m_Prefab!=type) return;
                            Entity road=EntityManager.GetComponentData<Game.Buildings.Building>(b).m_RoadEdge;
                            if(road == Entity.Null || !EntityManager.Exists(road))
                            {
                                Paths.Note("NO_ROAD", Mod.Text("检测到 " + t.Id + "，等待接入道路。请核对临街方向。", t.Id + " was detected; waiting for a road connection. Check the street-facing side."));
                                continue;
                            }
                            connected.Add(t.Id);
                            if (connected.Count < targets.Length) {
                                Paths.Note("ROAD_OK",t.Id);
                                break;
                            }
                            File.WriteAllText(Paths.In("placed.ok"),string.Join(",",connected)+" / "+DateTime.UtcNow.ToString("o"));
                            Paths.Note("PLACED", Mod.Text("已读到 " + t.Id + " 与道路连接。游客到访与存档重载请另行核对。", "Read " + t.Id + " and its road connection. Check visitors and save reload separately."));
                            finished=true;
                            return;
                        }
                    }
                }
            }
        }

        // Only read the registry. All changes are applied to our own newly imported user prefabs.
        private IEnumerable<PrefabBase> All()
        {
            const BindingFlags flags = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
            var type = typeof(PrefabSystem);
            var view = type.GetProperty("prefabs", flags);
            var field = type.GetField("m_Prefabs", flags);
            object source = view != null ? view.GetValue(registry, null) : (field == null ? null : field.GetValue(registry));
            var list = source as IEnumerable;
            if (list == null) throw new MissingMemberException("PrefabSystem.prefabs");
            return list.OfType<PrefabBase>().Where(x => x != null);
        }

        private static bool IsNamed(PrefabBase p, string id)
        {
            return string.Equals(p.name, id, StringComparison.OrdinalIgnoreCase);
        }

        private BuildingPrefab FindBuilding(string id)
        {
            var found = All().OfType<BuildingPrefab>().Where(p => IsNamed(p, id)).ToArray();
            if (found.Length > 1) throw new InvalidOperationException(Mod.Text("有多个同名建筑 " + id + "，不会写入。", "Several buildings share the name " + id + "; nothing will be written."));
            if (found.Length == 0) return null;
            var p = found[0];
            if (p.asset == null || p.asset.database != AssetDatabase.user || ReferenceEquals(p,original))
                throw new InvalidOperationException(Mod.Text("目标不属于用户本地资产，已停止。", "The target is not a user local asset; stopped."));
            if (p.m_Meshes == null || p.m_Meshes.Length == 0 || p.m_Meshes[0].m_Mesh == null)
                throw new InvalidOperationException(Mod.Text("导入结果没有主网格。", "The import result has no main mesh."));
            return p;
        }

        private static T Part<T>(PrefabBase item) where T : ComponentBase
        {
            return item.components.OfType<T>().FirstOrDefault();
        }
        private static bool HasPart(PrefabBase p, string name)
        {
            return p.components.Any(c => c != null && c.GetType().Name == name);
        }
        private static bool Suitable(BuildingPrefab p)
        {
            if (!p.isBuiltin || p.components == null || p.m_AccessType != BuildingAccessType.Front) return false;
            var ui = Part<UIObject>(p);
            return ui != null && ui.m_Group != null && !ui.m_IsDebugObject &&
                Part<Park>(p) != null && Part<Attraction>(p) != null && Part<LeisureProvider>(p) != null &&
                Part<PlaceableObject>(p) != null && Part<ServiceConsumption>(p) != null &&
                !HasPart(p,"ServiceUpgrade") && !HasPart(p,"SpawnableBuilding") &&
                !HasPart(p,"TransportStation") && !HasPart(p,"WaterPowered") &&
                !HasPart(p,"ShorelineObject") && !HasPart(p,"WaterSource");
        }
        private static int Rank(BuildingPrefab p)
        {
            string key = (p.name + " " + Part<UIObject>(p).m_Group.name).Replace(" ", "").ToLowerInvariant();
            int rank = -Math.Abs(p.m_LotWidth - 8) - Math.Abs(p.m_LotDepth - 8);
            if (key.Contains("plaza")) rank += 80;
            if (key.Contains("landmark")) rank += 90;
            if (key.Contains("fountainplaza")) rank += 300;
            if (key.Contains("bronzestate") || key.Contains("bronzestatue")) rank += 180;
            if (key.Contains("hedgepark")) rank += 100;
            if (Part<UniqueObject>(p) != null) rank += 65;
            if (key.Contains("beach") || key.Contains("pier")) rank -= 1000;
            if (key.Contains("harbor")) rank -= 1000;
            return rank;
        }

        // Use a pedestrian lane actually used as a building sub-lane. Never clone a road or vehicle lane.
        private static NetLanePrefab Walkway(IEnumerable<BuildingPrefab> sources)
        {
            var counts = new Dictionary<NetLanePrefab,int>();
            foreach (var p in sources)
            {
                var data = Part<ObjectSubLanes>(p);
                if (data == null || data.m_SubLanes == null) continue;
                foreach (var line in data.m_SubLanes)
                {
                    if (ReferenceEquals(line,null)) continue;
                    var lane = line.m_LanePrefab;
                    if (lane == null || !lane.isBuiltin) continue;
                    var ped = Part<PedestrianLane>(lane);
                    if (ped == null || ped.m_OnWater || HasPart(lane,"CarLane") || HasPart(lane,"ParkingLane")) continue;
                    int old; counts.TryGetValue(lane,out old);
                    counts[lane] = old + (Part<Park>(p) != null ? 50 : 1);
                }
            }
            return counts.OrderByDescending(k => k.Value).ThenBy(k => k.Key.name, StringComparer.Ordinal).Select(k => k.Key).FirstOrDefault();
        }

        private void Begin()
        {
            string root = Paths.In("Art"), folder = Path.Combine(root,current.Id);
            icon = Paths.In(current.IconFile);
            if (!File.Exists(icon) || !Directory.Exists(folder) || Directory.GetFiles(folder,"*.fbx").Length != 3 ||
                Directory.GetFiles(folder,"*.png").Length != 15 || File.ReadAllText(Paths.In("install.request")).Trim() != Signature)
                throw new InvalidDataException(Mod.Text("安装文件不完整或版本错误（" + current.Id + "）。", "Install files are incomplete or have the wrong version (" + current.Id + ")."));
            string[] pngSlots = new string[] { "BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal" };
            foreach (var lod in new string[] { "_LOD1", "_LOD2" })
                foreach (var slot in pngSlots)
                    if (!File.Exists(Path.Combine(folder, current.Id + lod + "_" + slot + ".png")))
                        throw new InvalidDataException(Mod.Text("缺少 " + current.Id + lod + "_" + slot + ".png。", "Missing " + current.Id + lod + "_" + slot + ".png."));
            var everything = All().ToArray();
            if (everything.Any(x => IsNamed(x, current.Id)))
                throw new InvalidOperationException(Mod.Text("检测到同名预制件 " + current.Id + "，未覆盖。请检查状态和本地资产库。", "A prefab named " + current.Id + " exists; not overwritten. Check the status and local asset database."));
            var buildings = everything.OfType<BuildingPrefab>().Where(p=>p.isBuiltin && p.components != null).ToArray();
            if (current.TemplateNames != null)
            {
                original = null;
                foreach (var tname in current.TemplateNames)
                {
                    original = buildings.Where(b => (b.asset == null || b.asset.database != AssetDatabase.user)
                        && b.name != null && string.Equals(b.name, tname, StringComparison.OrdinalIgnoreCase)).FirstOrDefault();
                    if (original != null) break;
                }
                if (original == null)
                {
                    foreach (var tname in current.TemplateNames)
                    {
                        original = everything.OfType<BuildingPrefab>().Where(b => (b.asset == null || b.asset.database != AssetDatabase.user)
                            && b.name != null && string.Equals(b.name, tname, StringComparison.OrdinalIgnoreCase)).FirstOrDefault();
                        if (original != null) break;
                    }
                }
                if (original == null)
                    throw new InvalidOperationException(Mod.Text("当前游戏没有找到原版交通车站模板（" + current.TemplateNames.Length + " 个候选）。未导入车站。", "No vanlla transport station template was found among the candidates; the station was not imported."));
            }
            else
            {
                original = buildings.Where(Suitable).Where(b=>b.asset != null && b.asset.database != AssetDatabase.user && registry.IsAvailable(b) && Rank(b)>-500)
                    .OrderByDescending(Rank).ThenBy(b=>b.name, StringComparer.Ordinal).FirstOrDefault();
                if (original == null) throw new InvalidOperationException(Mod.Text("当前游戏没有找到可用的临街公园或地标模板，未导入。", "No usable road-facing park or landmark template was found in this game; nothing was imported."));
            }
            walkway = everything.OfType<NetLanePrefab>().FirstOrDefault(l => l.isBuiltin && l.name == "Invisible Pedestrian Lane 2");
            if (walkway == null)
                walkway = everything.OfType<NetLanePrefab>().Where(l => l.isBuiltin && l.components != null &&
                    Part<PedestrianLane>(l) != null && !Part<PedestrianLane>(l).m_OnWater &&
                    !HasPart(l,"CarLane") && !HasPart(l,"ParkingLane") &&
                    l.name.IndexOf("Pedestrian",StringComparison.OrdinalIgnoreCase)>=0)
                    .OrderBy(l=>l.name.Length).ThenBy(l=>l.name,StringComparer.Ordinal).FirstOrDefault();
            if (walkway == null) throw new InvalidOperationException(Mod.Text("未找到原版人行通道，停止导入。", "No original pedestrian lane was found; import stopped."));
            Paths.Note("IMPORTING", Mod.Text("模板 " + original.name + "，步道 " + walkway.name + "；正在转换 " + current.Id + " 的模型和贴图，请留在编辑器。", "Template " + original.name + ", walkway " + walkway.name + "; converting the mesh and textures for " + current.Id + ". Stay in the editor."));
            import = RunImporter(root, folder);
        }

        // Game builds expose different overloads. Match the complete signature before starting one job.
        private Task RunImporter(string root,string folder)
        {
            ILog sink = LogManager.GetLogger("DFY.PavilionImport");
            // The importer clones the template and activates it BEFORE our Configure step. If the template still has
            // its own lot (TrainStation01: 25x14), the first BuildingData gets that lot and the road anchor is
            // computed at z=14*4=56m instead of the station's 76*4=304m. Hand the importer a template clone that
            // already carries the target lot so the very first prefab entity is built with 50x76.
            PrefabBase lotTemplate = original;
            if (original is BuildingPrefab)
            {
                try
                {
                    var adjusted = (BuildingPrefab)original.Clone(original.name);
                    adjusted.m_LotWidth = current.LotW;
                    adjusted.m_LotDepth = current.LotD;
                    lotTemplate = adjusted;
                }
                catch (Exception e)
                {
                    Paths.Note("TEMPLATE_WARN", "lot-adjusted template clone failed: " + e.Message);
                    lotTemplate = original;
                }
            }
            foreach (var method in typeof(AssetImportPanel).GetMethods(BindingFlags.Public | BindingFlags.Static)
                .Where(x=>x.Name == "ImportAssets" && typeof(Task).IsAssignableFrom(x.ReturnType))
                .OrderByDescending(x=>x.GetParameters().Length))
            {
                var args = method.GetParameters();
                if (args.Length < 5 || args[0].ParameterType != typeof(string) || args[1].ParameterType != typeof(string)) continue;
                object[] values = new object[args.Length];
                values[0] = root; values[1] = folder;
                bool template = false, world = false, logger = false, matches = true;
                for (int i = 2; i < args.Length; ++i)
                {
                    Type t = args[i].ParameterType;
                    if (t == typeof(string) && (i == 2 || args[i].Name.IndexOf("seed",StringComparison.OrdinalIgnoreCase) >= 0))
                        values[i] = null;
                    else if (t.IsEnum && Enum.IsDefined(t,"ExistingPrefab")) values[i] = Enum.Parse(t,"ExistingPrefab");
                    else if (typeof(PrefabBase).IsAssignableFrom(t) && t.IsInstanceOfType(lotTemplate)) { values[i]=lotTemplate;template=true; }
                    else if (t == typeof(Unity.Entities.World)) { values[i]=World;world=true; }
                    else if (t == typeof(ILog)) { values[i]=sink;logger=true; }
                    else if (args[i].HasDefaultValue) values[i]=args[i].DefaultValue;
                    else if (!t.IsValueType && (t.Name == "Snapshot" || t.Name.Contains("Overrides"))) values[i]=null;
                    else { matches=false;break; }
                }
                if (!matches || !template || !world || !logger) continue;
                Paths.Note("IMPORT_API",method.ToString());
                Task job = method.Invoke(null,values) as Task;
                if (job == null) throw new InvalidOperationException(Mod.Text("导入器没有返回异步任务。", "The importer returned no asynchronous task."));
                return job;
            }
            throw new NotSupportedException(Mod.Text("此版本没有可识别的 AssetImportPanel.ImportAssets 接口。未导入。", "This game build has no recognizable AssetImportPanel.ImportAssets signature; nothing was imported."));
        }

        private ObjectSubLaneInfo Line(int start,int end,float3 a,float3 d)
        {
            var curve = new Bezier4x3();
            curve.a=a; curve.b=math.lerp(a,d,1f/3f); curve.c=math.lerp(a,d,2f/3f); curve.d=d;
            var lane = new ObjectSubLaneInfo();
            lane.m_LanePrefab = walkway;
            lane.m_NodeIndex = new int2(start,end);
            lane.m_ParentMesh = new int2(-1,-1);
            lane.m_BezierCurve = curve;
            return lane;
        }

        private void PathsToDoor(BuildingPrefab target)
        {
            var paths = target.AddOrGetComponent<ObjectSubLanes>();
            if (current.IsPavilion)
            {
                paths.m_SubLanes = current.IsDragon ? DragonPaths() : PavilionPaths();
                return;
            }
            int count = BayPaths.Links.Length / 2;
            var stationLines = new ObjectSubLaneInfo[count];
            for (int i = 0; i < count; i++)
            {
                int start = BayPaths.Links[i * 2], end = BayPaths.Links[i * 2 + 1];
                stationLines[i] = Line(start, end, BayPaths.Nodes[start], BayPaths.Nodes[end]);
            }
            paths.m_SubLanes = stationLines;
        }
        private static void SameComponentGuard(BuildingPrefab own,BuildingPrefab donor)
        {
            if (ReferenceEquals(own,donor) || ReferenceEquals(own.components,donor.components) ||
                own.components.Any(a=>a!=null && donor.components.Any(b=>ReferenceEquals(a,b))))
                throw new InvalidOperationException(Mod.Text("模板没有独立复制，禁止修改。", "The template was not copied independently; modifications are refused."));
        }
        private void Configure(BuildingPrefab p)
        {
            if (!current.IsPavilion) { ConfigureStation(p); return; }
            SameComponentGuard(p,original);
            Paths.Note("CONFIGURING",p.name + " / " + p.asset.subPath);
            foreach (var c in p.components.Where(c => c != null).ToArray())
            {
                switch(c.GetType().Name)
                {
                    case "ObjectSubObjects": case "ObjectSubLanes": case "ObjectSubAreas": case "ObjectSubNets":
                    case "EffectSource": case "BuildingTerraformOverride": case "ObsoleteIdentifiers":
                    case "ActivityLocation": case "SpawnableObject": case "Unlockable":
                        p.Remove(c.GetType());break;
                }
            }
            p.m_LotWidth = current.LotW; p.m_LotDepth = current.LotD;
            p.m_AccessType = BuildingAccessType.Front;
            var ui = Part<UIObject>(p);
            if (ui == null || ui.m_Group == null)
                throw new InvalidOperationException(Mod.Text("游戏未复制必要的建筑组件。", "The game did not copy the required building components."));
            ui.m_IsDebugObject=false;ui.m_Priority=current.IsDragon ? 246 : 245;
            if (current.IsPavilion)
            {
                var price = Part<PlaceableObject>(p);
                var service = Part<ServiceConsumption>(p);
                var park = Part<Park>(p);
                var attraction = Part<Attraction>(p);
                var rest = Part<LeisureProvider>(p);
                if (price == null || park == null || service == null || attraction == null || rest == null)
                    throw new InvalidOperationException(Mod.Text("游戏未复制必要的旅游地标组件。", "The game did not copy the required tourism landmark components."));
                if (current.IsDragon)
                {
                    price.m_ConstructionCost=1200000;price.m_XPReward=1500;
                    service.m_Upkeep=55000;park.m_MaintenancePool=4500;
                    park.m_AllowHomeless=false;
                    attraction.m_Attractiveness=120;
                    rest.m_Efficiency=45;
                }
                else
                {
                    price.m_ConstructionCost=800000;price.m_XPReward=1000;
                    service.m_Upkeep=40000;park.m_MaintenancePool=3000;
                    park.m_AllowHomeless=false;
                    attraction.m_Attractiveness=75;
                    rest.m_Efficiency=30;
                }
                // Some game revisions list leisure types differently. Retain the original type if missing.
                var leisureType=rest.GetType().GetField("m_LeisureType");
                if (leisureType != null && leisureType.FieldType.IsEnum && Enum.IsDefined(leisureType.FieldType,"CityIndoors"))
                    leisureType.SetValue(rest,Enum.Parse(leisureType.FieldType,"CityIndoors"));
                p.AddOrGetComponent<UniqueObject>();
                var coverage=Part<ServiceCoverage>(p);
                if(coverage!=null)
                {
                    if (current.IsDragon) { coverage.m_Range=6500;coverage.m_Capacity=8000;coverage.m_Magnitude=22; }
                    else { coverage.m_Range=5000;coverage.m_Capacity=5000;coverage.m_Magnitude=16; }
                }
            }
            PathsToDoor(p);
            AttachProps(p,false);
            ui.m_Icon = AddIcon(p);
            for (int i = 0; i < current.Locales.Length; i++)
                AddLocale(p, current.Locales[i], current.Titles[i], current.Descs[i]);
            registry.UpdatePrefab(p);
            p.asset.MarkDirty();p.asset.Save(force:true);
            Paths.Note("SAVED", Mod.Text("已调用游戏保存 " + current.Id + "，等待检查建筑注册状态。", "Game save requested for " + current.Id + "; waiting to verify building registration."));
            readback = true;
        }

        private string AddIcon(BuildingPrefab p)
        {
            var path = AssetDataPath.Create(p.asset.subPath,current.Id+"_Icon_020.png",true);
            byte[] bytes=File.ReadAllBytes(icon);
            using (var image=AssetDatabase.user.AddAsset<ImageAsset>(path))
            {
                using (var stream=image.GetWriteStream()) stream.Write(bytes,0,bytes.Length);
                return Colossal.UI.UIExtensions.ToGlobalUri(image);
            }
        }

        private static void AddLocale(BuildingPrefab p,string id,string title,string desc)
        {
            var manager=GameManager.instance.localizationManager;
            var rows = new Dictionary<string,string>();
            rows.Add("Assets.NAME[" + p.name + "]",title);
            rows.Add("Assets.DESCRIPTION[" + p.name + "]",desc);
            string lang=manager.GetLocalizedName(id);
            var locale=AssetDatabase.user.AddAsset<LocaleAsset>(AssetDataPath.Create(p.asset.subPath,p.asset.name+"_"+id));
            locale.SetData(new LocaleData(id,rows,new Dictionary<string,int>()),manager.LocaleIdToSystemLanguage(id),lang);
            locale.Save();
        }

        private void Verify()
        {
            if (++verifyFrames < 12) return;
            string doneId = current.Id;
            BuildingPrefab p=FindBuilding(current.Id);
            Unity.Entities.Entity entity;
            if(p==null || !registry.TryGetEntity(p,out entity) || !EntityManager.Exists(entity))
            {
                if(verifyFrames < 360)return;
                throw new InvalidOperationException(Mod.Text("已保存 " + doneId + "，但当前编辑器没有注册建筑实体。", "Saved " + doneId + ", but the editor registered no building entity."));
            }
            var ui=Part<UIObject>(p);
            bool ok = p.m_LotWidth==current.LotW && p.m_LotDepth==current.LotD
                && ui != null && ui.m_Group != null && !string.IsNullOrEmpty(ui.m_Icon);
            if (current.IsPavilion)
            {
                var lanes=Part<ObjectSubLanes>(p);
                int expectedAttr = current.IsDragon ? 120 : 75;
                ok = ok && lanes!=null && lanes.m_SubLanes!=null && lanes.m_SubLanes.Length==current.Lanes
                    && Part<Attraction>(p)!=null && Part<Attraction>(p).m_Attractiveness==expectedAttr && Part<UniqueObject>(p)!=null;
            }
            else
            {
                var sn=Part<ObjectSubNets>(p); var so=Part<ObjectSubObjects>(p); var sa=Part<ObjectSubAreas>(p);
                ok = ok && sn!=null && sn.m_SubNets!=null && sn.m_SubNets.Length==TrackEdges+current.Lanes
                    && so!=null && so.m_SubObjects!=null && so.m_SubObjects.Length>0
                    && sa!=null && sa.m_SubAreas!=null && sa.m_SubAreas.Length>0;
            }
            if(!ok)
                throw new InvalidOperationException(Mod.Text("保存后检查未通过（" + doneId + "），请查看导入日志。", "The post-save check failed (" + doneId + "); see the import log."));
            receipts[targetIndex] = doneId + Environment.NewLine + p.asset.subPath + Environment.NewLine +
                "Game.dll MVID " + typeof(BuildingPrefab).Assembly.ManifestModule.ModuleVersionId +
                Environment.NewLine + "Menu " + ui.m_Group.name + Environment.NewLine + "Template " + (original != null ? original.name : "(existing user asset)");
            targetIndex++;
            verifyFrames = 0; searchFrames = 0;
            if (targetIndex < targets.Length)
            {
                current = null; import = null; readback = false;
                Paths.Note("NEXT_BUILD", Mod.Text("已保存 " + doneId + "，继续生成下一座建筑。", "Saved " + doneId + "; building the next one."));
                return;
            }
            string receipt = "";
            foreach (var line in receipts) receipt += line + Environment.NewLine + Environment.NewLine;
            File.WriteAllText(Paths.In("built.ok"),receipt,System.Text.Encoding.UTF8);
            finished=true;
            Paths.Note("BUILT", Mod.Text("游戏已保存并注册两座本地建筑。必须完全退出并重新启动游戏后再放置：当前会话仍缓存导入时的模板地块/子网，直接放置会被判为不临路。重启后在新的测试城市核对前门朝向、游客和存档重载。", "The game saved and registered both local buildings. Fully exit and restart the game BEFORE placing: this session still caches the template lot/sub-nets from import time, so placing now reports no road access. After restart test front orientation, visitors and save reload in a new city."));
            current = null;
        }
    }
}
