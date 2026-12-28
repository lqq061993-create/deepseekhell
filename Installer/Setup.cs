// Windows launcher. Requires only the inbox .NET Framework C# compiler and the user's game files.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows.Forms;
using Microsoft.Win32;

internal static class Setup
{
    const string Name = "DFY.PavilionSetup";
    const string ID = "BlueWhalePavilionPark";
    const string BayID = "WhaleBayCity";
    const string Marker = "DFY.BlueWhale.0.2";
    static readonly string Root = Directory.GetCurrentDirectory();
    static readonly string Profile = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
        "AppData", "LocalLow", "Colossal Order", "Cities Skylines II");
    static readonly string Data = Path.Combine(Profile, "ModsData", Name);
    static readonly string Mods = Path.Combine(Profile, "Mods", Name);
    static readonly string Dll = Path.Combine(Mods,Name+".dll");
    static readonly string Receipt = Path.Combine(Data,"built.ok");
    static readonly string Status = Path.Combine(Data,"status.txt");
    static readonly string Request = Path.Combine(Data,"install.request");

    [STAThread]
    public static int Main(string[] args)
    {
        try
        {
            Console.OutputEncoding = new UTF8Encoding(false);
            string command=args.Length==0 ? "install" : args[0];
            Console.WriteLine("大肥鱼 · 蓝鲸幻想馆    |    本地资产生成器 0.2.0");
            if (command == "status") { ShowStatus(); return 0; }
            if (command == "remove") { CloseCheck(); RemoveHelper(); return 0; }
            if (command != "check" && command != "install") throw new ArgumentException("未知操作。");
            CheckPackage();
            if (command=="install")
            {
                CloseCheck();
                if (File.Exists(Receipt)) { ShowStatus(); return 0; }
                if (File.Exists(Dll) && File.Exists(Request) && File.ReadAllText(Request).Trim()==Marker) { ShowStatus(); return 0; }
                if (Directory.Exists(Mods) || (Directory.Exists(Data) && !CanRestore()))
                    throw new IOException("已存在生成器文件。未覆盖。请运行 2-Status.cmd 查看进度。");
                if (!Directory.Exists(Profile)) throw new DirectoryNotFoundException("请先正常启动一次《都市：天际线 II》，再退出并安装。");
            }
            string managed = Locate();
            Console.WriteLine("引用本机游戏文件  " + managed);
            string scratch=Path.Combine(Path.GetTempPath(), "DFY-"+Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(scratch);
            string compiled=Path.Combine(scratch,Name+".dll");
            try
            {
                Compile(FindCompiler(), managed, compiled);
                if (command=="check") { Console.WriteLine("本机编译检查通过，未安装。"); return 0; }
                if (Directory.Exists(Data))
                {
                    if(!CanRestore() || Directory.Exists(Mods))throw new IOException("目标目录已更改，已停止。");
                    Directory.CreateDirectory(Mods);
                    File.Copy(compiled,Dll,false);
                    File.WriteAllText(Path.Combine(Data,"helper.sha256"),Hash(compiled));
                    File.WriteAllText(Status,"[STAGED] 已恢复生成器。请进入空白编辑器。",Encoding.UTF8);
                }
                else Stage(compiled);
            }
            finally
            {
                if(File.Exists(compiled)) File.Delete(compiled);
                if(Directory.GetFileSystemEntries(scratch).Length==0) Directory.Delete(scratch);
            }
            Console.WriteLine();
            Console.WriteLine("已安装生成器。接下来请启动游戏，用启用本地模组的模式进入一次空白编辑器。");
            Console.WriteLine("无需打开导入器或载入存档。保持编辑器打开，双击 2-Status.cmd 检查进度。");
            Console.WriteLine("看到 [BUILT] 后退出游戏，重新启动，再打开一座测试城市。");
            Console.WriteLine("退出后可运行 3-RemoveHelper.cmd 移除生成器，保留建筑和日志。");
            return 0;
        }
        catch (Exception e) { Console.WriteLine("操作未完成  "+e.Message);return 1; }
    }
    private static bool CanRestore()
    {
        if(File.Exists(Receipt) || !File.Exists(Request) || File.ReadAllText(Request).Trim()!=Marker ||
            !File.Exists(Path.Combine(Data,"helper.sha256")))return false;
        foreach(string row in File.ReadAllLines(Path.Combine(Root,"payload.sha256")))
        {
            string sub=row.Substring(66);
            if(sub.StartsWith("Source/"))continue;
            string dest=Path.Combine(Data,sub.StartsWith("Menu/")?Path.GetFileName(sub):sub);
            if(!File.Exists(dest) || Hash(dest)!=row.Substring(0,64))return false;
        }
        return true;
    }

    private static void CloseCheck()
    {
        if(Process.GetProcessesByName("Cities2").Length>0)
            throw new InvalidOperationException("请先正常保存并退出游戏。此工具不会关闭游戏进程。");
    }
    private static string Hash(string file)
    {
        using(var sha=SHA256.Create())
        using(var input=File.OpenRead(file))
            return BitConverter.ToString(sha.ComputeHash(input)).Replace("-","").ToLowerInvariant();
    }
    private static void CheckPackage()
    {
        var checkedFiles=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach(string line in File.ReadAllLines(Path.Combine(Root,"payload.sha256")))
        {
            if(string.IsNullOrWhiteSpace(line))continue;
            if(line.Length<67 || line.Substring(64,2)!="  ") throw new InvalidDataException("校验清单格式错误。");
            string part=line.Substring(66).Replace('/','\\');
            if(Path.IsPathRooted(part) || part.Contains("..") || part.Contains(":") || !checkedFiles.Add(part))
                throw new InvalidDataException("校验清单路径错误。");
            string path=Path.Combine(Root,part);
            if(!File.Exists(path) || Hash(path)!=line.Substring(0,64))
                throw new InvalidDataException("文件缺失或已变化，请重新完整解压。 "+part);
        }
        foreach(string id in new[]{ID,BayID})
        {
            string prefix="Art\\"+id+"\\"+id;
            foreach(string suffix in new[]{".fbx","_LOD1.fbx","_LOD2.fbx","_BaseColor.png","_MaskMap.png","_Emissive.png","_Normal.png","_ControlMask.png"})
                if(!checkedFiles.Contains(prefix+suffix))throw new InvalidDataException("缺少 "+id+" "+suffix);
            foreach(string lod in new[]{"_LOD1","_LOD2"})
                foreach(string suffix in new[]{"_BaseColor.png","_MaskMap.png","_Emissive.png","_Normal.png","_ControlMask.png"})
                    if(!checkedFiles.Contains(prefix+lod+suffix))throw new InvalidDataException("缺少 "+id+" "+lod+suffix);
            if(!checkedFiles.Contains("Menu\\"+id+"_Icon.png"))throw new InvalidDataException("缺少 "+id+" 图标。");
        }
        if(checkedFiles.Count!=42 || !checkedFiles.Contains("source\\Mod.cs") || !checkedFiles.Contains("source\\BayPaths.cs")
            || !checkedFiles.Contains("source\\StationData.cs") || !checkedFiles.Contains("source\\StationSet.cs"))
            throw new InvalidDataException("校验清单不完整。");
        Console.WriteLine("文件校验通过。两套三档网格、五张材质、菜单图标和生成器源码均已就绪。");
    }
    private static IEnumerable<string> GameFolders()
    {
        string explicitPath=Environment.GetEnvironmentVariable("CS2_GAME_DIR");
        if(!String.IsNullOrEmpty(explicitPath)) yield return explicitPath;
        var steam=new List<string>{
            (string)Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam","SteamPath",null),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),"Steam")};
        foreach(var dir in steam.ToArray())
        {
            if(String.IsNullOrEmpty(dir))continue;
            string cfg=Path.Combine(dir,"steamapps","libraryfolders.vdf");
            if(!File.Exists(cfg))continue;
            foreach(string row in File.ReadAllLines(cfg))
            {
                Match match=Regex.Match(row,"\\\"path\\\"\\s+\\\"([^\\\"]+)\\\"");
                if(match.Success)steam.Add(match.Groups[1].Value.Replace(@"\\",@"\"));
            }
        }
        foreach(var dir in steam.Where(x=>!String.IsNullOrEmpty(x)).Distinct())
            yield return Path.Combine(dir,"steamapps","common","Cities Skylines II");
    }

    private static string Locate()
    {
        foreach(var dir in GameFolders())
        {
            string managed=Path.Combine(dir,"Cities2_Data","Managed");
            if(File.Exists(Path.Combine(dir,"Cities2.exe")) && File.Exists(Path.Combine(managed,"Game.dll")))return managed;
        }
        using(var choose=new OpenFileDialog())
        {
            choose.Title="请选择本机《都市：天际线 II》的 Cities2.exe";
            choose.Filter="Cities2.exe|Cities2.exe";choose.CheckFileExists=true;
            if(choose.ShowDialog()!=DialogResult.OK)throw new OperationCanceledException("已取消选择。");
            string managed=Path.Combine(Path.GetDirectoryName(choose.FileName),"Cities2_Data","Managed");
            if(!File.Exists(Path.Combine(managed,"Game.dll")))throw new FileNotFoundException("所选目录缺少 Cities2_Data\\Managed\\Game.dll。");
            return managed;
        }
    }
    private static string FindCompiler()
    {
        string framework=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows),"Microsoft.NET");
        foreach(string kind in new[]{"Framework64","Framework"})
        {
            string file=Path.Combine(framework,kind,"v4.0.30319","csc.exe");
            if(File.Exists(file))return file;
        }
        throw new FileNotFoundException("需要 Windows 的 .NET Framework 4.x 编译器。");
    }
    private static string Quote(string p){return "\"" + p + "\"";}
    private static void Compile(string compiler,string managed,string target)
    {
        string options="/nologo /noconfig /nostdlib+ /target:library /optimize+ /platform:anycpu /codepage:65001 /out:"+Quote(target);
        var references=new[] { "mscorlib","System","System.Core","netstandard","Game","Colossal.Core","Colossal.IO.AssetDatabase",
          "Colossal.Logging","Colossal.Localization","Colossal.Mathematics","Colossal.UI","Colossal.PSI.Common","Colossal.AssetPipeline",
          "Colossal.Collections","Unity.Collections","Unity.Entities","Unity.Mathematics","Unity.Burst","UnityEngine","UnityEngine.CoreModule",
          "UnityEngine.ImageConversionModule","UnityEngine.IMGUIModule","UnityEngine.UIElementsModule","UnityEngine.UnityWebRequestModule",
          "UnityEngine.TextRenderingModule","Unity.Jobs","System.Runtime","System.ValueTuple","System.Collections","System.Memory","System.Threading.Tasks" };
        string[] required={"Game","mscorlib","System","System.Core","netstandard","Colossal.IO.AssetDatabase","Colossal.Mathematics","Unity.Entities","UnityEngine.CoreModule","Unity.Mathematics"};
        foreach(string item in references)
        {
            string dll=Path.Combine(managed,item+".dll");
            if(File.Exists(dll))options+=" /r:"+Quote(dll);
            else if(required.Contains(item))throw new FileNotFoundException("游戏文件缺失  "+item+".dll");
        }
        string rsp=Path.Combine(Path.GetDirectoryName(target),"refs.rsp");
        options=options.Replace("/noconfig ","").Replace(" /r:",Environment.NewLine+"/r:");
        string sourceList=options+Environment.NewLine;
        foreach(string file in Directory.GetFiles(Path.Combine(Root,"source"),"*.cs"))
            sourceList+=Quote(file)+Environment.NewLine;
        File.WriteAllText(rsp,sourceList,new UTF8Encoding(true));
        try
        {
            string compilerArgs="/noconfig @"+Quote(rsp);
            // Prefer the locally installed SDK when present. No online package restoration.
            string dotnet=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),"dotnet");
            string sdk=Path.Combine(dotnet,"sdk"),host=Path.Combine(dotnet,"dotnet.exe");
            Version selected=new Version(5,0);
            string roslyn=null;
            if(File.Exists(host) && Directory.Exists(sdk))
            {
                foreach(string path in Directory.GetDirectories(sdk))
                {
                    Version v;
                    string candidate=Path.Combine(path,"Roslyn","bincore","csc.dll");
                    if(Version.TryParse(Path.GetFileName(path),out v) && v>selected && File.Exists(candidate))
                    { selected=v;roslyn=candidate; }
                }
            }
            if(roslyn!=null)
            {
                compiler=host;
                compilerArgs="exec "+Quote(roslyn)+" "+compilerArgs;
                Console.WriteLine("本机 SDK  "+selected);
            }
            var info=new ProcessStartInfo(compiler,compilerArgs);
            info.UseShellExecute=false;
            info.EnvironmentVariables["DOTNET_CLI_TELEMETRY_OPTOUT"]="1";
            using(var child=Process.Start(info))
            {
                child.WaitForExit();
                if(child.ExitCode!=0 || !File.Exists(target))
                    throw new InvalidOperationException("未通过本机 Game.dll 编译检查，未部署。请保留上方 CS 错误编号。");
            }
            Console.WriteLine("本机编译完成  "+System.Reflection.AssemblyName.GetAssemblyName(target).FullName);
        }
        finally { if(File.Exists(rsp))File.Delete(rsp); }
    }

    private static void Stage(string compiled)
    {
        string dataDir=Path.Combine(Profile,"ModsData"),modsDir=Path.Combine(Profile,"Mods");
        Directory.CreateDirectory(dataDir);Directory.CreateDirectory(modsDir);
        string tmp=Path.Combine(dataDir,".DFY-staging-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(Path.Combine(tmp,"Art"));
        foreach(string id in new[]{ID,BayID}) Directory.CreateDirectory(Path.Combine(tmp,"Art",id));
        try
        {
            foreach(string row in File.ReadAllLines(Path.Combine(Root,"payload.sha256")))
            {
                string sub=row.Substring(66);
                if(sub.StartsWith("Art/"))
                    File.Copy(Path.Combine(Root,sub),Path.Combine(tmp,sub.Replace('/','\\')));
                else if(sub.StartsWith("Menu/"))
                    File.Copy(Path.Combine(Root,sub),Path.Combine(tmp,Path.GetFileName(sub)));
            }
            File.WriteAllText(Path.Combine(tmp,"install.request"),Marker);
            File.WriteAllText(Path.Combine(tmp,"helper.sha256"),Hash(compiled));
            File.WriteAllText(Path.Combine(tmp,"status.txt"),"[STAGED] 生成器已部署，等待启动游戏并进入编辑器。",Encoding.UTF8);
            if(Directory.Exists(Mods)||Directory.Exists(Data))throw new IOException("目标目录已存在，未覆盖。");
            Directory.Move(tmp,Data);
            Directory.CreateDirectory(Mods);
            File.Copy(compiled,Dll,false);
        }
        catch
        {
            if(Directory.Exists(tmp))Directory.Delete(tmp,true);
            throw;
        }
    }
    private static void ShowStatus()
    {
        Console.WriteLine(File.Exists(Status) ? File.ReadAllText(Status,Encoding.UTF8) : "未找到本机生成记录。");
        if(File.Exists(Receipt))Console.WriteLine(File.ReadAllText(Receipt,Encoding.UTF8));
        Console.WriteLine(Data);
        if(!File.Exists(Dll))Console.WriteLine("当前未安装生成器 DLL。");
        if(File.Exists(Status) && File.ReadAllText(Status).Contains("[FAILED]"))
            Console.WriteLine("请保留 progress.txt，另查看游戏 Logs 文件夹的 AssetPipeline.log 和 Editor.log。");
    }
    private static void RemoveHelper()
    {
        if(!File.Exists(Dll)){Console.WriteLine("没有需要移除的生成器。");return;}
        if(!File.Exists(Request) || File.ReadAllText(Request).Trim()!=Marker || Hash(Dll)!=File.ReadAllText(Path.Combine(Data,"helper.sha256")).Trim())
            throw new InvalidOperationException("文件身份不符，保留原文件。");
        File.Delete(Dll);
        if(Directory.GetFileSystemEntries(Mods).Length==0) Directory.Delete(Mods);
        Console.WriteLine("仅已移除本工具安装的 DLL。游戏资产、安装材料、日志与存档均已保留。");
    }
}
