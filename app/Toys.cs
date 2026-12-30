// Toys on the desktop. Toy is the thing itself (no window code), ToyWindow shows it and lets you drag it, Layer is a see-through picture on the screen.
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Windows.Forms;

class Toy {
    public static readonly string[] Kinds = { "none", "yarn", "laser", "box" };
    public const double R = 24, Box = 230;                              // yarn radius and picture size, in units of U pixels
    public string Kind; public double X, Y, VX, VY, Spin; public bool Held; public Color Tint;      // yarn: its middle; box: the ground point
    double hx, hy;
    public double Speed { get { return Math.Sqrt(VX * VX + VY * VY); } }
    public bool Moving { get { return Held || Speed > 1; } }

    // all of these are called with the toy locked: you drag it on one thread, it rolls on another
    public void Grab(double x, double y) { Held = true; hx = x; hy = y; }
    public void Drop() { Held = false; if (Kind != "yarn") VX = VY = 0; }
    public void Step(double dt, double U, Rectangle area) {
        if (Held) {
            double k = 1 - Math.Exp(-14 * dt), was = X; VX += ((hx - X) / Math.Max(dt, 0.001) - VX) * k; VY += ((hy - Y) / Math.Max(dt, 0.001) - VY) * k; X = hx; Y = hy; if (Kind == "yarn") Spin += (X - was) / (R * U);
            double s = Speed, most = 1700 * U; if (s > most) { VX *= most / s; VY *= most / s; }
        } else if (Kind == "yarn") {
            X += VX * dt; Y += VY * dt; Spin += VX * dt / (R * U); double f = Math.Exp(-1.5 * dt); VX *= f; VY *= f; if (Speed < 14 * U) VX = VY = 0;
        }
        double l = area.Left + (Kind == "box" ? 82 : R + 4) * U, r = area.Right - (Kind == "box" ? 82 : R + 4) * U, t = area.Top + (Kind == "box" ? 185 : R + 4) * U, b = area.Bottom - (Kind == "box" ? 4 : R + 4) * U;
        if (X < l) { X = l; VX = Math.Abs(VX) * 0.7; } if (X > r) { X = r; VX = -Math.Abs(VX) * 0.7; } if (Y < t) { Y = t; VY = Math.Abs(VY) * 0.7; } if (Y > b) { Y = b; VY = -Math.Abs(VY) * 0.7; }
    }

    // ---- pictures, around (0, 0) ----
    static readonly Color Card = Color.FromArgb(214, 164, 104), Shade = Color.FromArgb(184, 134, 78), Deep = Color.FromArgb(112, 76, 42);
    static void Part(Graphics g, Color c, params float[] v) {
        var p = new PointF[v.Length / 2]; for (int i = 0; i < p.Length; i++) p[i] = new PointF(v[i * 2], v[i * 2 + 1]);
        using (var pen = new Pen(Color.Black, 4) { LineJoin = LineJoin.Round }) using (var b = new SolidBrush(c)) { g.FillPolygon(b, p); g.DrawPolygon(pen, p); }
    }
    public static void Back(Graphics g) { Part(g, Deep, -66, -62, 66, -62, 74, -46, -74, -46); }
    public static void Front(Graphics g) {
        Part(g, Shade, -74, -48, -98, -34, -92, -22, -72, -34); Part(g, Shade, 74, -48, 98, -34, 92, -22, 72, -34); Part(g, Card, -74, -48, 74, -48, 68, 0, -68, 0);
        using (var b = new SolidBrush(Color.FromArgb(236, 204, 150))) g.FillRectangle(b, -9, -46, 18, 44); using (var b = new SolidBrush(Deep)) { g.FillEllipse(b, 34, -20, 13, 10); foreach (int i in new[] { -1, 0, 1 }) g.FillEllipse(b, 40.5f + i * 7 - 2.5f, i == 0 ? -27 : -24.5f, 5, 5.5f); }
    }
    public static void Yarn(Graphics g, Color c, double spin) {
        float r = (float)R; Color dark = Color.FromArgb(c.R * 7 / 10, c.G * 7 / 10, c.B * 7 / 10);
        using (var line = new Pen(Color.Black, 7) { StartCap = LineCap.Round, EndCap = LineCap.Round }) using (var thread = new Pen(c, 3.4f) { StartCap = LineCap.Round, EndCap = LineCap.Round }) foreach (var pen in new[] { line, thread }) g.DrawBezier(pen, 6, r - 3, 26, r + 3, 30, r - 12, 48, r - 3);
        using (var b = new SolidBrush(c)) g.FillEllipse(b, -r, -r, r * 2, r * 2);
        var q = g.Save(); g.RotateTransform((float)(spin * 180 / Math.PI));
        using (var pen = new Pen(dark, 2.6f) { StartCap = LineCap.Round, EndCap = LineCap.Round }) { foreach (int i in new[] { -1, 0, 1 }) g.DrawBezier(pen, -19, i * 9 - 5, -7, i * 9 - 13, 7, i * 9 - 13, 19, i * 9 - 5); g.DrawBezier(pen, -9, 20, -2, 8, -2, 4, -14, -2 + 14); g.DrawBezier(pen, 4, 21, 12, 12, 13, 8, 12, 3); }
        g.Restore(q); using (var pen = new Pen(Color.Black, 3.6f)) g.DrawEllipse(pen, -r, -r, r * 2, r * 2);
    }
    public static void Dot(Graphics g) { foreach (var p in new[] { new[] { 15, 40 }, new[] { 10, 90 }, new[] { 6, 255 } }) using (var b = new SolidBrush(Color.FromArgb(p[1], 255, 30, 40))) g.FillEllipse(b, -p[0], -p[0], p[0] * 2, p[0] * 2); g.FillEllipse(Brushes.White, -2.5f, -2.5f, 5, 5); }

    // inside = the cat sits in the box and draws it herself; an almost invisible box is left here so you can still drag it
    public void Paint(Graphics g, double U, bool inside) {
        g.SmoothingMode = SmoothingMode.AntiAlias; g.PixelOffsetMode = PixelOffsetMode.HighQuality; g.Clear(Color.Transparent); var q = g.Save(); g.TranslateTransform((float)(Box * U / 2), (float)(Box * U / 2)); g.ScaleTransform((float)U, (float)U);
        if (Kind == "yarn") Yarn(g, Tint, Spin); else if (Kind == "laser") Dot(g);
        else { g.TranslateTransform(0, 25); g.ScaleTransform(0.8f, 0.8f); if (inside) using (var b = new SolidBrush(Color.FromArgb(2, 0, 0, 0))) g.FillRectangle(b, -74, -50, 148, 50); else { Back(g); Front(g); } }
        g.Restore(q);
    }
    public PointF Middle(double U) { return new PointF((float)X, (float)(Kind == "box" ? Y - 25 * U : Y)); }
    public bool Covers(double x, double y, double U) { return Kind == "yarn" ? Math.Abs(x - X) < 30 * U && Math.Abs(y - Y) < 30 * U : Kind == "box" && Math.Abs(x - X) < 80 * U && y < Y + 4 * U && y > Y - 54 * U; }
}

class Layer : IDisposable {
    readonly IntPtr dc = Native.CreateCompatibleDC(IntPtr.Zero); IntPtr dib, old; Bitmap bmp; public Graphics G; public int Px;
    public void Size(int px) {
        if (px == Px) return; Free(); Px = px; IntPtr bits; var i = new Native.BmpInfo { Size = 40, W = px, H = -px, Planes = 1, Bits = 32 };
        dib = Native.CreateDIBSection(dc, ref i, 0, out bits, IntPtr.Zero, 0); old = Native.SelectObject(dc, dib); bmp = new Bitmap(px, px, px * 4, PixelFormat.Format32bppPArgb, bits); G = Graphics.FromImage(bmp);
    }
    void Free() { if (G == null) return; G.Dispose(); bmp.Dispose(); Native.SelectObject(dc, old); Native.DeleteObject(dib); G = null; Px = 0; }
    public void Show(IntPtr hwnd, double x, double y) {
        if (G == null) return; G.Flush(); var pos = new Native.PT { X = (int)Math.Round(x), Y = (int)Math.Round(y) }; var sz = new Native.PT { X = Px, Y = Px }; var zero = new Native.PT(); var b = new Native.Blend { Alpha = 255, Format = 1 };
        Native.UpdateLayeredWindow(hwnd, IntPtr.Zero, ref pos, ref sz, dc, ref zero, 0, ref b, 2);
    }
    public void Dispose() { Free(); Native.DeleteDC(dc); }
}

class ToyWindow : Form {
    public readonly Toy Toy; public IntPtr Hwnd; Point off;
    public ToyWindow(Toy toy) { Toy = toy; FormBorderStyle = FormBorderStyle.None; ShowInTaskbar = false; StartPosition = FormStartPosition.Manual; Location = new Point((int)toy.X, (int)toy.Y); Size = new Size(1, 1); Text = "Deskmate toy"; Cursor = Cursors.Hand; }
    // empty parts of a layered window let clicks through; the laser dot sits under the pointer, so all of it must
    protected override CreateParams CreateParams { get { var p = base.CreateParams; p.ExStyle |= 0x80000 | 0x80 | 0x08000000 | 0x8 | (Toy != null && Toy.Kind == "laser" ? 0x20 : 0); return p; } }
    protected override bool ShowWithoutActivation { get { return true; } }
    protected override void OnShown(EventArgs e) { base.OnShown(e); Hwnd = Handle; }
    protected override void OnMouseDown(MouseEventArgs e) { if (e.Button != MouseButtons.Left) return; var p = Cursor.Position; lock (Toy) { off = new Point(p.X - (int)Toy.X, p.Y - (int)Toy.Y); Toy.Grab(Toy.X, Toy.Y); } }
    protected override void OnMouseMove(MouseEventArgs e) { var p = Cursor.Position; lock (Toy) if (Toy.Held) Toy.Grab(p.X - off.X, p.Y - off.Y); }
    protected override void OnMouseUp(MouseEventArgs e) { lock (Toy) Toy.Drop(); }
    protected override void OnMouseCaptureChanged(EventArgs e) { lock (Toy) if (Toy.Held) Toy.Drop(); }
}
