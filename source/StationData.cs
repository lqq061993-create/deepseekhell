// Generated from Network/tracks.csv by the local build data pass; do not hand-edit.
using Unity.Mathematics;

namespace Dafeiyu.Pavilion
{
    internal sealed class StationNetInfo
    {
        internal string Mode;
        internal bool NorthSouth;
        internal float3 A;
        internal float3 D;
    }
    internal sealed class StationPlatformInfo
    {
        internal string Mode;
        internal bool NorthSouth;
        internal float Center;
        internal float[] Tracks;
        internal float TrackY;
        internal float Along0;
        internal float Along1;
    }
    internal static class StationData
    {
        internal static readonly StationNetInfo[] Nets = new StationNetInfo[]
        {
            new StationNetInfo { Mode = "rail", NorthSouth = true, A = new float3(-52f,24f,160f), D = new float3(-52f,24f,-160f) },
            new StationNetInfo { Mode = "rail", NorthSouth = true, A = new float3(-40f,24f,160f), D = new float3(-40f,24f,-160f) },
            new StationNetInfo { Mode = "rail", NorthSouth = true, A = new float3(40f,24f,160f), D = new float3(40f,24f,-160f) },
            new StationNetInfo { Mode = "rail", NorthSouth = true, A = new float3(52f,24f,160f), D = new float3(52f,24f,-160f) },
            new StationNetInfo { Mode = "rail", NorthSouth = false, A = new float3(-160f,12f,-44f), D = new float3(160f,12f,-44f) },
            new StationNetInfo { Mode = "rail", NorthSouth = false, A = new float3(-160f,12f,-56f), D = new float3(160f,12f,-56f) },
            new StationNetInfo { Mode = "rail", NorthSouth = false, A = new float3(-160f,12f,-106f), D = new float3(160f,12f,-106f) },
            new StationNetInfo { Mode = "rail", NorthSouth = false, A = new float3(-160f,12f,-118f), D = new float3(160f,12f,-118f) },
            new StationNetInfo { Mode = "tram", NorthSouth = false, A = new float3(-160f,0.18f,-75f), D = new float3(160f,0.18f,-75f) },
            new StationNetInfo { Mode = "tram", NorthSouth = false, A = new float3(-160f,0.18f,-87f), D = new float3(160f,0.18f,-87f) },
            new StationNetInfo { Mode = "metro", NorthSouth = false, A = new float3(-160f,-12f,120f), D = new float3(160f,-12f,120f) },
            new StationNetInfo { Mode = "metro", NorthSouth = false, A = new float3(-160f,-12f,108f), D = new float3(160f,-12f,108f) },
            new StationNetInfo { Mode = "metro", NorthSouth = false, A = new float3(-160f,-12f,56f), D = new float3(160f,-12f,56f) },
            new StationNetInfo { Mode = "metro", NorthSouth = false, A = new float3(-160f,-12f,44f), D = new float3(160f,-12f,44f) },
            new StationNetInfo { Mode = "metro", NorthSouth = true, A = new float3(84f,-24f,160f), D = new float3(84f,-24f,-160f) },
            new StationNetInfo { Mode = "metro", NorthSouth = true, A = new float3(96f,-24f,160f), D = new float3(96f,-24f,-160f) },
            new StationNetInfo { Mode = "metro", NorthSouth = true, A = new float3(126f,-24f,160f), D = new float3(126f,-24f,-160f) },
            new StationNetInfo { Mode = "metro", NorthSouth = true, A = new float3(138f,-24f,160f), D = new float3(138f,-24f,-160f) },
        };

        internal static readonly StationPlatformInfo[] Platforms = new StationPlatformInfo[]
        {
            new StationPlatformInfo { Mode = "rail", NorthSouth = true, Center = -46f, Tracks = new float[] { -52f, -40f }, TrackY = 24f, Along0 = -152f, Along1 = 24f },
            new StationPlatformInfo { Mode = "rail", NorthSouth = true, Center = 46f, Tracks = new float[] { 40f, 52f }, TrackY = 24f, Along0 = -152f, Along1 = 24f },
            new StationPlatformInfo { Mode = "rail", NorthSouth = false, Center = -50f, Tracks = new float[] { -44f, -56f }, TrackY = 12f, Along0 = -96f, Along1 = 96f },
            new StationPlatformInfo { Mode = "rail", NorthSouth = false, Center = -112f, Tracks = new float[] { -106f, -118f }, TrackY = 12f, Along0 = -96f, Along1 = 96f },
            new StationPlatformInfo { Mode = "tram", NorthSouth = false, Center = -81f, Tracks = new float[] { -75f, -87f }, TrackY = 0.18f, Along0 = -56f, Along1 = 56f },
            new StationPlatformInfo { Mode = "metro", NorthSouth = false, Center = 114f, Tracks = new float[] { 120f, 108f }, TrackY = -12f, Along0 = 28f, Along1 = 156f },
            new StationPlatformInfo { Mode = "metro", NorthSouth = false, Center = 50f, Tracks = new float[] { 56f, 44f }, TrackY = -12f, Along0 = 28f, Along1 = 156f },
            new StationPlatformInfo { Mode = "metro", NorthSouth = true, Center = 90f, Tracks = new float[] { 84f, 96f }, TrackY = -24f, Along0 = 8f, Along1 = 152f },
            new StationPlatformInfo { Mode = "metro", NorthSouth = true, Center = 132f, Tracks = new float[] { 126f, 138f }, TrackY = -24f, Along0 = 8f, Along1 = 152f },
        };
    }
}
