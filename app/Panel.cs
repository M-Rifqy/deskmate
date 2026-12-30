// The Deskmate window: a live preview of the cat plus every setting. One painted surface; each control registers a Zone while it is drawn.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.Runtime.InteropServices;
using System.Windows.Forms;

class Zone { public string Id; public RectangleF R; public Action Do; public Action<double> Drag; public Action<int> Nudge; public Action Drop; }

class Panel : Form {
    static readonly Color Back = Color.FromArgb(27, 26, 31), Card = Color.FromArgb(39, 37, 45), Lift = Color.FromArgb(56, 53, 64), Text1 = Color.FromArgb(245, 242, 236), Text2 = Color.FromArgb(176, 170, 184),
        Sun = Color.FromArgb(244, 196, 92), Ink = Color.FromArgb(30, 24, 12), Cream = Color.FromArgb(250, 231, 188);
    const float Side = 372, Gap = 16, Bar = 64;

    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int attr, ref int v, int size);

    readonly CatWindow cat; readonly float k; readonly Timer beat = new Timer { Interval = 33 }; readonly Stopwatch clock = Stopwatch.StartNew(); double last, workUntil;
    readonly List<Zone> zones = new List<Zone>(); string hover, focus, down, sign = ""; bool keys; Point at = new Point(-9999, -9999);
    public string Tab = "react"; string shown = "wave";
    readonly Brain pet = new Brain { X = 0, Y = 0, Follow = false }; Bitmap frame, scene; Coat sceneCoat; Graphics fg;
    readonly Dictionary<string, Bitmap> thumbs = new Dictionary<string, Bitmap>(); readonly Dictionary<string, Font> fonts = new Dictionary<string, Font>();
    static string L(string en, string id) { return CatWindow.L(en, id); }

    public Panel(CatWindow cat, float dpi) {
        this.cat = cat; k = dpi; Text = "Deskmate"; Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); AutoScaleMode = AutoScaleMode.None; BackColor = Back; DoubleBuffered = true; ResizeRedraw = true; KeyPreview = true;
        var room = Screen.FromPoint(Cursor.Position).WorkingArea; StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size((int)Math.Min(1040 * k, room.Width - 40), (int)Math.Min(640 * k, room.Height - 60)); MinimumSize = new Size((int)Math.Min(860 * k, room.Width), (int)Math.Min(640 * k, room.Height));
        pet.Sound = cat.Play; pet.Hello();
        beat.Tick += delegate { Beat(); }; beat.Start();
    }
    protected override void OnHandleCreated(EventArgs e) { base.OnHandleCreated(e); int on = 1; DwmSetWindowAttribute(Handle, 20, ref on, 4); }   // dark title bar
    protected override void Dispose(bool all) {
        if (all) { beat.Dispose(); if (fg != null) { fg.Dispose(); frame.Dispose(); } if (scene != null) scene.Dispose(); foreach (var b in thumbs.Values) b.Dispose(); foreach (var f in fonts.Values) f.Dispose(); }
        base.Dispose(all);
    }

    // ---- layout, in units of 1/96 inch ----
    float W { get { return ClientSize.Width / k; } }
    float H { get { return ClientSize.Height / k; } }
    RectangleF Stage { get { return new RectangleF(Gap, Gap, W - Side - Gap * 3, H - Bar - Gap * 3); } }
    double Unit { get { var s = Stage; return Math.Max(0.2, Math.Min(s.Height / 385, s.Width / 400)); } }
    PointF Foot { get { var s = Stage; return new PointF(s.X + s.Width / 2, s.Y + s.Height * 0.79f); } }

    void Beat() {
        if (!Visible || WindowState == FormWindowState.Minimized) { last = clock.Elapsed.TotalSeconds; return; }
        beat.Interval = pet.Resting || pet.State == "sleep" ? 80 : Form.ActiveForm == this ? 33 : 50;
        double now = clock.Elapsed.TotalSeconds; Live(Math.Min(0.1, now - last)); last = now;
        var s = Stage; Invalidate(new Rectangle((int)(s.X * k), (int)(s.Y * k), (int)(s.Width * k) + 1, (int)(s.Height * k) + 1));
        string was = sign; sign = cat.Doing + cat.Coat.Id + cat.Follow + cat.React + cat.Edge + cat.SoundOn + cat.Volume + cat.CatSize + cat.Nap + cat.Timers.Phase + cat.Timers.Left + cat.Status + L("e", "i"); if (was != sign) Invalidate();
    }
    public void Live(double dt) {                                       // the preview cat looks at the pointer and can be petted; she stays on her spot
        pet.U = Unit * k; pet.Edge = cat.Edge; pet.Coat = cat.Coat; pet.X = Foot.X * k; pet.Y = Foot.Y * k; if (workUntil > 0 && clock.Elapsed.TotalSeconds > workUntil) { workUntil = 0; pet.Focus = false; }
        var p = down == null && IsHandleCreated && Visible ? PointToClient(Cursor.Position) : at; var s = Stage;
        var room = new Rectangle((int)(s.X * k), (int)(s.Y * k), (int)(s.Width * k), (int)(s.Height * k)); int n = (int)Math.Ceiling(dt / 0.034); for (int i = 0; i < n; i++) pet.Step(dt / n, p.X, p.Y, false, false, room);
    }
    public void Try(string act) { shown = act; workUntil = act == "work" ? clock.Elapsed.TotalSeconds + 6 : 0; pet.Act(act, act == "drink" ? L("Stay hydrated!", "Jangan lupa minum!") : null); Invalidate(); }

    // ---- input ----
    Zone Hit(Point p) { for (int i = zones.Count - 1; i >= 0; i--) if (zones[i].R.Contains(p.X / k, p.Y / k)) return zones[i]; return null; }
    Zone Find(string id) { return zones.Find(z => z.Id == id); }
    static double Along(Zone z, float x) { return Math.Max(0, Math.Min(1, (x - z.R.X - 10) / (z.R.Width - 20))); }
    protected override void OnMouseMove(MouseEventArgs e) {
        at = e.Location; var d = down == null ? null : Find(down); if (d != null && d.Drag != null) { d.Drag(Along(d, e.X / k)); Invalidate(); return; }
        var z = Hit(e.Location); string id = z == null ? null : z.Id; if (id != hover) { hover = id; Cursor = id == null ? Cursors.Default : Cursors.Hand; Invalidate(); }
    }
    protected override void OnMouseLeave(EventArgs e) { if (hover != null) { hover = null; Invalidate(); } }
    protected override void OnMouseDown(MouseEventArgs e) {
        if (e.Button != MouseButtons.Left) return; keys = false; var z = Hit(e.Location);
        if (z == null) { if (Stage.Contains(e.X / k, e.Y / k)) Try("startled"); return; }
        down = focus = z.Id; if (z.Drag != null) z.Drag(Along(z, e.X / k)); Invalidate();
    }
    protected override void OnMouseUp(MouseEventArgs e) {
        var d = down == null ? null : Find(down); down = null; if (d == null || e.Button != MouseButtons.Left) return;
        if (d.Drop != null) d.Drop(); else if (d.Do != null && d.R.Contains(e.X / k, e.Y / k)) d.Do(); Invalidate();
    }
    protected override void OnMouseWheel(MouseEventArgs e) { if (Stage.Contains(e.X / k, e.Y / k) && pet.State != "tail") Try("tail"); }
    protected override bool ProcessCmdKey(ref Message m, Keys key) {
        int at = zones.FindIndex(q => q.Id == focus), n = zones.Count; var z = at < 0 ? null : zones[at];
        if (key == Keys.Escape) { Close(); return true; }
        if (n > 0 && (key == Keys.Tab || key == (Keys.Tab | Keys.Shift))) { focus = zones[key == Keys.Tab ? (at + 1) % n : (Math.Max(at, 0) + n - 1) % n].Id; keys = true; Invalidate(); return true; }
        if (z != null && z.Do != null && (key == Keys.Space || key == Keys.Enter)) { z.Do(); keys = true; Invalidate(); return true; }
        if (z != null && z.Nudge != null && (key == Keys.Left || key == Keys.Right)) { z.Nudge(key == Keys.Left ? -1 : 1); keys = true; Invalidate(); return true; }
        return base.ProcessCmdKey(ref m, key);
    }
    public List<string> Ids { get { return zones.ConvertAll(z => z.Id); } }   // for the self-test
    public void Press(string id) { var z = Find(id); if (z.Do != null) z.Do(); if (z.Drag != null) z.Drag(0.8); if (z.Drop != null) z.Drop(); }

    // ---- drawing ----
    protected override void OnPaint(PaintEventArgs e) {
        var s = Stage; var stage = new RectangleF(s.X * k, s.Y * k, s.Width * k + 1, s.Height * k + 1); Render(e.Graphics, zones.Count == 0 || !stage.Contains(e.ClipRectangle));
    }
    public void Render(Graphics g, bool all) {
        g.SmoothingMode = SmoothingMode.AntiAlias; g.PixelOffsetMode = PixelOffsetMode.HighQuality; g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit; g.ScaleTransform(k, k);
        if (all) { g.Clear(Back); zones.Clear(); }
        DrawStage(g, all); if (!all) return;
        DrawBar(g);
        float x = W - Side - Gap; Tabs(g, x);
        if (Tab == "react") Reactions(g, x, 76); else if (Tab == "focus") FocusTab(g, x, 76); else Options(g, x, 76);
        if (keys) { var z = Find(focus); if (z != null) using (var p = Round(RectangleF.Inflate(z.R, 2, 2), 11)) using (var pen = new Pen(Text1, 2)) g.DrawPath(pen, p); }
    }

    void DrawStage(Graphics g, bool all) {
        var s = Stage; var f = Foot; double u = Unit; int px = (int)Math.Ceiling(Brain.Box * u * k);
        if (frame == null || frame.Width != px) { if (fg != null) { fg.Dispose(); frame.Dispose(); } frame = new Bitmap(px, px, PixelFormat.Format32bppPArgb); fg = Graphics.FromImage(frame); }
        pet.U = u * k; pet.Paint(fg); fg.Flush();
        int sw = (int)Math.Ceiling(s.Width * k), sh = (int)Math.Ceiling(s.Height * k), ox = (int)(s.X * k), oy = (int)(s.Y * k);
        if (scene == null || scene.Width != sw || scene.Height != sh || sceneCoat != cat.Coat) {  // the backdrop is drawn once per window size
            if (scene != null) scene.Dispose(); sceneCoat = cat.Coat; scene = new Bitmap(sw, sh, PixelFormat.Format32bppPArgb); Color day = sceneCoat.Stage;
            using (var b = Graphics.FromImage(scene)) using (var clip = Round(s, 20)) using (var br = new SolidBrush(Color.FromArgb((int)(day.R * 0.93), (int)(day.G * 0.92), (int)(day.B * 0.9)))) using (var dark = new SolidBrush(Color.FromArgb(46, 90, 50, 0))) {
                b.Clear(Back); b.SmoothingMode = SmoothingMode.AntiAlias; b.TranslateTransform(-ox, -oy); b.ScaleTransform(k, k); Fill(b, s, 20, day); b.SetClip(clip);
                b.FillEllipse(br, s.X - s.Width * 0.2f, f.Y - s.Height * 0.13f, s.Width * 1.4f, s.Height * 0.6f); b.FillEllipse(dark, f.X - (float)(82 * u), f.Y - (float)(13 * u), (float)(164 * u), (float)(24 * u));
            }
        }
        var q = g.Save(); g.ResetTransform(); g.InterpolationMode = InterpolationMode.NearestNeighbor; g.PixelOffsetMode = PixelOffsetMode.None; g.CompositingQuality = CompositingQuality.HighSpeed;   // both pictures are copied 1:1
        g.CompositingMode = CompositingMode.SourceCopy; g.DrawImage(scene, new Rectangle(ox, oy, sw, sh), 0, 0, sw, sh, GraphicsUnit.Pixel); g.CompositingMode = CompositingMode.SourceOver;
        int cx = (int)Math.Round(f.X * k - px / 2f), cy = (int)Math.Round(f.Y * k - px * (float)Brain.Ground); var part = Rectangle.Intersect(new Rectangle(cx, cy, px, px), new Rectangle(ox, oy, sw, sh));
        g.DrawImage(frame, part, part.X - cx, part.Y - cy, part.Width, part.Height, GraphicsUnit.Pixel); g.Restore(q);
        Words(g, L(cat.Coat.En, cat.Coat.In), s.X + 22, s.Y + 16, 24, true, Ink); Words(g, cat.Doing, s.X + 23, s.Y + 48, 14, false, Ink);
        var r = new RectangleF(s.Right - 128, s.Y + 18, 110, 36); string id = "nap"; bool hot = hover == id;
        Fill(g, r, 18, hot ? Color.Black : Ink); Middle(g, cat.Nap ? L("Wake up", "Bangunkan") : L("Nap", "Tidurkan"), r, 14, true, Cream); if (all) zones.Add(new Zone { Id = id, R = r, Do = () => cat.Nap = !cat.Nap });
        float d = 46, x = s.X + s.Width / 2 - (Coat.All.Length * (d + 10) - 10) / 2;            // one round button per coat
        foreach (var c in Coat.All) {
            var o = new RectangleF(x, s.Bottom - d - 16, d, d); x += d + 10; string z = "coat:" + c.Id; bool sel = cat.Coat == c; var pick = c;
            if (sel || hover == z) using (var b = new SolidBrush(sel ? Ink : Color.FromArgb(90, Ink))) g.FillEllipse(b, RectangleF.Inflate(o, 3.5f, 3.5f));
            g.DrawImage(Face(c), o.X, o.Y, d, d); if (all) zones.Add(new Zone { Id = z, R = o, Do = () => cat.Coat = pick });
        }
    }

    void DrawBar(Graphics g) {
        var s = Stage; var r = new RectangleF(s.X, s.Bottom + Gap, s.Width, Bar); Fill(g, r, 16, Card);
        Segments(g, "size", new RectangleF(r.X + 10, r.Y + 11, 270, 42), new[] { L("Small", "Kecil"), L("Medium", "Sedang"), L("Large", "Besar") }, cat.CatSize < 0.5 ? 0 : cat.CatSize < 0.7 ? 1 : 2, i => cat.CatSize = new[] { 0.42f, 0.6f, 0.85f }[i]);
        float x = r.X + 298; Button(g, "sound", new RectangleF(x, r.Y + 11, 42, 42), "", false, () => { cat.SoundOn = !cat.SoundOn; if (cat.SoundOn) cat.Play("meow3"); }); Speaker(g, x + 21, r.Y + 32, cat.SoundOn);
        var t = new RectangleF(x + 48, r.Y + 15, Math.Max(60, r.Right - x - 48 - 60), 34); float a = t.X + 10, w = t.Width - 20, y = t.Y + 17, v = cat.SoundOn ? cat.Volume / 100f : 0;
        Fill(g, new RectangleF(a, y - 2.5f, w, 5), 2.5f, Lift); if (v > 0.02) Fill(g, new RectangleF(a, y - 2.5f, w * v, 5), 2.5f, Sun);
        using (var b = new SolidBrush(cat.SoundOn ? Sun : Text2)) g.FillEllipse(b, a + w * v - 8, y - 8, 16, 16);
        zones.Add(new Zone { Id = "volume", R = t, Drag = f => cat.SetVolume((int)Math.Round(f * 100), false), Drop = () => { cat.SetVolume(cat.Volume, true); cat.Play("meow3"); }, Nudge = d => cat.SetVolume(cat.Volume + d * 5, true) });
        Middle(g, (int)Math.Round(v * 100) + "%", new RectangleF(r.Right - 58, r.Y, 50, r.Height), 13, false, Text2);
    }
    static void Speaker(Graphics g, float x, float y, bool on) {
        using (var b = new SolidBrush(Text1)) using (var pen = new Pen(Text1, 1.8f) { StartCap = LineCap.Round, EndCap = LineCap.Round }) {
            g.FillPolygon(b, new[] { new PointF(x - 9, y - 3), new PointF(x - 5, y - 3), new PointF(x, y - 8), new PointF(x, y + 8), new PointF(x - 5, y + 3), new PointF(x - 9, y + 3) });
            if (on) { g.DrawArc(pen, x - 3, y - 4, 8, 8, -50, 100); g.DrawArc(pen, x - 5, y - 8, 16, 16, -50, 100); } else { g.DrawLine(pen, x + 4, y - 4, x + 11, y + 4); g.DrawLine(pen, x + 11, y - 4, x + 4, y + 4); }
        }
    }

    void Tabs(Graphics g, float x) {
        var n = new[] { "react", "focus", "options" }; var names = new[] { L("Reactions", "Reaksi"), L("Focus", "Fokus"), L("Settings", "Pengaturan") };
        Segments(g, "tab", new RectangleF(x, Gap, Side, 44), names, Array.IndexOf(n, Tab), i => Tab = n[i]);
    }

    static readonly string[] Acts = { "wave", "startled", "pet", "tail", "crouch", "dizzy", "hug", "drink", "work" };
    static string Title(string a) {
        switch (a) { case "wave": return L("Wave", "Melambai"); case "startled": return L("Surprise", "Kaget"); case "pet": return L("Petting", "Dielus"); case "tail": return L("Tail chase", "Kejar ekor"); case "crouch": return L("Pounce", "Menerkam");
            case "dizzy": return L("Dizzy", "Pusing"); case "hug": return L("Mute hug", "Peluk kepala"); case "drink": return L("Water", "Minum"); default: return L("Laptop", "Laptop"); }
    }
    static string When(string a) {
        switch (a) { case "wave": return L("When you leave her alone for a moment.", "Saat kamu diam sebentar."); case "startled": return L("When you click near her.", "Saat kamu klik di dekatnya."); case "pet": return L("When you stroke her gently with the pointer.", "Saat kamu usap pelan dengan kursor.");
            case "tail": return L("When you scroll near her.", "Saat kamu scroll di dekatnya."); case "crouch": return L("Sometimes, when the pointer stops nearby.", "Kadang, saat kursor berhenti di dekatnya."); case "dizzy": return L("When you shake the pointer fast.", "Saat kursor digoyang kencang.");
            case "hug": return L("When you mute Windows.", "Saat suara Windows di-mute."); case "drink": return L("When it's time to drink some water.", "Saat waktunya minum."); default: return L("While a Pomodoro is running.", "Selama Pomodoro berjalan."); }
    }
    void Reactions(Graphics g, float x, float y) {
        float w = (Side - 20) / 3, h = 112;
        for (int i = 0; i < Acts.Length; i++) {
            string a = Acts[i], id = "act:" + a; var r = new RectangleF(x + i % 3 * (w + 10), y + i / 3 * (h + 10), w, h); bool on = shown == a;
            Fill(g, r, 14, on ? Sun : hover == id ? Lift : Card); var art = new RectangleF(r.X + 5, r.Y + 5, w - 10, 76); Fill(g, art, 10, Pale(cat.Coat.Stage));
            using (var clip = Round(art, 10)) { var q = g.Save(); g.SetClip(clip, CombineMode.Intersect); var b = Thumb(a); float z = b.Width / k; g.DrawImage(b, art.X + art.Width / 2 - z / 2, art.Bottom - 7 - z * (float)Brain.Ground, z, z); g.Restore(q); }
            Middle(g, Title(a), new RectangleF(r.X, r.Y + 82, w, 28), 13, on, on ? Ink : Text1); zones.Add(new Zone { Id = id, R = r, Do = () => Try(a) });
        }
        y += 3 * (h + 10); Words(g, When(shown), x + 2, y, 13, false, Text2); y += 30;
        Toggle(g, "follow", x, y, L("Follow my cursor", "Ikuti kursor saya"), null, cat.Follow, () => cat.Follow = !cat.Follow);
        Toggle(g, "reacts", x, y + 60, L("React to clicks and scrolling", "Bereaksi ke klik dan scroll"), null, cat.React, () => cat.React = !cat.React);
    }
    static Color Pale(Color c) { return Color.FromArgb((c.R + 255) / 2, (c.G + 255) / 2, (c.B + 255) / 2); }
    Bitmap Face(Coat c) {                                               // the head in a circle
        Bitmap b; if (thumbs.TryGetValue("face" + c.Id, out b)) return b; int px = (int)(46 * k); b = new Bitmap(px, px, PixelFormat.Format32bppPArgb);
        using (var full = new Bitmap(px * 3, px * 3, PixelFormat.Format32bppPArgb)) using (var fg = Graphics.FromImage(full)) using (var g = Graphics.FromImage(b)) {
            var m = new Brain { X = 500, Y = 500, U = px * 3 / Brain.Box, Follow = false, Coat = c }; for (int i = 0; i < 30; i++) m.Step(1 / 60.0, 500, 400, false, false, new Rectangle(0, 0, 1000, 1000)); m.Paint(fg); fg.Flush();
            g.SmoothingMode = SmoothingMode.AntiAlias; using (var t = new TextureBrush(full)) using (var bg = new SolidBrush(Pale(c.Stage))) { g.FillEllipse(bg, 0, 0, px - 1, px - 1); t.TranslateTransform(-px, (float)(-px * 3 * (Brain.Ground - 0.225) + px / 2f)); g.FillEllipse(t, 0, 0, px - 1, px - 1); }
        }
        return thumbs["face" + c.Id] = b;
    }
    Bitmap Thumb(string a) {
        Bitmap b; string key = a + cat.Coat.Id; if (thumbs.TryGetValue(key, out b)) return b;
        double u = (a == "startled" ? 0.24 : 0.37) * k; int px = (int)(Brain.Box * u); b = new Bitmap(px, px, PixelFormat.Format32bppPArgb); var c = new Brain { X = 500, Y = 500, U = u, Follow = false, Coat = cat.Coat }; var room = new Rectangle(0, 0, 1000, 1000);
        for (int i = 0; i < 30; i++) c.Step(1 / 60.0, 500, 500, false, false, room);
        c.Act(a, null); int n = a == "startled" ? 5 : a == "crouch" ? 30 : a == "tail" ? 28 : a == "drink" ? 40 : a == "wave" ? 40 : 55; for (int i = 0; i < n; i++) c.Step(1 / 60.0, 500, 500, false, false, room);
        using (var q = Graphics.FromImage(b)) c.Paint(q); return thumbs[key] = b;
    }

    void FocusTab(Graphics g, float x, float y) {
        var t = cat.Timers; var r = new RectangleF(x, y, Side, 246); Fill(g, r, 16, Card); bool on = t.Phase != null;
        Middle(g, !on ? "Pomodoro" : t.Phase == "focus" ? L("Focus", "Fokus") : L("Break", "Istirahat"), new RectangleF(x, y + 16, Side, 22), 14, false, Text2);
        Middle(g, on ? t.Left : t.FocusMin + ":00", new RectangleF(x, y + 38, Side, 74), 56, true, on ? Sun : Text1);
        Button(g, "pomo", new RectangleF(x + 16, y + 122, Side - 32, 46), on ? L("Stop", "Hentikan") : L("Start focusing", "Mulai fokus"), !on, () => { if (cat.Timers.Phase == null) cat.StartPomodoro(); else cat.StopPomodoro(); });
        var pairs = new List<int[]> { new[] { 15, 3 }, new[] { 25, 5 }, new[] { 50, 10 } }; int sel = pairs.FindIndex(p => p[0] == t.FocusMin && p[1] == t.RestMin); if (sel < 0) { pairs.Insert(0, new[] { t.FocusMin, t.RestMin }); sel = 0; }
        Segments(g, "length", new RectangleF(x + 16, y + 184, Side - 32, 42), pairs.ConvertAll(p => p[0] + " / " + p[1]).ToArray(), sel, i => cat.SetPomodoro(pairs[i][0], pairs[i][1]));
        y += 262; Words(g, L("Reminders", "Pengingat"), x + 2, y, 14, true, Text1); y += 30;
        Stepper(g, "break", x, y, L("Take a break", "Istirahat"), t.BreakEvery, n => cat.SetBreak(n)); Stepper(g, "water", x, y + 60, L("Drink water", "Minum"), t.WaterEvery, n => cat.SetWater(n));
        Words(g, L("Only counts while you use the computer.", "Hanya dihitung saat komputer dipakai."), x + 2, y + 124, 13, false, Text2);
    }
    void Stepper(Graphics g, string id, float x, float y, string text, int now, Action<int> set) {
        Fill(g, new RectangleF(x, y, Side, 52), 14, Card); Words(g, text, x + 16, y + 16, 14, false, Text1);
        var all = new List<int> { 0, 15, 30, 45, 60, 90 }; if (!all.Contains(now)) { all.Add(now); all.Sort(); } int i = all.IndexOf(now);
        Button(g, id + "-", new RectangleF(x + Side - 196, y + 8, 36, 36), "\u2212", false, () => set(all[Math.Max(0, i - 1)])); Button(g, id + "+", new RectangleF(x + Side - 44, y + 8, 36, 36), "+", false, () => set(all[Math.Min(all.Count - 1, i + 1)]));
        Middle(g, now == 0 ? L("Off", "Mati") : L("Every " + now + " min", "Tiap " + now + " menit"), new RectangleF(x + Side - 160, y, 116, 52), 14, now > 0, now > 0 ? Sun : Text2);
    }

    void Options(Graphics g, float x, float y) {
        Toggle(g, "auto", x, y, L("Start with Windows", "Mulai saat Windows menyala"), null, cat.AutoStart, () => cat.AutoStart = !cat.AutoStart); y += 60;
        Toggle(g, "edge", x, y, L("Outline", "Garis tepi"), L("Easier to see on any wallpaper", "Lebih terlihat di wallpaper apa pun"), cat.Edge, () => cat.Edge = !cat.Edge); y += 76;
        Fill(g, new RectangleF(x, y, Side, 60), 14, Card); Words(g, L("Language", "Bahasa"), x + 16, y + 20, 14, false, Text1);
        Segments(g, "lang", new RectangleF(x + Side - 212, y + 9, 200, 42), new[] { "English", "Indonesia" }, L("0", "1") == "1" ? 1 : 0, i => cat.SetLang(i == 1 ? "id" : "en")); y += 68;
        Fill(g, new RectangleF(x, y, Side, 118), 14, Card); Words(g, "Deskmate " + CatWindow.Current, x + 16, y + 14, 14, true, Text1); Words(g, cat.Status ?? L("Updates come from GitHub.", "Update diambil dari GitHub."), x + 16, y + 36, 13, false, Text2);
        Button(g, "update", new RectangleF(x + 16, y + 64, Side - 32, 40), cat.Newer != null ? L("Install ", "Pasang ") + cat.Newer : L("Check for updates", "Cek update"), cat.Newer != null, () => cat.CheckOrInstall());
        Button(g, "quit", new RectangleF(x, H - Gap - 44, Side, 44), L("Quit Deskmate", "Keluar dari Deskmate"), false, () => cat.Close());
    }

    // ---- controls ----
    void Toggle(Graphics g, string id, float x, float y, string text, string sub, bool on, Action act) {
        var r = new RectangleF(x, y, Side, sub == null ? 52 : 68); Fill(g, r, 14, hover == id ? Lift : Card); Words(g, text, x + 16, y + (sub == null ? 16 : 14), 14, false, Text1); if (sub != null) Words(g, sub, x + 16, y + 37, 13, false, Text2);
        var s = new RectangleF(r.Right - 62, y + r.Height / 2 - 13, 46, 26); Fill(g, s, 13, on ? Sun : Color.FromArgb(92, 88, 102)); using (var b = new SolidBrush(on ? Ink : Text1)) g.FillEllipse(b, on ? s.Right - 23 : s.X + 3, s.Y + 3, 20, 20);
        zones.Add(new Zone { Id = id, R = r, Do = act });
    }
    void Button(Graphics g, string id, RectangleF r, string text, bool main, Action act) {
        Fill(g, r, 12, main ? (hover == id ? Color.FromArgb(255, 212, 118) : Sun) : hover == id ? Color.FromArgb(74, 70, 84) : Lift); Middle(g, text, r, text.Length == 1 ? 18 : 14, true, main ? Ink : Text1); zones.Add(new Zone { Id = id, R = r, Do = act });
    }
    void Segments(Graphics g, string id, RectangleF r, string[] names, int sel, Action<int> pick) {
        Fill(g, r, 12, id == "tab" ? Card : Lift); float w = r.Width / names.Length;
        for (int i = 0; i < names.Length; i++) {
            int n = i; string z = id + ":" + i; var s = new RectangleF(r.X + i * w, r.Y, w, r.Height); if (i == sel) Fill(g, RectangleF.Inflate(s, -4, -4), 9, Sun);
            Middle(g, names[i], s, 14, i == sel, i == sel ? Ink : hover == z ? Text1 : Text2); zones.Add(new Zone { Id = z, R = s, Do = () => pick(n) });
        }
    }
    static GraphicsPath Round(RectangleF r, float d) {
        var p = new GraphicsPath(); d *= 2; p.AddArc(r.X, r.Y, d, d, 180, 90); p.AddArc(r.Right - d, r.Y, d, d, 270, 90); p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90); p.AddArc(r.X, r.Bottom - d, d, d, 90, 90); p.CloseFigure(); return p;
    }
    static void Fill(Graphics g, RectangleF r, float radius, Color c) { using (var p = Round(r, radius)) using (var b = new SolidBrush(c)) g.FillPath(b, p); }
    Font Type(float size, bool bold) { string id = size + (bold ? "b" : ""); Font f; if (!fonts.TryGetValue(id, out f)) fonts[id] = f = new Font("Segoe UI" + (bold ? " Semibold" : ""), size, FontStyle.Regular, GraphicsUnit.Pixel); return f; }
    void Words(Graphics g, string t, float x, float y, float size, bool bold, Color c) { using (var b = new SolidBrush(c)) g.DrawString(t, Type(size, bold), b, x, y, StringFormat.GenericTypographic); }
    void Middle(Graphics g, string t, RectangleF r, float size, bool bold, Color c) { using (var b = new SolidBrush(c)) using (var f = new StringFormat(StringFormat.GenericTypographic) { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center }) g.DrawString(t, Type(size, bold), b, r, f); }
}
