// Is something playing? Only the loudness of the speakers is read, never the sound itself.
using System;
using System.Runtime.InteropServices;

[ComImport, Guid("C02216F6-8C67-4B5B-9D00-D008E73E0064"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IMeter { [PreserveSig] int GetPeakValue(out float peak); }

class Ears {
    IMeter meter; double tried = -99, loud, quiet, avg, was, beatAt; public bool Playing;
    // the loudness right now, 0..1; the device is looked up again now and then because people switch to headphones
    public float Hear(double now) {
        if (now - tried > (meter == null ? 3 : 10)) { tried = now; Open(); }
        float p; if (meter == null) return 0; if (meter.GetPeakValue(out p) == 0) return p; Close(); return 0;
    }
    void Open() {
        Close(); object n = null, o; IDevice d = null; var id = typeof(IMeter).GUID;
        try { n = new DeviceEnumerator(); if (((IDeviceEnumerator)n).GetDefaultAudioEndpoint(0, 1, out d) == 0 && d.Activate(ref id, 23, IntPtr.Zero, out o) == 0) meter = (IMeter)o; } catch (COMException) { } catch (InvalidCastException) { }
        finally { if (d != null) Marshal.ReleaseComObject(d); if (n != null) Marshal.ReleaseComObject(n); }
    }
    void Close() { if (meter != null) Marshal.ReleaseComObject(meter); meter = null; }
    // sound that goes on for a few seconds counts as music, a short ping does not. Returns true on a beat.
    public bool Feed(double now, double dt, double peak) {
        if (peak > 0.012) { loud += dt; quiet = 0; } else { quiet += dt; if (quiet > 1.5) { loud = 0; Playing = false; } }
        if (loud > 3) Playing = true;
        bool beat = Playing && peak > avg * 1.15 && peak > was && now - beatAt > 0.3; if (beat) beatAt = now; avg += (peak - avg) * Math.Min(1, dt * 2.5); was = peak; return beat;
    }
}
