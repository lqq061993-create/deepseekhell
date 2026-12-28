// Blue Whale Pavilion. Builds one native user asset in the Cities: Skylines II editor.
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

[assembly: AssemblyVersion("0.2.0.0")]
namespace Dafeiyu.Pavilion
{
    public sealed class PavilionMod : IMod
    {
        public void OnLoad(UpdateSystem updates)
        {
            if (Paths.Pending) Paths.Note("WAIT_EDITOR", "请进入空白编辑器，安装期间不要切换地图。");
            else if (File.Exists(Paths.In("built.ok")) && !File.Exists(Paths.In("placed.ok")))
                Paths.Note("WAIT_CITY","已生成本地资产，等待进入测试城市复核。");
            else return;
            updates.UpdateAt<PavilionSystem>(SystemUpdatePhase.MainLoop);
        }
        public void OnDispose() { }
    }

    internal static class Paths
    {
        internal const string Id = "DFY_BlueWhalePavilion";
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
        private const string Signature = "DFY.BlueWhalePavilion.0.2";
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
                    if (import != null || readback) throw new InvalidOperationException("编辑器已关闭，停止设置。重新打开前请查看状态。");
                    return;
                }
                if (++idleFrames < 150) return;
                if (registry == null) registry = World.GetOrCreateSystemManaged<PrefabSystem>();
                if (readback) { Verify(); return; }
                if (import == null)
                {
                    if (!Paths.Pending) { finished = true; return; }
                    Begin();
                    return;
                }
                if (!import.IsCompleted) return;
                if (import.IsCanceled) throw new OperationCanceledException("导入已取消。");
                if (import.IsFaulted) throw import.Exception.GetBaseException();
                var result = import.GetType().GetProperty("Result");
                if (result != null && result.GetValue(import, null) == null)
                    throw new InvalidOperationException("游戏导入器未返回结果，请查看 AssetPipeline.log 和 Editor.log。");
                var candidate = FindBuilding();
                if (candidate == null && ++searchFrames < 360) return;
                if (candidate == null) throw new InvalidOperationException("未找到导入后的建筑。请查看 AssetPipeline.log 和 Editor.log。");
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
            if (now > stopTime) { Paths.Note("CHECK_ENDED","本次路网检查结束，重启游戏可再次检测。"); finished=true;return; }
            BuildingPrefab p=FindBuilding();
            Entity type;
            if(p == null || !registry.TryGetEntity(p,out type) || !EntityManager.Exists(type))
                throw new InvalidOperationException("本次启动未找到已注册的蓝鲸幻想馆。请检查资产加载日志。");
            if(!announced)
            {
                var ui=Part<UIObject>(p);
                if(p.m_LotWidth!=8 || p.m_LotDepth!=8 || ui==null || ui.m_Group==null || Part<UniqueObject>(p)==null ||
                    Part<Attraction>(p)==null || Part<Attraction>(p).m_Attractiveness!=75 || Part<ObjectSubLanes>(p)==null ||
                    Part<ObjectSubLanes>(p).m_SubLanes.Length!=4)
                    throw new InvalidOperationException("重启后地块、道路或旅游组件未完整保留。");
                Paths.Note("RELOADED","已在城市回读地标组件，菜单组 " + ui.m_Group.name + "。请沿道路手动放置。");
                announced=true;
            }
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
                            Paths.Note("NO_ROAD","检测到建筑，等待接入道路。请核对临街方向。");
                            return;
                        }
                        File.WriteAllText(Paths.In("placed.ok"),Paths.Id+" / "+DateTime.UtcNow.ToString("o"));
                        Paths.Note("PLACED","已读到实际建筑和道路连接。游客到访与存档重载请另行核对。");
                        finished=true;
                        return;
                    }
                }
            }
        }

        // Only read the registry. All changes are applied to our own newly imported user prefab.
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

        private static bool IsNamed(PrefabBase p)
        {
            return string.Equals(p.name, Paths.Id, StringComparison.OrdinalIgnoreCase);
        }

        private BuildingPrefab FindBuilding()
        {
            var found = All().OfType<BuildingPrefab>().Where(IsNamed).ToArray();
            if (found.Length > 1) throw new InvalidOperationException("有多个同名建筑，不会写入。");
            if (found.Length == 0) return null;
            var p = found[0];
            if (p.asset == null || p.asset.database != AssetDatabase.user || ReferenceEquals(p,original))
                throw new InvalidOperationException("目标不属于用户本地资产，已停止。");
            if (p.m_Meshes == null || p.m_Meshes.Length == 0 || p.m_Meshes[0].m_Mesh == null)
                throw new InvalidOperationException("导入结果没有主网格。");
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
            if (!p.builtin || p.components == null || p.m_AccessType != BuildingAccessType.Front) return false;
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
            if (key.Contains("bronzestatue")) rank += 180;
            if (key.Contains("hedgepark")) rank += 100;
            if (Part<UniqueObject>(p) != null) rank += 65;
            if (key.Contains("beach") || key.Contains("pier") || key.Contains("harbor")) rank -= 1000;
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
                    if (lane == null || !lane.builtin) continue;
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
            string root = Paths.In("Art"), folder = Path.Combine(root,Paths.Id);
            icon = Paths.In(Paths.Id + "_Icon.png");
            if (!File.Exists(icon) || !Directory.Exists(folder) || Directory.GetFiles(folder,"*.fbx").Length != 3 ||
                Directory.GetFiles(folder,"*.png").Length != 5 || File.ReadAllText(Paths.In("install.request")).Trim() != Signature)
                throw new InvalidDataException("安装文件不完整或版本错误。");
            var everything = All().ToArray();
            if (everything.Any(IsNamed))
                throw new InvalidOperationException("检测到同名预制件，未覆盖。请检查状态和本地资产库。");
            var buildings = everything.OfType<BuildingPrefab>().Where(p=>p.builtin && p.components != null).ToArray();
            original = buildings.Where(Suitable).Where(b=>registry.IsAvailable(b) && Rank(b)>-500)
                .OrderByDescending(Rank).ThenBy(b=>b.name, StringComparer.Ordinal).FirstOrDefault();
            if (original == null) throw new InvalidOperationException("当前游戏没有找到可用的临街公园或地标模板，未导入。");
            walkway = Walkway(buildings);
            if (walkway == null)
                walkway = everything.OfType<NetLanePrefab>().Where(l => l.builtin && l.components != null &&
                    Part<PedestrianLane>(l) != null && !Part<PedestrianLane>(l).m_OnWater &&
                    !HasPart(l,"CarLane") && !HasPart(l,"ParkingLane") &&
                    l.name.IndexOf("Pedestrian",StringComparison.OrdinalIgnoreCase)>=0)
                    .OrderBy(l=>l.name.Length).ThenBy(l=>l.name,StringComparer.Ordinal).FirstOrDefault();
            if (walkway == null) throw new InvalidOperationException("未找到原版人行通道，停止导入。");
            Paths.Note("IMPORTING","模板 " + original.name + "，步道 " + walkway.name + "。正在转换模型和贴图，请留在编辑器。");
            import = RunImporter(root, folder);
        }

        // Game builds expose different overloads. Match the complete signature before starting one job.
        private Task RunImporter(string root,string folder)
        {
            ILog sink = LogManager.GetLogger("DFY.PavilionImport");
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
                    else if (typeof(PrefabBase).IsAssignableFrom(t) && t.IsInstanceOfType(original)) { values[i]=original;template=true; }
                    else if (t == typeof(Unity.Entities.World)) { values[i]=World;world=true; }
                    else if (t == typeof(ILog)) { values[i]=sink;logger=true; }
                    else if (args[i].HasDefaultValue) values[i]=args[i].DefaultValue;
                    else if (!t.IsValueType && (t.Name == "Snapshot" || t.Name.Contains("Overrides"))) values[i]=null;
                    else { matches=false;break; }
                }
                if (!matches || !template || !world || !logger) continue;
                Paths.Note("IMPORT_API",method.ToString());
                Task job = method.Invoke(null,values) as Task;
                if (job == null) throw new InvalidOperationException("导入器没有返回异步任务。");
                return job;
            }
            throw new NotSupportedException("此版本没有可识别的 AssetImportPanel.ImportAssets 接口。未导入。");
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
            // +Z is the lot front. T-junction stays in front of the facade, behind the pools.
            float3 entry = new float3(0f,0f,32f);
            float3 cross = new float3(0f,.08f,12.7f);
            float3 door = new float3(0f,.08f,9.20f);
            var paths = target.AddOrGetComponent<ObjectSubLanes>();
            paths.m_SubLanes = new ObjectSubLaneInfo[]
            {
                Line(0,1,entry,cross), Line(1,2,cross,door),
                Line(1,3,cross,new float3(-15f,.08f,12.7f)),
                Line(1,4,cross,new float3(15f,.08f,12.7f))
            };
        }
        private static void SameComponentGuard(BuildingPrefab own,BuildingPrefab donor)
        {
            if (ReferenceEquals(own,donor) || ReferenceEquals(own.components,donor.components) ||
                own.components.Any(a=>a!=null && donor.components.Any(b=>ReferenceEquals(a,b))))
                throw new InvalidOperationException("模板没有独立复制，禁止修改。");
        }
        private void Configure(BuildingPrefab p)
        {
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
            p.m_LotWidth = 8; p.m_LotDepth = 8;
            p.m_AccessType = BuildingAccessType.Front;
            var ui = Part<UIObject>(p);
            var price = Part<PlaceableObject>(p);
            var service = Part<ServiceConsumption>(p);
            var park = Part<Park>(p);
            var attraction = Part<Attraction>(p);
            var rest = Part<LeisureProvider>(p);
            if (ui == null || ui.m_Group == null || price == null || park == null || service == null || attraction == null || rest == null)
                throw new InvalidOperationException("游戏未复制必要的旅游地标组件。");
            ui.m_IsDebugObject=false;ui.m_Priority=245;
            price.m_ConstructionCost=800000;price.m_XPReward=1000;
            service.m_Upkeep=40000;park.m_MaintenancePool=3000;
            park.m_AllowHomeless=false;
            attraction.m_Attractiveness=75;
            rest.m_Efficiency=30;
            // Some game revisions list leisure types differently. Retain the original type if missing.
            var leisureType=rest.GetType().GetField("m_LeisureType");
            if (leisureType != null && leisureType.FieldType.IsEnum && Enum.IsDefined(leisureType.FieldType,"CityIndoors"))
                leisureType.SetValue(rest,Enum.Parse(leisureType.FieldType,"CityIndoors"));
            p.AddOrGetComponent<UniqueObject>();
            var coverage=Part<ServiceCoverage>(p);
            if(coverage!=null){coverage.m_Range=5000;coverage.m_Capacity=5000;coverage.m_Magnitude=16;}
            PathsToDoor(p);
            ui.m_Icon = AddIcon(p);
            Dictionary<string,string> titles = new Dictionary<string,string>();
            titles.Add("zh-HANS","大肥鱼 · 蓝鲸幻想馆");
            titles.Add("zh-HANT","大肥魚 · 藍鯨幻想館");
            titles.Add("en-US","Dafeiyu · Blue Whale Pavilion");
            foreach (var pair in titles)
            {
                string desc = pair.Key == "zh-HANS"
                    ? "从双鲸尾水庭走入海洋展馆。32 米高的大肥鱼俯瞰广场，为城市吸引游客，提供室内休闲。每座城市限建一座。"
                    : pair.Key == "zh-HANT" ? "從雙鯨尾水庭走入海洋展館。32 公尺高的大肥魚俯瞰廣場，為城市吸引遊客，提供室內休閒。每座城市限建一座。"
                    : "A 32 m sculpture of Dafeiyu welcomes visitors to the marine pavilion and its twin whale-tail pools. One per city.";
                AddLocale(p,pair.Key,pair.Value,desc);
            }
            registry.UpdatePrefab(p);
            p.asset.MarkDirty();p.asset.Save(force:true);
            Paths.Note("SAVED","已调用游戏保存，等待检查建筑注册状态。");
            readback = true;
        }

        private string AddIcon(BuildingPrefab p)
        {
            var path = AssetDataPath.Create(p.asset.subPath,Paths.Id+"_Icon_020.png",true);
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
            BuildingPrefab p=FindBuilding();
            Unity.Entities.Entity entity;
            if(p==null || !registry.TryGetEntity(p,out entity) || !EntityManager.Exists(entity))
            {
                if(verifyFrames < 360)return;
                throw new InvalidOperationException("已保存，但当前编辑器没有注册建筑实体。");
            }
            var ui=Part<UIObject>(p);
            if(p.m_LotWidth!=8 || p.m_LotDepth!=8 || Part<Attraction>(p).m_Attractiveness!=75 ||
                Part<ObjectSubLanes>(p).m_SubLanes.Length!=4 || Part<UniqueObject>(p)==null ||
                ui == null || ui.m_Group==null || string.IsNullOrEmpty(ui.m_Icon))
                throw new InvalidOperationException("保存后检查未通过，请查看导入日志。");
            string receipt = Paths.Id + Environment.NewLine + p.asset.subPath + Environment.NewLine +
                "Game.dll MVID " + typeof(BuildingPrefab).Assembly.ManifestModule.ModuleVersionId +
                Environment.NewLine + "Menu " + ui.m_Group.name + Environment.NewLine + "Template " + original.name;
            File.WriteAllText(Paths.In("built.ok"),receipt,System.Text.Encoding.UTF8);
            finished=true;
            Paths.Note("BUILT","游戏已保存并注册建筑。菜单组 " + ui.m_Group.name +
                "。请退出游戏再启动，在新城市测试前门朝向、游客和存档重载。");
        }
    }
}
