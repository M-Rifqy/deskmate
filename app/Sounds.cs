// Your own sounds: a WAV or MP3 per event, copied into the settings folder and played through Windows' media control interface.
using System;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

static class OwnSounds {
    [DllImport("winmm.dll", CharSet = CharSet.Unicode)] static extern int mciSendString(string cmd, StringBuilder ret, int len, IntPtr h);
    public static readonly string[] Keys = { "meow3", "meow2", "purr", "pop" };
    const int Longest = 8000;                                           // milliseconds; longer files are cut off
    static string Folder { get { return Path.Combine(Settings.Folder, "sounds"); } }
    public static string Name(string key) { return Settings.Get("sound_" + key, ""); }           // the file you picked, "" = built in
    static string Stored(string key) { return Path.Combine(Folder, key + Path.GetExtension(Name(key)).ToLowerInvariant()); }
    public static bool Has(string key) { return Name(key) != "" && File.Exists(Stored(key)); }

    // all of these must be called on the window thread: a sound belongs to the thread that opened it
    public static bool Play(string key, int volume) { return Play(Stored(key), volume, "deskmate"); }
    public static bool Play(string file, int volume, string alias) {
        mciSendString("close " + alias, null, 0, IntPtr.Zero);
        if (mciSendString("open \"" + file + "\" type mpegvideo alias " + alias, null, 0, IntPtr.Zero) != 0) return false;
        mciSendString("set " + alias + " time format milliseconds", null, 0, IntPtr.Zero); var b = new StringBuilder(64); mciSendString("status " + alias + " length", b, 64, IntPtr.Zero); int ms;
        if (!int.TryParse(b.ToString(), NumberStyles.Integer, CultureInfo.InvariantCulture, out ms) || ms <= 0) { mciSendString("close " + alias, null, 0, IntPtr.Zero); return false; }
        mciSendString("setaudio " + alias + " volume to " + volume * 10, null, 0, IntPtr.Zero);
        return mciSendString("play " + alias + " from 0 to " + Math.Min(ms, Longest), null, 0, IntPtr.Zero) == 0;
    }
    public static void Stop(string alias) { mciSendString("close " + alias, null, 0, IntPtr.Zero); }

    // returns false when Windows can't play the file; the old sound is kept then
    public static bool Use(string key, string file) {
        if (new FileInfo(file).Length > 20 * 1024 * 1024 || !Play(file, 0, "deskmate_try")) return false; Stop("deskmate_try"); Stop("deskmate");
        Directory.CreateDirectory(Folder); string to = Path.Combine(Folder, key + Path.GetExtension(file).ToLowerInvariant()), had = Has(key) ? Stored(key) : null;
        if (string.Equals(Path.GetFullPath(file), Path.GetFullPath(to), StringComparison.OrdinalIgnoreCase)) return true;
        File.Copy(file, to, true); if (had != null && had != to) File.Delete(had); Settings.Set("sound_" + key, Path.GetFileName(file)); return true;
    }
    public static void Reset(string key) { Stop("deskmate"); if (Has(key)) File.Delete(Stored(key)); Settings.Set("sound_" + key, ""); }
}
