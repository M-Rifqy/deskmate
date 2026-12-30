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
[assembly: AssemblyVersion("3.5.0.0")]

static class Native {
    [StructLayout(LayoutKind.Sequential)] public struct PT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential, Pack = 1)] public struct Blend { public byte Op, Flags, Alpha, Format; }
    [StructLayout(LayoutKind.Sequential)] public struct BmpInfo { public int Size, W, H; public short Planes, Bits; public int Comp, SizeImage, XP, YP, Used, Important, Pad; }
    [StructLayout(LayoutKind.Sequential)] public struct RawDev { public ushort Page, Usage; public int Flags; public IntPtr Hwnd; }
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [StructLayout(LayoutKind.Sequential)] public struct LastInput { public int Size; public uint Time; }
    [DllImport("user32.dll")] public static extern bool GetLastInputInfo(ref LastInput i);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out PT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool UpdateLayeredWindow(IntPtr h, IntPtr dst, ref PT pos, ref PT size, IntPtr src, ref PT srcPos, int key, ref Blend b, int flags);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int hh, int flags);
    [DllImport("user32.dll")] public static extern bool RegisterRawInputDevices(RawDev[] d, int n, int size);
    [DllImport("user32.dll")] public static extern int GetRawInputData(IntPtr h, int cmd, byte[] data, ref int size, int header);
    [DllImport("gdi32.dll")] public static extern IntPtr CreateCompatibleDC(IntPtr dc);
    [DllImport("gdi32.dll")] public static extern IntPtr CreateDIBSection(IntPtr dc, ref BmpInfo i, int use, out IntPtr bits, IntPtr sec, int off);
    [DllImport("gdi32.dll")] public static extern IntPtr SelectObject(IntPtr dc, IntPtr o);
    [DllImport("gdi32.dll")] public static extern bool DeleteObject(IntPtr o);
    [DllImport("gdi32.dll")] public static extern bool DeleteDC(IntPtr dc);
    [DllImport("user32.dll")] public static extern short GetAsyncKeyState(int key);
    [DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr h, int i);
    [DllImport("user32.dll")] public static extern int SetWindowLong(IntPtr h, int i, int v);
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
    static Settings() { if (Program.Testing) return; try { foreach (var l in System.IO.File.ReadAllLines(File)) { int i = l.IndexOf('='); if (i > 0) v[l.Substring(0, i)] = l.Substring(i + 1); } } catch (IOException) { } catch (UnauthorizedAccessException) { } }
    public static string Get(string k, string d) { string s; return v.TryGetValue(k, out s) ? s : d; }
    static string old;                                                  // settings from Deskmate 2 are the defaults until changed here
    public static string Old(string k, string d) {
        if (Program.Testing) return d; if (old == null) try { old = System.IO.File.ReadAllText(Path.Combine(Folder, "config.json")); } catch (IOException) { old = ""; } catch (UnauthorizedAccessException) { old = ""; }
        var m = System.Text.RegularExpressions.Regex.Match(old, "\"" + k + "\"\\s*:\\s*\"?(\\w+)"); return m.Success ? m.Groups[1].Value : d;
    }
    public static int Minutes(string k, int d, int min, int max) { int n; return int.TryParse(Get(k, Old(k, d.ToString())), out n) && n >= min && n <= max ? n : d; }
    public static bool On(string k, bool d) { return Get(k, d ? "1" : "0") == "1"; }
    public static void Set(string k, string s) {
        v[k] = s; if (Program.Testing) return; try { Directory.CreateDirectory(Folder); var o = new List<string>(); foreach (var p in v) o.Add(p.Key + "=" + p.Value); System.IO.File.WriteAllLines(File, o); } catch (IOException) { } catch (UnauthorizedAccessException) { }
    }
}

class CatWindow : Form {
    const string RunKey = @"Software\Microsoft\Windows\CurrentVersion\Run", RunName = "Deskmate";
    static readonly bool Id = Settings.Old("language", CultureInfo.CurrentUICulture.TwoLetterISOLanguageName) == "id";
    public static string L(string en, string id) { return Settings.Get("lang", Id ? "id" : "en") == "id" ? id : en; }

    readonly Brain brain = new Brain(); readonly object gate = new object(); readonly NotifyIcon tray = new NotifyIcon();
    readonly System.Windows.Forms.Timer slow = new System.Windows.Forms.Timer { Interval = 600 }; readonly Dictionary<string, byte[]> wavs = new Dictionary<string, byte[]>();
    System.Media.SoundPlayer player; IntPtr hwnd; volatile bool quit, hidden, clicked, sound; volatile int wheeled; volatile int volume = 50; Panel panel; EventWaitHandle knock; public static bool Quiet; volatile float size = 0.6f; bool? wasMuted; float dpi = 1;

    volatile int lastMouse = Environment.TickCount; volatile bool nudged;
    public static string Trace;                                         // --trace <file>: log state changes with the pointer held still and timers sped up, for testing
    string traced = "";

    public CatWindow() {
        FormBorderStyle = FormBorderStyle.None; ShowInTaskbar = false; StartPosition = FormStartPosition.Manual; Text = "Deskmate";
        using (var g = Graphics.FromHwnd(IntPtr.Zero)) dpi = g.DpiX / 96f;
        foreach (var n in new[] { "meow2", "meow3", "purr", "pop" }) using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream(n + ".wav")) {
            var b = new byte[s.Length]; s.Read(b, 0, b.Length);
            wavs[n] = b;
        }
        brain.Sound = Play; brain.Coat = Coat.Find(Settings.Get("coat", "black"));
        brain.Wear = new Wear { Tint = Settings.Minutes("wear_tint", 0, 0, Wear.Tints.Length - 1) }; foreach (var slot in new[] { "head", "face", "neck" }) { string item = Settings.Get("wear_" + slot, "none"); if (Array.IndexOf(Wear.Items(slot), item) >= 0) brain.Wear = brain.Wear.With(slot, item); }
        double full; if (double.TryParse(Settings.Get("full", "80"), NumberStyles.Float, CultureInfo.InvariantCulture, out full) && full >= 0 && full <= 100) hunger.Full = full; hunger.On = Settings.On("hunger", true); ShowHunger();
        volume = Settings.Minutes("volume", 50, 0, 100); brain.Follow = Settings.On("follow", true); brain.React = Settings.On("react", true); brain.Edge = Settings.On("edge", false); vibe = Settings.On("vibe", true); brain.Bite = Settings.On("bite", true); brain.Climb = Settings.On("climb", Settings.Old("climb_windows", "true") == "true"); sound = Settings.On("sound", Settings.Old("sound", "false") == "true");
        timers.BreakEvery = Settings.Minutes("break_every", 0, 0, 600); timers.WaterEvery = Settings.Minutes("water_every", 0, 0, 600); timers.FocusMin = Settings.Minutes("pomodoro_focus", 25, 1, 180); timers.RestMin = Settings.Minutes("pomodoro_break", 5, 1, 180);
        if (Trace != null) { timers.BreakEvery = 4; timers.WaterEvery = 3; timers.FocusMin = 3; timers.RestMin = 1; }
        float z; if (float.TryParse(Settings.Get("size", Settings.Old("size", "") == "Small" ? "0.42" : Settings.Old("size", "") == "Large" ? "0.85" : "0.6"), NumberStyles.Float, CultureInfo.InvariantCulture, out z) && z >= Tiny && z <= Huge) size = z;
        tray.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); tray.Text = "Deskmate"; tray.ContextMenuStrip = new ContextMenuStrip(); Cursor = Cursors.Hand; tray.MouseClick += (o, e) => { if (e.Button == MouseButtons.Left) OpenPanel(); }; tray.ContextMenuStrip.Opening += delegate { BuildMenu(); }; BuildMenu(); tray.Visible = !Program.Testing; tray.BalloonTipClicked += delegate { InstallUpdate(); };
        slow.Tick += delegate { Watch(); }; slow.Start();
    }
    protected override CreateParams CreateParams { get { var p = base.CreateParams; p.ExStyle |= 0x80000 | 0x20 | 0x80 | 0x08000000 | 0x8; return p; } }  // layered, click-through, tool window, never active, topmost
    protected override bool ShowWithoutActivation { get { return true; } }

    protected override void OnShown(EventArgs e) {
        base.OnShown(e); hwnd = Handle;
        var dev = new[] { new Native.RawDev { Page = 1, Usage = 2, Flags = 0x100, Hwnd = hwnd } }; Native.RegisterRawInputDevices(dev, 1, Marshal.SizeOf(dev[0]));
        var a = Screen.PrimaryScreen.WorkingArea; brain.X = a.Left + a.Width / 2; brain.Y = a.Bottom - 10; brain.Hello();
        new Thread(Loop) { IsBackground = true, Name = "cat" }.Start();
        knock = new EventWaitHandle(false, EventResetMode.AutoReset, "Deskmate_Open");      // starting Deskmate again opens the window
        ThreadPool.RegisterWaitForSingleObject(knock, delegate { try { BeginInvoke((Action)OpenPanel); } catch (InvalidOperationException) { } }, null, -1, false);
        using (var k = Registry.CurrentUser.OpenSubKey(RunKey, true)) if (k != null && (k.GetValue(RunName) as string) == "\"" + Application.ExecutablePath + "\"") k.SetValue(RunName, RunLine);   // older versions started without --tray
        if (!Quiet) BeginInvoke((Action)OpenPanel);
    }

    protected override void WndProc(ref Message m) {
        if (m.Msg == 0xFF) {                                            // raw mouse input: only "it moved", "a button went down" and "the wheel turned" are kept
            int head = 8 + 2 * IntPtr.Size, len = 64; var b = new byte[64];
            if (Native.GetRawInputData(m.LParam, 0x10000003, b, ref len, head) > 0) { lastMouse = Environment.TickCount; if (Math.Abs(BitConverter.ToInt32(b, head + 12)) + Math.Abs(BitConverter.ToInt32(b, head + 16)) > 1) nudged = true; int f = BitConverter.ToUInt16(b, head + 4); if ((f & 0x15) != 0) clicked = true; if ((f & 0x400) != 0) wheeled = BitConverter.ToInt16(b, head + 6) > 0 ? -1 : 1; }
        }
        base.WndProc(ref m);
    }

    public void Play(string n) {
        if (!sound || hidden || volume == 0) return;
        if (OwnSounds.Has(n)) { try { BeginInvoke((Action)(() => OwnSounds.Play(n, volume))); } catch (InvalidOperationException) { } return; }
        var b = (byte[])wavs[n].Clone(); double loud = volume * 0.009;
        int at = 12; while (at + 8 < b.Length && BitConverter.ToInt32(b, at) != 0x61746164) at += 8 + BitConverter.ToInt32(b, at + 4);   // find the "data" chunk
        for (int i = at + 8; i + 1 < b.Length; i += 2) { short q = (short)(BitConverter.ToInt16(b, i) * loud); b[i] = (byte)q; b[i + 1] = (byte)(q >> 8); }  // 16-bit samples
        try { player = new System.Media.SoundPlayer(new MemoryStream(b)); player.Play(); } catch (InvalidOperationException) { }
    }

    // ---- everything the tray menu and the window can change ----
    static readonly string RunLine = "\"" + Application.ExecutablePath + "\" --tray";
    static string Bit(bool b) { return b ? "1" : "0"; }
    public Reminders Timers { get { return timers; } }
    public bool Follow { get { return brain.Follow; } set { lock (gate) brain.Follow = value; Settings.Set("follow", Bit(value)); } }
    public bool React { get { return brain.React; } set { lock (gate) brain.React = value; Settings.Set("react", Bit(value)); } }
    public bool Edge { get { return brain.Edge; } set { lock (gate) brain.Edge = value; Settings.Set("edge", Bit(value)); } }
    public bool Climb { get { return brain.Climb; } set { lock (gate) brain.Climb = value; Settings.Set("climb", Bit(value)); } }
    public bool Vibe { get { return vibe; } set { vibe = value; Settings.Set("vibe", Bit(value)); } } volatile bool vibe;
    public bool Bite { get { return brain.Bite; } set { lock (gate) brain.Bite = value; Settings.Set("bite", Bit(value)); } }
    public bool Listening { get { return brain.Music; } }
    public Coat Coat { get { return brain.Coat; } set { lock (gate) brain.Coat = value; Settings.Set("coat", value.Id); } }
    public Wear Wear { get { return brain.Wear; } set { lock (gate) brain.Wear = value; Settings.Set("wear_head", value.Head); Settings.Set("wear_face", value.Face); Settings.Set("wear_neck", value.Neck); Settings.Set("wear_tint", value.Tint.ToString()); } }
    readonly Hunger hunger = new Hunger(); double fullSaved;
    public Hunger Hunger { get { return hunger; } }
    public bool HungerOn { get { return hunger.On; } set { hunger.On = value; Settings.Set("hunger", Bit(value)); ShowHunger(); } }
    void ShowHunger() { lock (gate) { brain.Full = hunger.Full / 100; brain.Meter = hunger.On; brain.Weak = hunger.On && hunger.Full <= 0; } }
    void SaveHunger() { Settings.Set("full", hunger.Full.ToString("0.0", CultureInfo.InvariantCulture)); }
    public bool Feed(string food) {                                     // false = she is full
        bool ate = hunger.Eat(food); ShowHunger(); SaveHunger();
        lock (gate) { if (ate) { brain.Food = food; brain.Tell("eat", L("Yum!", "Nyam!"), 6); } else brain.Tell("wave", L("I'm full!", "Aku kenyang!"), 3); } return ate;
    }
    // your own sounds
    public void PickSound(string key) {
        if (Program.Testing) return;
        using (var d = new OpenFileDialog { Filter = L("Sounds", "Suara") + " (*.wav;*.mp3)|*.wav;*.mp3", Title = L("Choose a sound", "Pilih suara") }) {
            if (d.ShowDialog(panel) != DialogResult.OK) return; bool ok = false;
            try { ok = OwnSounds.Use(key, d.FileName); } catch (IOException e) { Log(e); } catch (UnauthorizedAccessException e) { Log(e); }
            SoundNote = ok ? null : L("That file couldn't be played. Try another WAV or MP3.", "File itu tidak bisa diputar. Coba WAV atau MP3 lain."); if (ok) Hear(key);
        }
    }
    public string SoundNote;
    public void ResetSound(string key) { SoundNote = null; if (Program.Testing) return; try { OwnSounds.Reset(key); } catch (IOException e) { Log(e); } catch (UnauthorizedAccessException e) { Log(e); } }
    public void Hear(string key) { if (!sound) SoundOn = true; Play(key); }
    public bool Nap { get { return brain.Nap; } set { if (value && timers.Phase != null) StopPomodoro(); lock (gate) brain.Nap = value; } }
    public bool SoundOn { get { return sound; } set { sound = value; Settings.Set("sound", Bit(value)); if (value && volume == 0) SetVolume(50, true); } }
    public int Volume { get { return volume; } }
    public void SetVolume(int v, bool save) { volume = Math.Max(0, Math.Min(100, v)); sound = volume > 0; if (save) { Settings.Set("volume", volume.ToString()); Settings.Set("sound", Bit(sound)); } }
    public const float Tiny = 0.15f, Huge = 0.9f;                       // 25% to 150%
    public void SetSize(float v, bool save) { size = Math.Max(Tiny, Math.Min(Huge, v)); if (save) CatSize = size; }
    public float CatSize { get { return size; } set { size = value; Settings.Set("size", value.ToString(CultureInfo.InvariantCulture)); } }
    public void SetPomodoro(int focus, int rest) { timers.FocusMin = focus; timers.RestMin = rest; Settings.Set("pomodoro_focus", focus.ToString()); Settings.Set("pomodoro_break", rest.ToString()); }
    public void SetBreak(int n) { timers.BreakEvery = n; Settings.Set("break_every", n.ToString()); }
    public void SetWater(int n) { timers.WaterEvery = n; Settings.Set("water_every", n.ToString()); }
    public void SetLang(string code) { Settings.Set("lang", code); Status = null; }
    static bool pretend;                                                // the self-test never touches the registry
    public bool AutoStart {
        get { if (Program.Testing) return pretend; using (var k = Registry.CurrentUser.OpenSubKey(RunKey)) return k != null && k.GetValue(RunName) != null; }
        set { if (Program.Testing) { pretend = value; return; } using (var w = Registry.CurrentUser.CreateSubKey(RunKey)) if (value) w.SetValue(RunName, RunLine); else w.DeleteValue(RunName, false); }
    }
    public string Status; public string Newer { get { return update == null ? null : update.Tag; } }
    public void CheckOrInstall() { if (Program.Testing) return; if (update != null) InstallUpdate(); else CheckUpdate(); }
    public string Doing {
        get {
            if (brain.Nap) return L("Napping", "Sedang tidur");
            if (timers.Phase != null) return timers.Phase == "focus" ? L("Focus " + timers.Left + " left", "Fokus tinggal " + timers.Left) : L("Break " + timers.Left + " left", "Istirahat tinggal " + timers.Left);
            if (ToyKind != "none") return ToyKind == "yarn" ? L("Playing with yarn", "Main bola benang") : ToyKind == "laser" ? L("Chasing the laser", "Mengejar laser") : L("In love with her box", "Betah di kardus");
            if (brain.Carrying) return L("Stole your cursor!", "Nyolong kursormu!"); if (brain.State == "vibe") return L("Vibing to the music", "Lagi vibing");
            if (brain.Up) return L("On top of a window", "Nongkrong di atas jendela");
            return brain.Follow ? L("Following your cursor", "Mengikuti kursormu") : L("Staying in one place", "Diam di tempat");
        }
    }
    void OpenPanel() {
        if (panel == null) {
            panel = new Panel(this, dpi);
            panel.FormClosed += delegate { panel = null; if (!quit && !Settings.On("told", false)) { Settings.Set("told", "1"); Say(L("I'm still here! Open me from the tray icon.", "Aku masih di sini! Buka aku dari ikon tray.")); Status = null; } };
        }
        panel.Show(); if (panel.WindowState == FormWindowState.Minimized) panel.WindowState = FormWindowState.Normal; panel.Activate();
    }

    void Watch() {
        int s; hidden = Native.SHQueryUserNotificationState(out s) == 0 && s >= 2 && s <= 4;   // full-screen app, game or presentation
        var toyNow = toyWin; if (toyNow != null && toyNow.Hwnd != IntPtr.Zero) Native.SetWindowPos(toyNow.Hwnd, new IntPtr(-1), 0, 0, 0, 0, 0x13);
        Native.SetWindowPos(hwnd, new IntPtr(-1), 0, 0, 0, 0, 0x13);
        if (toyNow != null && toyNow.Toy.Kind == "laser" && toyNow.Hwnd != IntPtr.Zero) Native.SetWindowPos(toyNow.Hwnd, new IntPtr(-1), 0, 0, 0, 0, 0x13);   // the dot stays on top of her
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
        if (hunger.Tick(dt, idle, hidden || brain.Nap || timers.Phase != null)) lock (gate) brain.Tell("hungry", L("I'm hungry!", "Aku lapar!"), 6);
        ShowHunger(); if (now - fullSaved > 60) { fullSaved = now; SaveHunger(); }
        tray.Text = timers.Phase == null ? "Deskmate" : timers.Phase == "focus" ? L("Focus " + timers.Left + " left", "Fokus tinggal " + timers.Left) : L("Break " + timers.Left + " left", "Istirahat tinggal " + timers.Left);
    }
    readonly Reminders timers = new Reminders(); readonly Stopwatch clock = Stopwatch.StartNew(); double ticked;
    public void StartPomodoro() { timers.Start(); lock (gate) { brain.Nap = false; brain.Focus = true; brain.Tell("wave", L("Focus time! " + timers.FocusMin + " min", "Waktunya fokus! " + timers.FocusMin + " menit"), 4); } }
    public void StopPomodoro() { timers.Stop(); lock (gate) { brain.Focus = false; brain.Tell("wave", L("Pomodoro stopped", "Pomodoro dihentikan"), 3); } }
    public static bool? ReadMute() {                                    // null when there is no sound device
        object n = null, o = null; IDevice d = null;
        try {
            var id = typeof(IEndpointVolume).GUID; bool m; n = new DeviceEnumerator();
            if (((IDeviceEnumerator)n).GetDefaultAudioEndpoint(0, 1, out d) == 0 && d.Activate(ref id, 23, IntPtr.Zero, out o) == 0 && ((IEndpointVolume)o).GetMute(out m) == 0) return m;
        } catch (COMException) { } catch (InvalidCastException) { }
        finally { foreach (var c in new[] { o, d, n }) if (c != null) Marshal.ReleaseComObject(c); }
        return null;
    }

    // clicks normally fall through the cat; while Ctrl is down and the pointer is on her, she can be picked up
    protected override void OnMouseDown(MouseEventArgs e) { if (e.Button == MouseButtons.Left) lock (gate) { brain.Grumble = L("Put me down!", "Turunin aku!"); brain.Grab(); } }
    protected override void OnMouseUp(MouseEventArgs e) { lock (gate) brain.Release(); }
    protected override void OnMouseCaptureChanged(EventArgs e) { lock (gate) brain.Release(); }
    bool Reach(double x, double y, double u) { return Math.Abs(x - brain.X) < 90 * u && y < brain.Y + 8 * u && y > brain.Y - 185 * u; }

    volatile ToyWindow toyWin;
    public string ToyKind { get { var w = toyWin; return w == null ? "none" : w.Toy.Kind; } }
    public void PickToy(string kind) {                                  // the same toy again puts it away
        var was = toyWin; if (was != null && was.Toy.Kind == kind) kind = "none"; ToyWindow now = null;
        if (kind != "none") {
            var a = Screen.FromPoint(new Point((int)brain.X, (int)brain.Y - 20)).WorkingArea; double u = Math.Max(0.1, brain.U), side = brain.X < a.Left + a.Width / 2 ? 1 : -1;
            now = new ToyWindow(new Toy { Kind = kind, X = brain.X + side * 280 * u, Y = brain.Y - (kind == "yarn" ? 40 * u : 0), Tint = Wear.Tints[brain.Wear.Tint] });
        }
        lock (gate) { toyWin = now; brain.Toy = now == null ? null : now.Toy; }
        if (Program.Testing) { if (now != null) now.Dispose(); return; }
        if (was != null) was.Close(); if (now != null) now.Show();
    }

    void Loop() {
        Layer me = new Layer(), it = new Layer(); float made = 0; bool blank = false; ToyWindow shown = null; string drawn = ""; bool open = false; double looked = -1, carried = -1; Rectangle at = Rectangle.Empty; var ears = new Ears(); var held = new Native.PT(); bool mine = false; int keys = 0;
        var clock = Stopwatch.StartNew(); double last = 0;
        while (!quit) {
            try {
                var tw = toyWin; if (tw != shown) { shown = tw; drawn = ""; }
                if (hidden) {
                    if (!blank && me.G != null) { me.G.Clear(Color.Transparent); Put(me); if (tw != null && it.G != null) { it.G.Clear(Color.Transparent); it.Show(tw.Hwnd, tw.Toy.X, tw.Toy.Y); } blank = true; drawn = ""; }
                    clicked = false; wheeled = 0; Thread.Sleep(300); last = clock.Elapsed.TotalSeconds; continue;
                }
                blank = false;
                if (made != size) { made = size; lock (gate) brain.U = made * dpi / 0.8; me.Size((int)Math.Ceiling(Brain.Box * brain.U)); it.Size((int)Math.Ceiling(Toy.Box * brain.U)); drawn = ""; }
                Native.PT m; if (!Native.GetCursorPos(out m)) { m.X = (int)brain.X; m.Y = (int)brain.Y; }
                if (Trace != null) { var a = Screen.PrimaryScreen.WorkingArea; m.X = a.Left + a.Width / 2; m.Y = a.Top + a.Height / 2; if (mine) m = held; }
                double now = clock.Elapsed.TotalSeconds, dt = Math.Min(0.05, now - last); last = now; bool rest, asleep, inside;
                bool ctrl = Trace == null && Native.GetAsyncKeyState(0x11) < 0, grab = brain.Held || ctrl && Reach(m.X, m.Y, brain.U);
                if (grab != open) { open = grab; int ex = Native.GetWindowLong(hwnd, -20); Native.SetWindowLong(hwnd, -20, grab ? ex & ~0x20 : ex | 0x20); }   // outside the lock: this waits for the window thread
                var spot = new Point(m.X, m.Y); if (tw != null && !brain.Held && tw.Toy.Kind != "laser" && !brain.Focus) spot = new Point((int)tw.Toy.X, (int)tw.Toy.Y - 2); var area = Screen.FromPoint(spot).WorkingArea;
                // the pointer in her mouth is yours again as soon as the mouse moves
                bool yours = mine && Trace == null && (nudged || Math.Abs(m.X - held.X) + Math.Abs(m.Y - held.Y) > 6);
                // typing = there was input, but not from the mouse. Which key it was is never looked at.
                var input = new Native.LastInput { Size = 8 }; Native.GetLastInputInfo(ref input); if (ctrl) lastMouse = Environment.TickCount; int ahead = unchecked((int)input.Time - lastMouse); if (ahead <= 120) keys = 0; else if (keys < 5) keys++;
                bool typing = Trace == null && keys >= 5 && unchecked(Environment.TickCount - (int)input.Time) < 1500;
                bool heard = false; if (vibe) heard = ears.Feed(now, dt, wasMuted == true ? 0 : ears.Hear(now)); else ears.Playing = false;
                List<Roof> tops = null; if (now - looked > 0.4) { looked = now; tops = brain.Climb ? Roofs.Look() : new List<Roof>(); }
                long on = brain.Watching; Rectangle place = Rectangle.Empty; bool there = on != 0 && Roofs.Where(on, out place); if (on != 0 && place != at) { at = place; carried = now; }
                PointF? pull;
                lock (gate) {
                    if (tops != null) brain.Tops = tops; if (on != 0) brain.Track(on, there, place);
                    if (yours) brain.LetGo(); brain.Typing = typing; brain.Music = ears.Playing; if (heard) brain.Beat(); brain.Pressed = Trace == null && (Native.GetAsyncKeyState(1) < 0 || Native.GetAsyncKeyState(2) < 0);
                    bool c = clicked; int w = wheeled; clicked = false; wheeled = 0;
                    if (tw != null) lock (tw.Toy) { if (tw.Toy.Kind == "laser") { tw.Toy.X = m.X; tw.Toy.Y = m.Y; } else tw.Toy.Step(dt, brain.U, area); }
                    brain.Wait = ctrl && Math.Abs(m.X - brain.X) < 300 * brain.U && Math.Abs(m.Y - brain.Y) < 340 * brain.U; if (ctrl) w = 0;
                    brain.Step(dt, m.X, m.Y, c, w, area); brain.Paint(me.G); pull = brain.Pull; rest = brain.Resting; asleep = brain.State == "sleep"; inside = brain.State == "box";
                    if (Trace != null && traced != brain.State) { traced = brain.State; File.AppendAllText(Trace, now.ToString("0.0", CultureInfo.InvariantCulture) + " " + traced + "\r\n"); }
                }
                if (tw != null && tw.Hwnd != IntPtr.Zero) {             // the toy is only redrawn when something about it changed
                    var y = tw.Toy; string look = (int)y.X + "," + (int)y.Y + "," + y.Spin.ToString("0.00") + inside; var p = y.Middle(brain.U);
                    if (look != drawn) { drawn = look; y.Paint(it.G, brain.U, inside); it.Show(tw.Hwnd, p.X - it.Px / 2.0, p.Y - it.Px / 2.0); }
                    if (y.Moving || y.Kind == "laser") rest = asleep = false;
                }
                if (pull != null) { if (!mine) nudged = false; held.X = (int)Math.Round(pull.Value.X); held.Y = (int)Math.Round(pull.Value.Y); if (Trace == null) Native.SetCursorPos(held.X, held.Y); mine = true; } else if (mine && Trace == null) mine = false;
                if (now - carried < 0.5) rest = asleep = false;         // keep up with a window that is being moved
                Put(me);
                if (asleep) Thread.Sleep(75); else if (rest) Thread.Sleep(42); else if (Native.DwmFlush() != 0) Thread.Sleep(15);
            } catch (Exception e) { Log(e); Thread.Sleep(1000); }
        }
        me.Dispose(); it.Dispose();
    }
    void Put(Layer l) { l.Show(hwnd, brain.X - l.Px / 2.0, brain.Y - l.Px * Brain.Ground); }
    static void Log(Exception e) { try { File.WriteAllText(Path.Combine(Path.GetTempPath(), "deskmate-error.txt"), e.ToString()); } catch (IOException) { } }

    Release update; bool updating;
    void Say(string text) { Status = text; if (panel == null) tray.ShowBalloonTip(6000, "Deskmate", text, ToolTipIcon.None); }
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
    public static Version Current { get { var v = Assembly.GetExecutingAssembly().GetName().Version; return new Version(v.Major, v.Minor, v.Build); } }

    public static string ToyName(string k) { return k == "yarn" ? L("Yarn", "Bola benang") : k == "laser" ? L("Laser", "Laser") : k == "box" ? L("Box", "Kardus") : L("No toy", "Tanpa mainan"); }
    public static readonly string[] Foods = { "fish", "kibble", "milk" };
    public static string FoodName(string f) { return f == "fish" ? L("Fish", "Ikan") : f == "kibble" ? L("Kibble", "Makanan kering") : L("Milk", "Susu"); }
    void BuildMenu() {
        var m = tray.ContextMenuStrip.Items; m.Clear();
        var open = new ToolStripMenuItem(L("Open Deskmate", "Buka Deskmate")); open.Font = new Font(open.Font, FontStyle.Bold); open.Click += delegate { OpenPanel(); }; m.Add(open);
        Check(m, L("Nap", "Tidurkan"), Nap, b => Nap = b); 
        var feed = new ToolStripMenuItem(L("Feed", "Beri makan") + (hunger.On ? " (" + (int)Math.Ceiling(hunger.Full) + "%)" : "")); m.Add(feed);
        foreach (var f in Foods) { string food = f; var it = new ToolStripMenuItem(FoodName(f)); it.Click += delegate { Feed(food); }; feed.DropDownItems.Add(it); }
        var toys = new ToolStripMenuItem(L("Toys", "Mainan")); m.Add(toys);
        foreach (var k in Toy.Kinds) { string kind = k; var it = new ToolStripMenuItem(ToyName(k)) { Checked = ToyKind == k }; it.Click += delegate { PickToy(kind); }; toys.DropDownItems.Add(it); }
        m.Add(new ToolStripSeparator());
        Check(m, L("Follow my cursor", "Ikuti kursor saya"), brain.Follow, b => Follow = b);
        Check(m, L("React to clicks and scrolling", "Bereaksi ke klik dan scroll"), brain.React, b => React = b);
        Check(m, L("Climb on windows", "Panjat jendela"), brain.Climb, b => Climb = b);
        Check(m, L("Vibe to music", "Vibing saat ada lagu"), vibe, b => Vibe = b);
        Check(m, L("Steal my cursor", "Gigit kursor saya"), brain.Bite, b => Bite = b);
        Check(m, L("Sounds", "Suara"), sound, b => { SoundOn = b; if (b) Play("meow3"); });
        Check(m, L("Outline", "Garis tepi"), brain.Edge, b => Edge = b);
        m.Add(new ToolStripSeparator());
        var pomo = new ToolStripMenuItem(timers.Phase == null ? L("Start Pomodoro", "Mulai Pomodoro") : L("Stop Pomodoro", "Hentikan Pomodoro") + " (" + timers.Left + ")"); pomo.Click += delegate { if (timers.Phase == null) StartPomodoro(); else StopPomodoro(); }; m.Add(pomo);
        var len = new ToolStripMenuItem(L("Pomodoro length", "Durasi Pomodoro")); m.Add(len); var pairs = new List<int[]> { new[] { 15, 3 }, new[] { 25, 5 }, new[] { 50, 10 } };
        if (!pairs.Exists(p => p[0] == timers.FocusMin && p[1] == timers.RestMin)) pairs.Insert(0, new[] { timers.FocusMin, timers.RestMin });
        foreach (var p in pairs) {
            int f = p[0], r = p[1]; var it = new ToolStripMenuItem(L(f + " min focus, " + r + " min break", f + " menit fokus, " + r + " menit istirahat")) { Checked = f == timers.FocusMin && r == timers.RestMin };
            it.Click += delegate { SetPomodoro(f, r); }; len.DropDownItems.Add(it);
        }
        Every(m, L("Break reminder", "Pengingat istirahat"), timers.BreakEvery, SetBreak);
        Every(m, L("Water reminder", "Pengingat minum"), timers.WaterEvery, SetWater);
        m.Add(new ToolStripSeparator());
        var sub = new ToolStripMenuItem(L("Size", "Ukuran")); m.Add(sub);
        foreach (int n in new[] { 25, 50, 75, 100, 150 }) { float v = n * 0.006f; var it = new ToolStripMenuItem(n + "%") { Checked = Math.Abs(size - v) < 0.003 }; it.Click += delegate { CatSize = v; }; sub.DropDownItems.Add(it);
        }
        var coats = new ToolStripMenuItem(L("Colour", "Warna")); m.Add(coats);
        foreach (var c in Coat.All) { var pick = c; var it = new ToolStripMenuItem(L(c.En, c.In)) { Checked = Coat == c }; it.Click += delegate { Coat = pick; }; coats.DropDownItems.Add(it); }
        var lang = new ToolStripMenuItem("Language / Bahasa"); m.Add(lang);
        foreach (var c in new[] { "en", "id" }) { string code = c; var it = new ToolStripMenuItem(c == "en" ? "English" : "Indonesia") { Checked = L("en", "id") == c }; it.Click += delegate { SetLang(code); }; lang.DropDownItems.Add(it); }
        m.Add(new ToolStripSeparator());
        Check(m, L("Start with Windows", "Mulai saat Windows menyala"), AutoStart, b => AutoStart = b);
        var up = new ToolStripMenuItem(update != null ? L("Install update ", "Pasang update ") + update.Tag : L("Check for updates", "Cek update") + " (v" + Current + ")"); up.Click += delegate { CheckOrInstall(); }; m.Add(up);
        var q = new ToolStripMenuItem(L("Quit", "Keluar")); q.Click += delegate { Close(); }; m.Add(q);
    }
    static void Every(ToolStripItemCollection m, string text, int now, Action<int> set) {
        var top = new ToolStripMenuItem(text) { Checked = now > 0 }; m.Add(top); var all = new List<int> { 0, 15, 30, 45, 60, 90 }; if (!all.Contains(now)) { all.Add(now); all.Sort(); }
        foreach (int n in all) { int v = n; var it = new ToolStripMenuItem(n == 0 ? L("Off", "Mati") : L("Every " + n + " min", "Tiap " + n + " menit")) { Checked = n == now }; it.Click += delegate { set(v); }; top.DropDownItems.Add(it); }
    }
    static void Check(ToolStripItemCollection m, string text, bool on, Action<bool> set) { var it = new ToolStripMenuItem(text) { Checked = on, CheckOnClick = true }; it.CheckedChanged += delegate { set(it.Checked); }; m.Add(it); }

    protected override void OnFormClosed(FormClosedEventArgs e) { quit = true; slow.Stop(); SaveHunger(); OwnSounds.Stop("deskmate"); if (panel != null) panel.Close(); if (toyWin != null) toyWin.Close(); tray.Visible = false; tray.Dispose(); base.OnFormClosed(e); }
}

static class Program {
    public static bool Testing;
    [STAThread] static int Main(string[] a) {
        if (a.Length == 2 && a[0] == "--selftest") { Testing = true; return SelfTest(a[1]) + PanelTest(a[1]); }
        if (a.Length == 2 && a[0] == "--trace") CatWindow.Trace = a[1];
        CatWindow.Quiet = CatWindow.Trace != null || Array.IndexOf(a, "--tray") >= 0;
        bool first; using (var one = new Mutex(true, "Deskmate_SingleInstance", out first)) {
            if (!first) { EventWaitHandle other; if (!CatWindow.Quiet && EventWaitHandle.TryOpenExisting("Deskmate_Open", out other)) using (other) other.Set(); return 0; }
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
                    for (int j = 0; j < every; j++) { bool c = false; int w = 0; if (act != null) act(i * every + j); if (press == 1) c = true; if (press == 2) w = 1; press = 0; b.Step(1 / 60.0, mx, my, c, w, area); seen.Add(b.State); }
                    var s = Stopwatch.StartNew(); b.Paint(fg); fg.Flush(); ms += s.Elapsed.TotalMilliseconds; frames++;
                    if (save) sg.DrawImage(f, i * 150 - 35, row * 170 - 50, 220, 220);
                }
                if (save) row++;
            };
            strip(6, i => { if (i == 0) mx = 1100; }, true);            // run right
            strip(40, null, false); strip(5, i => { if (i == 0) { mx = 1050; my = 40; } }, true); strip(40, null, false);
            strip(6, i => { if (i == 0) { mx = 150; my = 350; } }, true); strip(14, i => mx = 150 + i % 2, false);
            strip(6, i => { if (i == 0) press = 1; }, true); strip(20, i => mx = 150 + i % 2, false);
            strip(6, i => { mx = b.X + (i % 2) * 14; my = b.Y - 65; }, true); strip(50, null, false);
            strip(6, i => { if (i == 0) press = 2; }, true); strip(30, null, false);
            strip(6, i => { if (i < 12) { mx = b.X + (i % 2 == 0 ? -60 : 60); my = b.Y - 110; } }, true); strip(30, null, false);
            b.Hug(); strip(12, null, true); for (int i = 0; i < 12; i++) strip(40, null, false);
            b.Edge = true; strip(8, null, true); sheet.Save(Path.Combine(dir, "selftest.png"), ImageFormat.Png);
            for (int i = 0; i < 60; i++) strip(6, q => { if (q == 0) { mx = 200 + (i * 397) % 900; my = 100 + (i * 211) % 500; } }, false);
        }
        using (var sheet = new Bitmap(5 * 345, 9 * 345)) using (var sg = Graphics.FromImage(sheet)) using (var f = new Bitmap(px, px, PixelFormat.Format32bppPArgb)) using (var fg = Graphics.FromImage(f)) {
            sg.Clear(Color.FromArgb(120, 150, 170)); var c = new Brain { X = 600, Y = 100, U = 0.75 }; mx = 600; my = 60; int r = 0; Action<double> run = s => { for (int i = 0; i < s * 60; i++) { c.Step(1 / 60.0, mx, my, false, 0, area); seen.Add(c.State); } };
            Action<double> show = gap => { for (int i = 0; i < 5; i++) { run(gap); c.Paint(fg); fg.Flush(); sg.DrawImage(f, i * 345, r * 345, 345, 345); } r++; };
            run(1); c.Tell("break", "Istirahat dulu! 5 menit", 8); show(0.8); run(9); c.Tell("drink", "Jangan lupa minum!", 7); show(0.9); run(9);
            c.Meter = true; c.Full = 0.7; c.Tell("eat", "Nyam!", 6); show(0.9); run(8); c.Full = 0.1; c.Tell("hungry", "Aku lapar!", 6); show(0.5); run(8); c.Food = "kibble"; c.Act("eat", null); show(0.6); c.Act("tail", null); show(0.12); c.Act("roll", null); show(0.11); run(3);
            c.Focus = true; c.Tell("wave", "Waktunya fokus! 25 menit", 4); show(0.9); run(8); mx = 100; my = 100; show(0.31); if (c.State != "work") seen.Add("LEFT WORK"); c.Focus = false; run(3); if (c.State == "work") seen.Add("STUCK AT WORK");
            sheet.Save(Path.Combine(dir, "selftest-reminders.png"), ImageFormat.Png);
        }
        string coats = "";
        using (var sheet = new Bitmap(10 * 170, Coat.All.Length * 170)) using (var sg = Graphics.FromImage(sheet)) using (var f = new Bitmap(px, px, PixelFormat.Format32bppPArgb)) using (var fg = Graphics.FromImage(f)) {
            int r = 0; foreach (var coat in Coat.All) {                 // every coat in ten poses
                using (var bg = new SolidBrush(coat.Stage)) sg.FillRectangle(bg, 0, r * 170, 1700, 170); int i = 0; double spent = 0;
                foreach (var act in new[] { "sit", "side", "run", "back", "wave", "startled", "sleep", "hug", "drink", "work" }) {
                    bool go = act == "side" || act == "run" || act == "back"; var c = new Brain { X = 600, Y = act == "back" ? 600 : 400, U = 0.75, Coat = coat, Follow = go, Edge = act == "wave" }; if (!go) c.Act(act, null);
                    for (int j = 0; j < (act == "startled" ? 14 : act == "side" ? 9 : act == "run" ? 40 : 30); j++) c.Step(1 / 60.0, act == "side" ? 820 : go && act == "run" ? 1200 : 600, act == "back" ? 60 : 260, false, 0, area);
                    var w = Stopwatch.StartNew(); c.Paint(fg); fg.Flush(); spent += w.Elapsed.TotalMilliseconds; sg.DrawImage(f, i++ * 170 - 45, r * 170 - 75, 260, 260);
                }
                coats += coat.Id + " " + (spent / 10).ToString("0.0", CultureInfo.InvariantCulture) + " ms, "; r++;
            }
            sheet.Save(Path.Combine(dir, "selftest-coats.png"), ImageFormat.Png);
        }
        using (var sheet = new Bitmap(8 * 200, 4 * 200)) using (var sg = Graphics.FromImage(sheet)) using (var f = new Bitmap(px, px, PixelFormat.Format32bppPArgb)) using (var fg = Graphics.FromImage(f)) {
            sg.Clear(Color.FromArgb(205, 220, 225)); int i = 0; var looks = new List<Wear>(); foreach (var h in Wear.Heads) looks.Add(new Wear { Head = h, Tint = looks.Count, Neck = Wear.Necks[looks.Count % 4], Face = Wear.Faces[looks.Count % 4] }); looks.Add(new Wear { Face = "hearts", Neck = "scarf", Tint = 6 }); looks.Add(new Wear { Head = "crown", Face = "shades", Neck = "bowtie", Tint = 5 });
            foreach (var act in new[] { "sit", "side", "back", "sleep" }) foreach (var w in looks) {      // accessories from the front, the side, behind and asleep
                bool go = act == "side" || act == "back"; var c = new Brain { X = 600, Y = act == "back" ? 600 : 400, U = 0.75, Coat = Coat.All[i % Coat.All.Length], Wear = w, Follow = go, Edge = i % 5 == 1 }; if (!go) c.Act(act, null);
                for (int j = 0; j < (act == "side" ? 9 : 30); j++) c.Step(1 / 60.0, act == "side" ? 820 : 600, act == "back" ? 60 : 260, false, 0, area); c.Paint(fg); fg.Flush(); sg.DrawImage(f, i % 8 * 200 - 45, i / 8 * 200 - 65, 290, 290); i++;
            }
            sheet.Save(Path.Combine(dir, "selftest-wear.png"), ImageFormat.Png);
        }
        bool fed; { var h = new Hunger { Full = 31 }; int asks = 0; for (int i = 0; i < 1800; i++) if (h.Tick(1, 0, false)) asks++; bool drops = h.Hungry && asks == 2; double was = h.Full; h.Tick(5, 100, false); fed = drops && h.Full == was && h.Eat("fish") && !h.Hungry && h.Eat("fish") && !h.Eat("milk"); h.Full = 0; h.On = false; fed &= !h.Tick(1, 0, false) && !h.Hungry; }
        { var z = new Brain { X = 600, Y = 400, U = 0.75 }; for (int i = 0; i < 90; i++) z.Step(1 / 60.0, 600, 300, false, 0, area); double from = z.X; z.Step(1 / 60.0, 600, 300, false, 1, area); double far = 0; bool rolled = z.State == "roll"; for (int i = 0; i < 30; i++) { z.Step(1 / 60.0, 600, 300, false, 0, area); far = Math.Max(far, Math.Abs(z.X - from)); } fed &= rolled && far < 1; }
        string held = ""; using (var sheet = new Bitmap(8 * 220, 2 * 300)) using (var sg = Graphics.FromImage(sheet)) using (var f = new Bitmap(px, px, PixelFormat.Format32bppPArgb)) using (var fg = Graphics.FromImage(f)) {
            sg.Clear(Color.FromArgb(205, 220, 225)); var c = new Brain { X = 600, Y = 400, U = 0.75, Coat = Coat.All[1] }; double cx = 600, cy = 310; int shot = 0; var states = new List<string>(); bool nan = false;
            Action<int> go = n => { for (int i = 0; i < n; i++) { c.Step(1 / 60.0, cx, cy, false, 0, area); if (double.IsNaN(c.X + c.Y)) nan = true; if (states.Count == 0 || states[states.Count - 1] != c.State) states.Add(c.State); } };
            Action snap = () => { c.Paint(fg); fg.Flush(); sg.SetClip(new Rectangle(shot % 8 * 220, shot / 8 * 300, 218, 298)); sg.DrawImage(f, shot % 8 * 220 - 62, shot / 8 * 300 - 20, px, px); sg.ResetClip(); shot++; };
            go(60); c.Wait = true; go(20); bool waits = c.State == "sit"; c.Wait = false; c.Grab(); go(10); snap(); for (int i = 0; i < 4; i++) { for (int j = 0; j < 14; j++) { cx += i % 2 == 0 ? 16 : -16; go(1); } snap(); } bool near = Math.Abs(c.X - cx) < 60; go(150); snap(); go(60); snap(); go(20); snap();
            cx = 300; go(40); double x0 = c.X; for (int j = 0; j < 12; j++) { cx += 22; go(1); } c.Release(); go(4); snap(); go(12); snap(); go(14); snap(); go(8); snap(); double flew = c.X - x0; go(200); snap();
            c.Grab(); cy = 675; go(40); snap(); bool floor = c.Y <= 680; c.Release(); go(60); c.Coat = Coat.All[0]; c.Grab(); cy = 300; go(290); snap(); c.Release(); go(40); c.Coat = Coat.All[4]; c.Grab(); go(290); snap(); c.Release(); go(300);
            bool ok = waits && near && floor && !nan && flew > 250 && states.Contains("fall") && (states.Contains("land") || states.Contains("dizzy")) && c.State != "held" && c.State != "fall"; held = ok ? "ok" : "WRONG waits " + waits + " near " + near + " floor " + floor + " flew " + (int)flew + " " + string.Join(">", states);
            sheet.Save(Path.Combine(dir, "selftest-held.png"), ImageFormat.Png);
        }
        string habits = ""; using (var sheet = new Bitmap(8 * 220, 2 * 300)) using (var sg = Graphics.FromImage(sheet)) using (var f = new Bitmap(px, px, PixelFormat.Format32bppPArgb)) using (var fg = Graphics.FromImage(f)) {
            sg.Clear(Color.FromArgb(205, 220, 225)); int shot = 0; double cx = 640, cy = 300, u = 0.75; var c = new Brain { X = 600, Y = 420, U = u, Climb = false, Bite = false, Coat = Coat.All[1] };
            Action<double> run = s => { for (int i = 0; i < s * 60; i++) { c.Step(1 / 60.0, cx, cy, false, 0, area); if (c.Pull != null) { cx = c.Pull.Value.X; cy = c.Pull.Value.Y; } } };
            Action snap = () => { c.Paint(fg); fg.Flush(); float ox = shot % 8 * 220, oy = shot / 8 * 300; sg.SetClip(new RectangleF(ox, oy, 218, 298)); sg.DrawImage(f, ox - 62, oy - 20, px, px); float ax = (float)(ox + 110 + cx - c.X), ay = (float)(oy - 20 + px * Brain.Ground + cy - c.Y); var arrow = new[] { new PointF(ax, ay), new PointF(ax, ay + 17), new PointF(ax + 4, ay + 13), new PointF(ax + 7, ay + 19), new PointF(ax + 10, ay + 18), new PointF(ax + 7, ay + 12), new PointF(ax + 12, ay + 12) }; sg.FillPolygon(Brushes.White, arrow); sg.DrawPolygon(Pens.Black, arrow); sg.ResetClip(); shot++; };
            Func<bool> corner = () => c.Y > 660 && (c.X < 90 || c.X > 1190);
            run(1.5); bool aside = !corner(); run(7); aside &= corner(); cx = 500; run(0.1); cx = 540; run(4 / 3.0); aside &= !corner(); run(0.5); cx = 560; for (int i = 0; i < 240; i++) { cx += i % 2 * 2 - 1; c.Typing = true; run(1 / 60.0); } aside &= corner(); cx = 300; c.Typing = false; run(0.2); cx = 340; run(1); aside &= !corner();
            cx = 640; cy = 300; run(0.2); c.Bite = true; double hx = cx, hy = cy; bool took = false; for (int i = 0; i < 900 && !took; i++) { run(1 / 60.0); took = c.Carrying; } double most = 0; for (int i = 0; i < 1200 && c.Carrying; i++) { if (i % 45 == 20 && shot < 8) snap(); run(1 / 60.0); most = Math.Max(most, Math.Abs(cx - hx)); } bool bite = took && most > 150 && !c.Carrying && Math.Abs(cx - hx) < 1 && Math.Abs(cy - hy) < 1; run(5); bite &= corner();
            c = new Brain { X = 600, Y = 420, U = u, Climb = false, Coat = Coat.All[2] }; cx = 640; cy = 300; for (int i = 0; i < 1500 && !c.Carrying; i++) run(1 / 60.0); run(0.5); c.LetGo(); bite &= !c.Carrying && c.Pull == null; run(1); bite &= c.Pull == null;
            shot = 8; c.Bite = false; c.Music = true; run(9); bool vibe = c.State == "vibe" && corner(); for (int i = 0; i < 6; i++) { run(0.21); if (i == 3) c.Coat = Coat.All[0]; if (i == 5) c.Coat = Coat.All[4]; if (i == 2) c.Beat(); snap(); } run(30); vibe &= c.State == "vibe" || c.State == "pet"; c.Music = false; run(1); vibe &= c.State != "vibe"; c.Focus = true; c.Music = true; run(9); vibe &= c.State == "work"; snap(); 
            var ears = new Ears(); int beats = 0; bool ping = false; for (int i = 0; i < 60; i++) { ears.Feed(i / 60.0, 1 / 60.0, 0.5); } for (int i = 60; i < 240; i++) ears.Feed(i / 60.0, 1 / 60.0, 0); ping = !ears.Playing; for (int i = 240; i < 1440; i++) if (ears.Feed(i / 60.0, 1 / 60.0, i % 30 < 6 ? 0.6 : 0.25)) beats++; vibe &= ping && ears.Playing && beats > 25 && beats < 40; for (int i = 1440; i < 1560; i++) ears.Feed(i / 60.0, 1 / 60.0, 0); vibe &= !ears.Playing;
            var tiny = new Brain { X = 600, Y = 420, U = 0.19, Climb = false }; for (int i = 0; i < 60; i++) tiny.Step(1 / 60.0, 600, 390, false, 0, area); tiny.Tell("break", "Istirahat dulu! 5 menit", 8); for (int i = 0; i < 60; i++) tiny.Step(1 / 60.0, 600, 390, false, 0, area); int tp = (int)Math.Ceiling(Brain.Box * 0.19); using (var tb = new Bitmap(tp, tp, PixelFormat.Format32bppPArgb)) using (var tg = Graphics.FromImage(tb)) { tiny.Paint(tg); tg.Flush(); sg.DrawImage(tb, 7 * 220 + 40, 400, tp, tp); }
            habits = aside && bite && vibe ? "ok" : "WRONG aside " + aside + " bite " + bite + " (took " + took + ", " + (int)most + " px, " + (int)(cx - hx) + ") vibe " + vibe + " beats " + beats + " " + c.State; sheet.Save(Path.Combine(dir, "selftest-habits.png"), ImageFormat.Png);
        }
        string climb = ""; using (var sheet = new Bitmap(8 * 300, 2 * 330)) using (var sg = Graphics.FromImage(sheet)) using (var f = new Bitmap(px, px, PixelFormat.Format32bppPArgb)) using (var fg = Graphics.FromImage(f)) {
            sg.Clear(Color.FromArgb(205, 220, 225)); var win = new Rectangle(600, 260, 420, 300); var areas = new List<Rectangle> { area }; int shot = 0; bool nan = false; var states = new List<string>(); double cx = 300, cy = 300;
            var c = new Brain { X = 300, Y = 420, U = 0.75, ClimbIn = 0.5, Coat = Coat.All[2] };
            Func<List<KeyValuePair<long, Rectangle>>> list = () => new List<KeyValuePair<long, Rectangle>> { new KeyValuePair<long, Rectangle>(7, win) }; Action look = () => c.Tops = Roofs.Tops(list(), new HashSet<long>(), areas); look();
            Action<int> go = n => { for (int i = 0; i < n; i++) { if (i % 24 == 0 && c.Tops.Count > 0) look(); if (c.Watching != 0) c.Track(7, c.Tops.Count > 0, win); c.Step(1 / 60.0, cx, cy, false, 0, area); if (double.IsNaN(c.X + c.Y)) nan = true; if (states.Count == 0 || states[states.Count - 1] != c.State) states.Add(c.State); } };
            Action snap = () => { c.Paint(fg); fg.Flush(); float ox = shot % 8 * 300, oy = shot / 8 * 330; sg.SetClip(new RectangleF(ox, oy, 298, 328)); if (c.Tops.Count > 0) { float wx = (float)(ox + 150 + win.X - c.X), wy = (float)(oy + 220 + win.Y - c.Y); sg.FillRectangle(Brushes.White, wx, wy, win.Width, win.Height); sg.FillRectangle(Brushes.SteelBlue, wx, wy, win.Width, 24); } sg.DrawImage(f, (float)(ox + 150 - px / 2.0), (float)(oy + 220 - px * Brain.Ground), px, px); sg.ResetClip(); shot++; };
            Func<string, bool> until = s => { for (int i = 0; i < 900 && c.State != s; i++) go(1); return c.State == s; };
            bool climbed = until("chase"); go(20); snap(); climbed &= until("climb"); go(12); snap(); go(20); snap(); climbed &= until("leap"); go(12); snap(); climbed &= until("land") && c.Up && c.Y == 260; go(60); snap();
            double x0 = c.X; bool rode = true; for (int i = 0; i < 60; i++) { win.X -= 4; win.Y += 1; go(1); rode &= c.Up && Math.Abs(c.X - (x0 - 4 * (i + 1))) < 0.01 && c.Y == win.Y; } win = new Rectangle(win.X, win.Y, 300, 300); go(3); rode &= c.Up && c.X <= win.Right; snap();
            cx = 1200; cy = 640; go(200); bool stays = c.Up; go(60 * 20); snap(); stays &= c.Up; cx = 1190; for (int i = 0; i < 60 * 40 && c.Up; i++) { cx = 1190 + i % 2 * 5; go(1); } bool left = !c.Up && until("chase");
            go(120); c.Grab(); cx = win.X + 150; cy = win.Y - 150; go(60); c.Release(); go(40); bool put = c.Up && c.Y == win.Y; snap();
            c.Tops.Clear(); go(5); bool fell = c.State == "drop" && !c.Up; go(8); snap(); double y0 = win.Y; go(60); fell &= c.Y > y0 + 100 && !c.Up; snap();
            var o = new Brain { X = 300, Y = 420, U = 0.75, ClimbIn = 0, Climb = false }; o.Tops = Roofs.Tops(list(), new HashSet<long>(), areas); for (int i = 0; i < 1200; i++) o.Step(1 / 60.0, 300, 300, false, 0, area); bool off = !o.Up;
            var hid = Roofs.Tops(new List<KeyValuePair<long, Rectangle>> { new KeyValuePair<long, Rectangle>(1, new Rectangle(500, 100, 200, 400)), new KeyValuePair<long, Rectangle>(2, new Rectangle(400, 300, 600, 300)), new KeyValuePair<long, Rectangle>(3, area) }, new HashSet<long> { 3 }, areas).FindAll(w => w.Id == 2); bool cut = hid.Count == 2 && hid[0].R == 500 && hid[1].L == 700;
            bool ok = climbed && rode && stays && left && put && fell && off && cut && !nan; climb = ok ? "ok" : "WRONG climbed " + climbed + " rode " + rode + " stays " + stays + " left " + left + " put " + put + " fell " + fell + " off " + off + " cut " + cut + " " + string.Join(">", states);
            sheet.Save(Path.Combine(dir, "selftest-climb.png"), ImageFormat.Png);
        }
        string toys = ""; using (var sheet = new Bitmap(8 * 300, 4 * 240)) using (var sg = Graphics.FromImage(sheet)) using (var f = new Bitmap(px, px, PixelFormat.Format32bppPArgb)) using (var fg = Graphics.FromImage(f)) using (var tb = new Bitmap(173, 173, PixelFormat.Format32bppPArgb)) using (var tg = Graphics.FromImage(tb)) {
            sg.Clear(Color.FromArgb(205, 220, 225)); int row2 = 0;
            foreach (var kind in new[] { "yarn", "laser", "box", "drag" }) {
                var ty = new Toy { Kind = kind == "drag" ? "box" : kind, X = 800, Y = 420, Tint = Wear.Tints[0] }; var c = new Brain { X = 300, Y = 420, U = 0.75, Coat = Coat.All[row2 + 1] }; double cx = 500, cy = 200; bool nan = false, carried = true;
                var states = new HashSet<string>(); int shot = 0; c.Step(0.016, cx, cy, false, 0, area); c.Toy = ty;
                for (int i = 0; i < 60 * 24; i++) {
                    if (kind == "laser") { if (i % 100 == 0) { cx = 200 + i * 7 % 900; cy = 150 + i * 3 % 400; } ty.X = cx; ty.Y = cy; }
                    if (kind == "drag" && i > 300 && i < 500) ty.Grab(800 - (i - 300) * 2, 420 - (i - 300)); if (kind == "drag" && i == 500) ty.Drop();
                    ty.Step(1 / 60.0, c.U, area); c.Step(1 / 60.0, cx, cy, false, 0, area); states.Add(c.State); if (double.IsNaN(c.X + c.Y + ty.X + ty.Y) || ty.X < 0 || ty.X > 1280 || ty.Y < 0 || ty.Y > 680) nan = true; if (kind == "drag" && i > 320 && c.State == "box" && Math.Abs(c.X - ty.X) > 1) carried = false;
                    if (shot < 8 && i == (kind == "yarn" ? 62 : kind == "laser" ? 20 : kind == "box" ? 45 : 330) + shot * (kind == "drag" ? 40 : kind == "box" ? 14 : 13)) {
                        double mid = (c.X + ty.X) / 2; float ox = shot * 300 + 150, oy = row2 * 240 + 205; double gy = Math.Max(c.Y, ty.Y); c.Paint(fg); fg.Flush(); ty.Paint(tg, c.U, c.State == "box"); tg.Flush(); var p = ty.Middle(c.U);
                        sg.SetClip(new Rectangle(shot * 300, row2 * 240, 298, 238)); sg.DrawImage(tb, (float)(ox + p.X - mid - 86), (float)(oy + p.Y - gy - 86), 173, 173); sg.DrawImage(f, (float)(ox + c.X - mid - px / 2.0), (float)(oy + c.Y - gy - px * Brain.Ground), px, px); sg.ResetClip(); shot++;
                    }
                }
                bool ok = !nan && carried && (kind == "yarn" ? c.Kicks >= 7 : kind == "laser" ? states.Contains("leap") : c.State == "box"); c.Toy = null; for (int i = 0; i < 90; i++) c.Step(1 / 60.0, cx, cy, false, 0, area); ok &= c.State != "box"; toys += kind + (ok ? " ok, " : " WRONG (" + c.Kicks + " kicks, " + c.State + "), "); row2++;
            }
            sheet.Save(Path.Combine(dir, "selftest-toys.png"), ImageFormat.Png);
        }
        string timing = ""; { var q = new Reminders { BreakEvery = 10, WaterEvery = 15 }; Action<int, double> pass = (min, idle) => { for (int i = 1; i <= min * 60; i++) foreach (var e in q.Tick(1, idle)) timing += e + "@" + i / 60 + " "; timing += "| "; };
            pass(30, 0); pass(9, 0); pass(6, 400); pass(9, 0); q.Start(); pass(31, 0); }
        bool timed = timing == "break@10 water@15 break@20 break@30 water@30 | | | | water@6 water@21 rest@25 focus@30 | ";
        var need = new[] { "work", "break", "drink", "roll", "eat", "hungry", "chase", "sit", "startled", "pet", "tail", "dizzy", "hug", "sleep", "wave", "crouch", "leap", "land" }; var miss = new List<string>(); foreach (var n in need) if (!seen.Contains(n)) miss.Add(n);
        bool sane = !double.IsNaN(b.X) && !double.IsNaN(b.Y) && b.X > 0 && b.X < 1280 && b.Y > 0 && b.Y <= 680 && timed && fed && !toys.Contains("WRONG") && held == "ok" && climb == "ok" && habits == "ok" && !seen.Contains("LEFT WORK") && !seen.Contains("STUCK AT WORK");
        File.WriteAllText(Path.Combine(dir, "selftest.txt"), "missing: " + string.Join(", ", miss) + "\r\ntimers " + (timed ? "ok" : "WRONG") + ": " + timing + "\r\nhunger and rolling ok: " + fed + "\r\npicked up: " + held + "\r\ncorner, bite and music: " + habits + "\r\nclimbing: " + climb + "\r\ntoys: " + toys + "\r\nchecks ok: " + sane + "\r\nms per drawn frame: " + (ms / frames).ToString("0.00", CultureInfo.InvariantCulture) + "\r\ncoats: " + coats + "\r\nWindows mute reads as: " + (CatWindow.ReadMute().HasValue ? CatWindow.ReadMute().ToString() : "unavailable") + "\r\nseen: " + string.Join(", ", seen));
        return miss.Count == 0 && sane ? 0 : 1;
    }
    static int press;

    // draws every tab of the window off screen in both languages, then presses every control; nothing is saved and the registry is left alone
    static int PanelTest(string dir) {
        Native.SetProcessDPIAware(); string log = ""; int bad = 0; var pressed = new HashSet<string>();
        using (var cat = new CatWindow()) foreach (var lang in new[] { "en", "id" }) using (var p = new Panel(cat, 1)) {
            cat.SetLang(lang); p.ClientSize = new Size(1040, 640);
            Action<string> draw = name => { using (var b = new Bitmap(p.ClientSize.Width, p.ClientSize.Height)) using (var g = Graphics.FromImage(b)) { p.Render(g, true); if (name != null) b.Save(Path.Combine(dir, "window-" + lang + "-" + name + ".png"), ImageFormat.Png); } };
            foreach (var tab in new[] { "react", "style", "sounds", "focus", "options" }) {
                p.Tab = tab; for (int i = 0; i < 70; i++) p.Live(1 / 60.0); draw(tab);
                foreach (var id in p.Ids) {
                    if (id == "quit" || id.StartsWith("tab:") || id.StartsWith("lang:")) continue;
                    try { p.Press(id); pressed.Add(id); for (int i = 0; i < 20; i++) p.Live(1 / 60.0); draw(null); } catch (Exception e) { bad = 1; log += id + ": " + e.Message + "\r\n"; }
                }
                cat.CatSize = 0.6f; cat.SetVolume(50, true); if (cat.Nap) cat.Nap = false; if (cat.Timers.Phase != null) cat.StopPomodoro();
            }
        }
        var n = new Brain { X = 300, Y = 400, U = 0.75 }; var area = new Rectangle(0, 0, 1280, 680); for (int i = 0; i < 60; i++) n.Step(1 / 60.0, 300, 300, false, 0, area);
        n.Nap = true; bool slept = true; for (int i = 0; i < 600; i++) { n.Step(1 / 60.0, 200 + i, 300, i % 50 == 0, 0, area); if (i > 300 && n.State != "sleep") slept = false; } n.Nap = false; for (int i = 0; i < 60; i++) n.Step(1 / 60.0, 900, 300, false, 0, area);
        if (!slept || n.State != "chase") { bad = 1; log += "nap: " + slept + " " + n.State + "\r\n"; }
        File.AppendAllText(Path.Combine(dir, "selftest.txt"), "\r\nwindow: " + pressed.Count + " controls pressed, " + (bad == 0 ? "ok" : "FAILED\r\n" + log)); return bad;
    }
}
