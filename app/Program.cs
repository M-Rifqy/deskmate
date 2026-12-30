// Deskmate: a click-through cat window that follows the pointer, with a tray menu.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Deskmate")]
[assembly: AssemblyProduct("Deskmate")]
[assembly: AssemblyVersion("3.0.0.0")]

static class Native {
    [StructLayout(LayoutKind.Sequential)] public struct PT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential, Pack = 1)] public struct Blend { public byte Op, Flags, Alpha, Format; }
    [StructLayout(LayoutKind.Sequential)] public struct BmpInfo { public int Size, W, H; public short Planes, Bits; public int Comp, SizeImage, XP, YP, Used, Important, Pad; }
    [StructLayout(LayoutKind.Sequential)] public struct RawDev { public ushort Page, Usage; public int Flags; public IntPtr Hwnd; }
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [StructLayout(LayoutKind.Sequential)] public struct LastInput { public int Size; public uint Time; }
    [DllImport("user32.dll")] public static extern bool GetLastInputInfo(ref LastInput i);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out PT p);
    [DllImport("user32.dll")] public static extern bool UpdateLayeredWindow(IntPtr h, IntPtr dst, ref PT pos, ref PT size, IntPtr src, ref PT srcPos, int key, ref Blend b, int flags);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int hh, int flags);
    [DllImport("user32.dll")] public static extern bool RegisterRawInputDevices(RawDev[] d, int n, int size);
    [DllImport("user32.dll")] public static extern int GetRawInputData(IntPtr h, int cmd, byte[] data, ref int size, int header);
    [DllImport("gdi32.dll")] public static extern IntPtr CreateCompatibleDC(IntPtr dc);
    [DllImport("gdi32.dll")] public static extern IntPtr CreateDIBSection(IntPtr dc, ref BmpInfo i, int use, out IntPtr bits, IntPtr sec, int off);
    [DllImport("gdi32.dll")] public static extern IntPtr SelectObject(IntPtr dc, IntPtr o);
    [DllImport("gdi32.dll")] public static extern bool DeleteObject(IntPtr o);
    [DllImport("gdi32.dll")] public static extern bool DeleteDC(IntPtr dc);
    [DllImport("dwmapi.dll")] public static extern int DwmFlush();
    [DllImport("shell32.dll")] public static extern int SHQueryUserNotificationState(out int s);
}

[ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class DeviceEnumerator { }
[ComImport, Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IDeviceEnumerator { int EnumAudioEndpoints(int f, int m, out IntPtr c); [PreserveSig] int GetDefaultAudioEndpoint(int flow, int role, out IDevice d); }
[ComImport, Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IDevice { [PreserveSig] int Activate(ref Guid id, int ctx, IntPtr p, [MarshalAs(UnmanagedType.IUnknown)] out object o); }
[ComImport, Guid("5CDF2C82-841E-4546-9722-0CF74078229A"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IEndpointVolume {
    int a(IntPtr p); int b(IntPtr p); int c(out int n); int d(float v, IntPtr g); int e(float v, IntPtr g); int f(out float v); int g(out float v);
    int h(int c, float v, IntPtr g); int i(int c, float v, IntPtr g); int j(int c, out float v); int k(int c, out float v); int l(bool m, IntPtr g);
    [PreserveSig] int GetMute(out bool m);
}

static class Settings {
    public static readonly string Folder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Deskmate");
    static readonly string File = Path.Combine(Folder, "settings.ini");
    static readonly Dictionary<string, string> v = new Dictionary<string, string>();
    static Settings() { try { foreach (var l in System.IO.File.ReadAllLines(File)) { int i = l.IndexOf('='); if (i > 0) v[l.Substring(0, i)] = l.Substring(i + 1); } } catch (IOException) { } catch (UnauthorizedAccessException) { } }
    public static string Get(string k, string d) { string s; return v.TryGetValue(k, out s) ? s : d; }
    static string old;                                                  // settings from Deskmate 2 are the defaults until changed here
    public static string Old(string k, string d) {
        if (old == null) try { old = System.IO.File.ReadAllText(Path.Combine(Folder, "config.json")); } catch (IOException) { old = ""; } catch (UnauthorizedAccessException) { old = ""; }
        var m = System.Text.RegularExpressions.Regex.Match(old, "\"" + k + "\"\\s*:\\s*\"?(\\w+)"); return m.Success ? m.Groups[1].Value : d;
    }
    public static int Minutes(string k, int d, int min, int max) { int n; return int.TryParse(Get(k, Old(k, d.ToString())), out n) && n >= min && n <= max ? n : d; }
    public static bool On(string k, bool d) { return Get(k, d ? "1" : "0") == "1"; }
    public static void Set(string k, string s) {
        v[k] = s; try { Directory.CreateDirectory(Folder); var o = new List<string>(); foreach (var p in v) o.Add(p.Key + "=" + p.Value); System.IO.File.WriteAllLines(File, o); } catch (IOException) { } catch (UnauthorizedAccessException) { }
    }
}

class CatWindow : Form {
    const string RunKey = @"Software\Microsoft\Windows\CurrentVersion\Run", RunName = "Deskmate";
    static readonly bool Id = Settings.Old("language", CultureInfo.CurrentUICulture.TwoLetterISOLanguageName) == "id";
    static string L(string en, string id) { return Settings.Get("lang", Id ? "id" : "en") == "id" ? id : en; }

    readonly Brain brain = new Brain(); readonly object gate = new object(); readonly NotifyIcon tray = new NotifyIcon();
    readonly System.Windows.Forms.Timer slow = new System.Windows.Forms.Timer { Interval = 600 }; readonly Dictionary<string, byte[]> wavs = new Dictionary<string, byte[]>();
    System.Media.SoundPlayer player; IntPtr hwnd; volatile bool quit, hidden, clicked, wheeled, sound; volatile float size = 0.6f; bool? wasMuted; float dpi = 1;

    public static string Trace;                                         // --trace <file>: log state changes with the pointer held still and timers sped up, for testing
    string traced = "";

    public CatWindow() {
        FormBorderStyle = FormBorderStyle.None; ShowInTaskbar = false; StartPosition = FormStartPosition.Manual; Text = "Deskmate";
        using (var g = Graphics.FromHwnd(IntPtr.Zero)) dpi = g.DpiX / 96f;
        foreach (var n in new[] { "meow2", "meow3", "purr", "pop" }) using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream(n + ".wav")) {
            var b = new byte[s.Length]; s.Read(b, 0, b.Length);
            int at = 12; while (at + 8 < b.Length && BitConverter.ToInt32(b, at) != 0x61746164) at += 8 + BitConverter.ToInt32(b, at + 4);   // find the "data" chunk
            for (int i = at + 8; i + 1 < b.Length; i += 2) { short q = (short)(BitConverter.ToInt16(b, i) * 0.45); b[i] = (byte)q; b[i + 1] = (byte)(q >> 8); }  // 16-bit samples, quieter
            wavs[n] = b;
        }
        brain.Sound = Play; brain.Follow = Settings.On("follow", true); brain.React = Settings.On("react", true); brain.Edge = Settings.On("edge", false); sound = Settings.On("sound", Settings.Old("sound", "false") == "true");
        timers.BreakEvery = Settings.Minutes("break_every", 0, 0, 600); timers.WaterEvery = Settings.Minutes("water_every", 0, 0, 600); timers.FocusMin = Settings.Minutes("pomodoro_focus", 25, 1, 180); timers.RestMin = Settings.Minutes("pomodoro_break", 5, 1, 180);
        if (Trace != null) { timers.BreakEvery = 4; timers.WaterEvery = 3; timers.FocusMin = 3; timers.RestMin = 1; }
        float z; if (float.TryParse(Settings.Get("size", Settings.Old("size", "") == "Small" ? "0.42" : Settings.Old("size", "") == "Large" ? "0.85" : "0.6"), NumberStyles.Float, CultureInfo.InvariantCulture, out z) && z >= 0.3f && z <= 1.5f) size = z;
        tray.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); tray.Text = "Deskmate"; tray.ContextMenuStrip = new ContextMenuStrip(); tray.ContextMenuStrip.Opening += delegate { BuildMenu(); }; BuildMenu(); tray.Visible = true; tray.BalloonTipClicked += delegate { InstallUpdate(); };
        slow.Tick += delegate { Watch(); }; slow.Start();
    }
    protected override CreateParams CreateParams { get { var p = base.CreateParams; p.ExStyle |= 0x80000 | 0x20 | 0x80 | 0x08000000 | 0x8; return p; } }  // layered, click-through, tool window, never active, topmost
    protected override bool ShowWithoutActivation { get { return true; } }

    protected override void OnShown(EventArgs e) {
        base.OnShown(e); hwnd = Handle;
        var dev = new[] { new Native.RawDev { Page = 1, Usage = 2, Flags = 0x100, Hwnd = hwnd } }; Native.RegisterRawInputDevices(dev, 1, Marshal.SizeOf(dev[0]));
        var a = Screen.PrimaryScreen.WorkingArea; brain.X = a.Left + a.Width / 2; brain.Y = a.Bottom - 10; brain.Hello();
        new Thread(Loop) { IsBackground = true, Name = "cat" }.Start();
    }

    protected override void WndProc(ref Message m) {
        if (m.Msg == 0xFF) {                                            // raw mouse input: only "a button went down" and "the wheel turned" are kept
            int head = 8 + 2 * IntPtr.Size, len = 64; var b = new byte[64];
            if (Native.GetRawInputData(m.LParam, 0x10000003, b, ref len, head) > 0) { int f = BitConverter.ToUInt16(b, head + 4); if ((f & 0x15) != 0) clicked = true; if ((f & 0x400) != 0) wheeled = true; }
        }
        base.WndProc(ref m);
    }

    void Play(string n) { if (!sound || hidden) return; try { player = new System.Media.SoundPlayer(new MemoryStream(wavs[n])); player.Play(); } catch (InvalidOperationException) { } }

    void Watch() {
        int s; hidden = Native.SHQueryUserNotificationState(out s) == 0 && s >= 2 && s <= 4;   // full-screen app, game or presentation
        Native.SetWindowPos(hwnd, new IntPtr(-1), 0, 0, 0, 0, 0x13);
        bool? muted = ReadMute();
        if (wasMuted == false && muted == true) lock (gate) brain.Hug();
        if (muted != null) wasMuted = muted;
        double now = clock.Elapsed.TotalSeconds, dt = now - ticked; ticked = now; var last = new Native.LastInput { Size = 8 }; Native.GetLastInputInfo(ref last);
        double idle = unchecked((uint)Environment.TickCount - last.Time) / 1000.0; if (Trace != null) { dt *= 10; idle = 0; if (now > 9 && now < 9.7) StartPomodoro(); }
        foreach (string due in timers.Tick(dt, idle)) lock (gate) {
            if (due == "break") brain.Tell("break", L("Time for a break!", "Waktunya istirahat!"), 8);
            else if (due == "water") brain.Tell("drink", L("Stay hydrated!", "Jangan lupa minum!"), 7);
            else if (due == "rest") { brain.Focus = false; brain.Tell("break", L("Break time! " + timers.RestMin + " min", "Istirahat dulu! " + timers.RestMin + " menit"), 8); }
            else { brain.Focus = true; brain.Tell("wave", L("Back to work!", "Ayo lanjut kerja!"), 3); }
        }
        tray.Text = timers.Phase == null ? "Deskmate" : timers.Phase == "focus" ? L("Focus " + timers.Left + " left", "Fokus tinggal " + timers.Left) : L("Break " + timers.Left + " left", "Istirahat tinggal " + timers.Left);
    }
    readonly Reminders timers = new Reminders(); readonly Stopwatch clock = Stopwatch.StartNew(); double ticked;
    void StartPomodoro() { timers.Start(); lock (gate) { brain.Focus = true; brain.Tell("wave", L("Focus time! " + timers.FocusMin + " min", "Waktunya fokus! " + timers.FocusMin + " menit"), 4); } }
    void StopPomodoro() { timers.Stop(); lock (gate) { brain.Focus = false; brain.Tell("wave", L("Pomodoro stopped", "Pomodoro dihentikan"), 3); } }
    public static bool? ReadMute() {                                    // null when there is no sound device
        object n = null, o = null; IDevice d = null;
        try {
            var id = typeof(IEndpointVolume).GUID; bool m; n = new DeviceEnumerator();
            if (((IDeviceEnumerator)n).GetDefaultAudioEndpoint(0, 1, out d) == 0 && d.Activate(ref id, 23, IntPtr.Zero, out o) == 0 && ((IEndpointVolume)o).GetMute(out m) == 0) return m;
        } catch (COMException) { } catch (InvalidCastException) { }
        finally { foreach (var c in new[] { o, d, n }) if (c != null) Marshal.ReleaseComObject(c); }
        return null;
    }

    void Loop() {
        IntPtr dc = Native.CreateCompatibleDC(IntPtr.Zero), dib = IntPtr.Zero, old = IntPtr.Zero; Bitmap bmp = null; Graphics g = null; int px = 0; float made = 0; bool blank = false;
        var clock = Stopwatch.StartNew(); double last = 0;
        while (!quit) {
            try {
                if (hidden) {
                    if (!blank && g != null) { g.Clear(Color.Transparent); g.Flush(); Push(dc, px); blank = true; }
                    clicked = wheeled = false; Thread.Sleep(300); last = clock.Elapsed.TotalSeconds; continue;
                }
                blank = false;
                if (made != size) {
                    made = size; if (g != null) { g.Dispose(); bmp.Dispose(); Native.SelectObject(dc, old); Native.DeleteObject(dib); }
                    lock (gate) brain.U = made * dpi / 0.8; px = (int)Math.Ceiling(Brain.Box * brain.U); IntPtr bits;
                    var i = new Native.BmpInfo { Size = 40, W = px, H = -px, Planes = 1, Bits = 32 }; dib = Native.CreateDIBSection(dc, ref i, 0, out bits, IntPtr.Zero, 0); old = Native.SelectObject(dc, dib);
                    bmp = new Bitmap(px, px, px * 4, PixelFormat.Format32bppPArgb, bits); g = Graphics.FromImage(bmp);
                }
                Native.PT m; if (!Native.GetCursorPos(out m)) { m.X = (int)brain.X; m.Y = (int)brain.Y; }
                if (Trace != null) { var a = Screen.PrimaryScreen.WorkingArea; m.X = a.Left + a.Width / 2; m.Y = a.Top + a.Height / 2; }
                double now = clock.Elapsed.TotalSeconds, dt = Math.Min(0.05, now - last); last = now; bool rest, asleep;
                lock (gate) {
                    bool c = clicked, w = wheeled; clicked = wheeled = false;
                    brain.Step(dt, m.X, m.Y, c, w, Screen.FromPoint(new Point(m.X, m.Y)).WorkingArea); brain.Paint(g); rest = brain.Resting; asleep = brain.State == "sleep";
                    if (Trace != null && traced != brain.State) { traced = brain.State; File.AppendAllText(Trace, now.ToString("0.0", CultureInfo.InvariantCulture) + " " + traced + "\r\n"); }
                }
                g.Flush(); Push(dc, px);
                if (asleep) Thread.Sleep(75); else if (rest) Thread.Sleep(42); else if (Native.DwmFlush() != 0) Thread.Sleep(15);
            } catch (Exception e) { Log(e); Thread.Sleep(1000); }
        }
    }
    void Push(IntPtr dc, int px) {
        var pos = new Native.PT { X = (int)Math.Round(brain.X - px / 2.0), Y = (int)Math.Round(brain.Y - px * Brain.Ground) }; var sz = new Native.PT { X = px, Y = px }; var zero = new Native.PT(); var b = new Native.Blend { Alpha = 255, Format = 1 };
        Native.UpdateLayeredWindow(hwnd, IntPtr.Zero, ref pos, ref sz, dc, ref zero, 0, ref b, 2);
    }
    static void Log(Exception e) { try { File.WriteAllText(Path.Combine(Path.GetTempPath(), "deskmate-error.txt"), e.ToString()); } catch (IOException) { } }

    Release update; bool updating;
    void Say(string text) { tray.ShowBalloonTip(6000, "Deskmate", text, ToolTipIcon.None); }
    void Background(Action work, string failed) {                       // runs work off the UI thread; the menu is refreshed afterwards
        if (updating) return; updating = true;
        ThreadPool.QueueUserWorkItem(delegate {
            string error = null; try { work(); } catch (Exception e) { Log(e); error = failed; }
            try { BeginInvoke((Action)(() => { updating = false; BuildMenu(); if (error != null) Say(error); })); } catch (InvalidOperationException) { }
        });
    }
    void CheckUpdate() {
        Background(() => {
            var r = Updates.Latest(Updates.Api); bool newer = r.Version > Current && r.Setup != null && r.Setup.StartsWith(Updates.Files, StringComparison.Ordinal);
            BeginInvoke((Action)(() => { update = newer ? r : null; Say(newer ? L("Deskmate " + r.Tag + " is out! Click here to update.", "Deskmate " + r.Tag + " sudah rilis! Klik di sini untuk update.") : L("You have the latest version.", "Kamu sudah memakai versi terbaru.")); }));
        }, L("Couldn't check for updates.", "Tidak bisa mengecek update."));
    }
    void InstallUpdate() {
        if (update == null || updating) return; var r = update; Say(L("Downloading " + r.Tag + "...", "Mengunduh " + r.Tag + "..."));
        Background(() => { string setup = Updates.Download(r.Setup, Path.Combine(Settings.Folder, "updates", "Deskmate-Setup-" + r.Tag + ".exe")); Updates.Launch(setup, Process.GetCurrentProcess().Id); BeginInvoke((Action)Close); },
            L("The update couldn't be downloaded.", "Update gagal diunduh."));
    }
    static Version Current { get { var v = Assembly.GetExecutingAssembly().GetName().Version; return new Version(v.Major, v.Minor, v.Build); } }

    void BuildMenu() {
        var m = tray.ContextMenuStrip.Items; m.Clear();
        Check(m, L("Follow my cursor", "Ikuti kursor saya"), brain.Follow, b => { lock (gate) brain.Follow = b; Settings.Set("follow", b ? "1" : "0"); });
        Check(m, L("React to clicks and scrolling", "Bereaksi ke klik dan scroll"), brain.React, b => { lock (gate) brain.React = b; Settings.Set("react", b ? "1" : "0"); });
        Check(m, L("Sounds", "Suara"), sound, b => { sound = b; Settings.Set("sound", b ? "1" : "0"); if (b) Play("meow3"); });
        Check(m, L("White outline", "Garis tepi putih"), brain.Edge, b => { lock (gate) brain.Edge = b; Settings.Set("edge", b ? "1" : "0"); });
        m.Add(new ToolStripSeparator());
        var pomo = new ToolStripMenuItem(timers.Phase == null ? L("Start Pomodoro", "Mulai Pomodoro") : L("Stop Pomodoro", "Hentikan Pomodoro") + " (" + timers.Left + ")"); pomo.Click += delegate { if (timers.Phase == null) StartPomodoro(); else StopPomodoro(); }; m.Add(pomo);
        var len = new ToolStripMenuItem(L("Pomodoro length", "Durasi Pomodoro")); m.Add(len); var pairs = new List<int[]> { new[] { 15, 3 }, new[] { 25, 5 }, new[] { 50, 10 } };
        if (!pairs.Exists(p => p[0] == timers.FocusMin && p[1] == timers.RestMin)) pairs.Insert(0, new[] { timers.FocusMin, timers.RestMin });
        foreach (var p in pairs) {
            int f = p[0], r = p[1]; var it = new ToolStripMenuItem(L(f + " min focus, " + r + " min break", f + " menit fokus, " + r + " menit istirahat")) { Checked = f == timers.FocusMin && r == timers.RestMin };
            it.Click += delegate { timers.FocusMin = f; timers.RestMin = r; Settings.Set("pomodoro_focus", f.ToString()); Settings.Set("pomodoro_break", r.ToString()); }; len.DropDownItems.Add(it);
        }
        Every(m, L("Break reminder", "Pengingat istirahat"), timers.BreakEvery, n => { timers.BreakEvery = n; Settings.Set("break_every", n.ToString()); });
        Every(m, L("Water reminder", "Pengingat minum"), timers.WaterEvery, n => { timers.WaterEvery = n; Settings.Set("water_every", n.ToString()); });
        m.Add(new ToolStripSeparator());
        var sub = new ToolStripMenuItem(L("Size", "Ukuran")); m.Add(sub);
        foreach (var p in new[] { new { N = L("Small", "Kecil"), V = 0.42f }, new { N = L("Medium", "Sedang"), V = 0.6f }, new { N = L("Large", "Besar"), V = 0.85f } }) {
            float v = p.V; var it = new ToolStripMenuItem(p.N) { Checked = Math.Abs(size - v) < 0.01 }; it.Click += delegate { size = v; Settings.Set("size", v.ToString(CultureInfo.InvariantCulture)); BuildMenu(); }; sub.DropDownItems.Add(it);
        }
        var lang = new ToolStripMenuItem("Language / Bahasa"); m.Add(lang);
        foreach (var c in new[] { "en", "id" }) { string code = c; var it = new ToolStripMenuItem(c == "en" ? "English" : "Indonesia") { Checked = L("en", "id") == c }; it.Click += delegate { Settings.Set("lang", code); BuildMenu(); }; lang.DropDownItems.Add(it); }
        m.Add(new ToolStripSeparator());
        using (var k = Registry.CurrentUser.OpenSubKey(RunKey)) Check(m, L("Start with Windows", "Mulai saat Windows menyala"), k != null && k.GetValue(RunName) != null, b => {
            using (var w = Registry.CurrentUser.CreateSubKey(RunKey)) if (b) w.SetValue(RunName, "\"" + Application.ExecutablePath + "\""); else w.DeleteValue(RunName, false);
        });
        var up = new ToolStripMenuItem(update != null ? L("Install update ", "Pasang update ") + update.Tag : L("Check for updates", "Cek update") + " (v" + Current + ")"); up.Click += delegate { if (update != null) InstallUpdate(); else CheckUpdate(); }; m.Add(up);
        var q = new ToolStripMenuItem(L("Quit", "Keluar")); q.Click += delegate { Close(); }; m.Add(q);
    }
    static void Every(ToolStripItemCollection m, string text, int now, Action<int> set) {
        var top = new ToolStripMenuItem(text) { Checked = now > 0 }; m.Add(top); var all = new List<int> { 0, 15, 30, 45, 60, 90 }; if (!all.Contains(now)) { all.Add(now); all.Sort(); }
        foreach (int n in all) { int v = n; var it = new ToolStripMenuItem(n == 0 ? L("Off", "Mati") : L("Every " + n + " min", "Tiap " + n + " menit")) { Checked = n == now }; it.Click += delegate { set(v); }; top.DropDownItems.Add(it); }
    }
    static void Check(ToolStripItemCollection m, string text, bool on, Action<bool> set) { var it = new ToolStripMenuItem(text) { Checked = on, CheckOnClick = true }; it.CheckedChanged += delegate { set(it.Checked); }; m.Add(it); }

    protected override void OnFormClosed(FormClosedEventArgs e) { quit = true; slow.Stop(); tray.Visible = false; tray.Dispose(); base.OnFormClosed(e); }
}

static class Program {
    [STAThread] static int Main(string[] a) {
        if (a.Length == 2 && a[0] == "--selftest") return SelfTest(a[1]);
        if (a.Length == 2 && a[0] == "--trace") CatWindow.Trace = a[1];
        bool first; using (var one = new Mutex(true, "Deskmate_SingleInstance", out first)) {
            if (!first) return 0;
            Native.SetProcessDPIAware(); Application.EnableVisualStyles(); Application.Run(new CatWindow()); GC.KeepAlive(one); return 0;
        }
    }

    // plays every reaction with a pretend pointer and saves the frames; exits 1 if a reaction is missing
    static int SelfTest(string dir) {
        var area = new Rectangle(0, 0, 1280, 680); var seen = new HashSet<string>(); double mx = 200, my = 300; int row = 0; double ms = 0; int frames = 0;
        var b = new Brain { X = 200, Y = 450, U = 0.75 }; int px = (int)(Brain.Box * b.U); b.Sound = n => seen.Add("sound:" + n);
        using (var sheet = new Bitmap(10 * 150, 9 * 170)) using (var sg = Graphics.FromImage(sheet)) using (var f = new Bitmap(px, px, PixelFormat.Format32bppPArgb)) using (var fg = Graphics.FromImage(f)) {
            sg.Clear(Color.White); sg.InterpolationMode = System.Drawing.Drawing2D.InterpolationMode.HighQualityBicubic;
            Action<int, Action<int>, bool> strip = (every, act, save) => {
                for (int i = 0; i < 10; i++) {
                    for (int j = 0; j < every; j++) { bool c = false, w = false; if (act != null) act(i * every + j); if (press == 1) c = true; if (press == 2) w = true; press = 0; b.Step(1 / 60.0, mx, my, c, w, area); seen.Add(b.State); }
                    var s = Stopwatch.StartNew(); b.Paint(fg); fg.Flush(); ms += s.Elapsed.TotalMilliseconds; frames++;
                    if (save) sg.DrawImage(f, i * 150 - 35, row * 170 - 50, 220, 220);
                }
                if (save) row++;
            };
            strip(6, i => { if (i == 0) mx = 1100; }, true);            // run right
            strip(40, null, false); strip(5, i => { if (i == 0) { mx = 1050; my = 40; } }, true); strip(40, null, false);
            strip(6, i => { if (i == 0) { mx = 150; my = 350; } }, true); strip(40, null, false);
            strip(6, i => { if (i == 0) press = 1; }, true); strip(20, null, false);
            strip(6, i => { mx = b.X + (i % 2) * 14; my = b.Y - 65; }, true); strip(50, null, false);
            strip(6, i => { if (i == 0) press = 2; }, true); strip(30, null, false);
            strip(6, i => { if (i < 12) { mx = b.X + (i % 2 == 0 ? -60 : 60); my = b.Y - 110; } }, true); strip(30, null, false);
            b.Hug(); strip(12, null, true); for (int i = 0; i < 12; i++) strip(40, null, false);
            b.Edge = true; strip(8, null, true); sheet.Save(Path.Combine(dir, "selftest.png"), ImageFormat.Png);
            for (int i = 0; i < 60; i++) strip(6, q => { if (q == 0) { mx = 200 + (i * 397) % 900; my = 100 + (i * 211) % 500; } }, false);
        }
        using (var sheet = new Bitmap(5 * 345, 4 * 345)) using (var sg = Graphics.FromImage(sheet)) using (var f = new Bitmap(px, px, PixelFormat.Format32bppPArgb)) using (var fg = Graphics.FromImage(f)) {
            sg.Clear(Color.FromArgb(120, 150, 170)); var c = new Brain { X = 600, Y = 100, U = 0.75 }; mx = 600; my = 60; int r = 0; Action<double> run = s => { for (int i = 0; i < s * 60; i++) { c.Step(1 / 60.0, mx, my, false, false, area); seen.Add(c.State); } };
            Action<double> show = gap => { for (int i = 0; i < 5; i++) { run(gap); c.Paint(fg); fg.Flush(); sg.DrawImage(f, i * 345, r * 345, 345, 345); } r++; };
            run(1); c.Tell("break", "Istirahat dulu! 5 menit", 8); show(0.8); run(9); c.Tell("drink", "Jangan lupa minum!", 7); show(0.9); run(9);
            c.Focus = true; c.Tell("wave", "Waktunya fokus! 25 menit", 4); show(0.9); run(8); mx = 100; my = 100; show(0.31); if (c.State != "work") seen.Add("LEFT WORK"); c.Focus = false; run(3); if (c.State == "work") seen.Add("STUCK AT WORK");
            sheet.Save(Path.Combine(dir, "selftest-reminders.png"), ImageFormat.Png);
        }
        string timing = ""; { var q = new Reminders { BreakEvery = 10, WaterEvery = 15 }; Action<int, double> pass = (min, idle) => { for (int i = 1; i <= min * 60; i++) foreach (var e in q.Tick(1, idle)) timing += e + "@" + i / 60 + " "; timing += "| "; };
            pass(30, 0); pass(9, 0); pass(6, 400); pass(9, 0); q.Start(); pass(31, 0); }
        bool timed = timing == "break@10 water@15 break@20 break@30 water@30 | | | | water@6 water@21 rest@25 focus@30 | ";
        var need = new[] { "work", "break", "drink",  "chase", "sit", "startled", "pet", "tail", "dizzy", "hug", "sleep", "wave", "crouch", "leap", "land" }; var miss = new List<string>(); foreach (var n in need) if (!seen.Contains(n)) miss.Add(n);
        bool sane = !double.IsNaN(b.X) && !double.IsNaN(b.Y) && b.X > 0 && b.X < 1280 && b.Y > 0 && b.Y <= 680 && timed && !seen.Contains("LEFT WORK") && !seen.Contains("STUCK AT WORK");
        File.WriteAllText(Path.Combine(dir, "selftest.txt"), "missing: " + string.Join(", ", miss) + "\r\ntimers " + (timed ? "ok" : "WRONG") + ": " + timing + "\r\nchecks ok: " + sane + "\r\nms per drawn frame: " + (ms / frames).ToString("0.00", CultureInfo.InvariantCulture) + "\r\nWindows mute reads as: " + (CatWindow.ReadMute().HasValue ? CatWindow.ReadMute().ToString() : "unavailable") + "\r\nseen: " + string.Join(", ", seen));
        return miss.Count == 0 && sane ? 0 : 1;
    }
    static int press;
}
