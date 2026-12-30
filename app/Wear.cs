// Things the cat can wear: one item each for the head, the eyes and the neck, in a colour of your choice. Drawn in the head's own coordinates.
using System;
using System.Drawing;
using System.Drawing.Drawing2D;

class Wear {
    public string Head = "none", Face = "none", Neck = "none"; public int Tint;
    public static readonly string[] Heads = { "none", "party", "crown", "bow", "flower", "beanie" }, Faces = { "none", "glasses", "shades", "hearts" }, Necks = { "none", "bell", "bowtie", "scarf" };
    public static readonly Color[] Tints = { Color.FromArgb(230, 70, 80), Color.FromArgb(245, 140, 60), Color.FromArgb(250, 205, 75), Color.FromArgb(90, 180, 115), Color.FromArgb(75, 150, 230), Color.FromArgb(150, 110, 220), Color.FromArgb(245, 140, 185), Color.FromArgb(245, 245, 245) };
    public string Key { get { return Head + Face + Neck + Tint; } }
    public Wear With(string slot, string item) { return new Wear { Head = slot == "head" ? item : Head, Face = slot == "face" ? item : Face, Neck = slot == "neck" ? item : Neck, Tint = Tint }; }
    public string On(string slot) { return slot == "head" ? Head : slot == "face" ? Face : Neck; }
    public static string[] Items(string slot) { return slot == "head" ? Heads : slot == "face" ? Faces : Necks; }

    static readonly Color Gold = Color.FromArgb(248, 200, 70), Dark = Color.FromArgb(38, 36, 46), Snow = Color.FromArgb(255, 252, 245);
    Color Main { get { return Tints[Tint]; } }
    Color Deep { get { var c = Main; return Color.FromArgb(c.R * 4 / 5, c.G * 4 / 5, c.B * 4 / 5); } }
    static PointF F(double x, double y) { return new PointF((float)x, (float)y); }
    static void Put(Graphics g, Pen edge, Color c, GraphicsPath p) { using (p) if (edge != null) g.DrawPath(edge, p); else g.FillPath(Coat.Solid(c), p); }
    static GraphicsPath Oval(double x, double y, double rx, double ry) { var p = new GraphicsPath(); p.AddEllipse((float)(x - rx), (float)(y - ry), (float)rx * 2, (float)ry * 2); return p; }
    static GraphicsPath Poly(params double[] v) { var p = new GraphicsPath(); var a = new PointF[v.Length / 2]; for (int i = 0; i < a.Length; i++) a[i] = F(v[i * 2], v[i * 2 + 1]); p.AddPolygon(a); return p; }
    static GraphicsPath Heart(double x, double y, double s) { var p = new GraphicsPath(); p.AddBezier(F(x, y + s), F(x - s * 1.9, y - s * 0.1), F(x - s * 0.9, y - s * 1.6), F(x, y - s * 0.5)); p.AddBezier(F(x, y - s * 0.5), F(x + s * 0.9, y - s * 1.6), F(x + s * 1.9, y - s * 0.1), F(x, y + s)); return p; }
    static void Tie(Graphics g, Pen edge, Color main, Color deep, double x, double y, double s, float turn) {
        var q = g.Save(); g.TranslateTransform((float)x, (float)y); g.RotateTransform(turn);
        foreach (int d in new[] { -1, 1 }) { var p = new GraphicsPath(); p.AddBezier(F(0, 0), F(d * s * 0.6, -s * 0.9), F(d * s * 1.3, -s), F(d * s * 1.4, -s * 0.5)); p.AddBezier(F(d * s * 1.4, -s * 0.5), F(d * s * 1.5, 0), F(d * s * 1.5, 0), F(d * s * 1.4, s * 0.5)); p.AddBezier(F(d * s * 1.4, s * 0.5), F(d * s * 1.3, s), F(d * s * 0.6, s * 0.9), F(0, 0)); Put(g, edge, main, p); }
        Put(g, edge, deep, Oval(0, 0, s * 0.38, s * 0.42)); g.Restore(q);
    }

    // edge = the outline pen while the outline is being drawn, otherwise null; turn = how far the face looks to the side
    public void Under(Graphics g, Pen edge, double turn) {              // behind the chin
        double x = turn * 0.45;
        if (Neck == "bell") { Put(g, edge, Main, Oval(x * 0.6, 48, 44, 18)); Put(g, edge, Gold, Oval(x, 70, 9.5, 9.5)); if (edge == null) { Put(g, null, Dark, Oval(x, 72, 2.4, 2.4)); g.FillRectangle(Coat.Solid(Dark), (float)x - 1, 73, 2, 6); } }
        else if (Neck == "bowtie") { Put(g, edge, Deep, Oval(x * 0.6, 46, 42, 16)); Tie(g, edge, Main, Deep, x, 66, 15, 0); }
        else if (Neck == "scarf") { Put(g, edge, Deep, Poly(x + 8, 58, x + 30, 56, x + 36, 98, x + 14, 101)); if (edge == null) Put(g, null, Snow, Poly(x + 13, 86, x + 34.5, 84, x + 35.4, 91, x + 13.6, 93)); Put(g, edge, Main, Oval(x * 0.6, 50, 53, 22)); }
    }
    // a, b = the two eyes: x, y, half width, half height (width under 3 = not visible)
    public void Over(Graphics g, Pen edge, double turn, double[] a, double[] b) {
        double x = turn * 0.35;
        if (Head == "phones") {                                         // only while she listens to music
            var band = new GraphicsPath(); band.AddArc((float)(x * 0.5 - 60), -72, 120, 110, 188, 164); using (band) using (var pen = new Pen(edge == null ? Dark : edge.Color, edge == null ? 9 : 9 + edge.Width)) g.DrawPath(pen, band);
            foreach (int d in new[] { -1, 1 }) { double cx = x * 0.5 + d * 59; Put(g, edge, Main, Oval(cx, -12, 13, 20)); if (edge == null) Put(g, null, Deep, Oval(cx + d * 4, -12, 6, 12)); }
        }
        if (Head == "party") { Put(g, edge, Main, Poly(x - 25, -48, x + 25, -48, x + 3, -112)); if (edge == null) { Put(g, null, Snow, Poly(x - 19.5, -64, x + 20, -60, x + 16.5, -71, x - 16, -74)); Put(g, null, Snow, Poly(x - 11, -87, x + 11.8, -84, x + 9, -93, x - 7.7, -96)); } Put(g, edge, Gold, Oval(x + 3, -112, 8.5, 8.5)); }
        else if (Head == "crown") { Put(g, edge, Gold, Poly(x - 29, -48, x - 34, -88, x - 16, -70, x, -96, x + 16, -70, x + 34, -88, x + 29, -48)); if (edge == null) { Put(g, null, Main, Oval(x, -60, 6, 6)); Put(g, null, Main, Oval(x - 18, -58, 4, 4)); Put(g, null, Main, Oval(x + 18, -58, 4, 4)); } }
        else if (Head == "bow") Tie(g, edge, Main, Deep, x + 34, -56, 19, 18);
        else if (Head == "flower") { for (int i = 0; i < 5; i++) { double t = i * Math.PI * 0.4; Put(g, edge, Main, Oval(x - 36 + Math.Sin(t) * 12, -54 - Math.Cos(t) * 12, 9.5, 9.5)); } if (edge == null) Put(g, null, Tint == 2 ? Color.FromArgb(150, 90, 50) : Gold, Oval(x - 36, -54, 7.5, 7.5)); }
        else if (Head == "beanie") {
            Put(g, edge, Snow, Oval(x, -92, 13, 13)); var p = new GraphicsPath(); p.AddBezier(F(x * 0.4 - 57, -34), F(x - 54, -98), F(x + 54, -98), F(x * 0.4 + 57, -34)); p.CloseFigure(); Put(g, edge, Main, p);
            p = new GraphicsPath(); p.AddArc((float)(x * 0.4 - 64), -46, 18, 18, 90, 180); p.AddArc((float)(x * 0.4 + 46), -46, 18, 18, 270, 180); p.CloseFigure(); Put(g, edge, Deep, p);
        }
        if (Face == "none" || a[2] < 3 && b[2] < 3) return; var eyes = new[] { a, b };
        if (edge == null) using (var arm = new Pen(Face == "shades" ? Dark : Main, 4.5f)) if (a[2] >= 3 && b[2] >= 3) g.DrawLine(arm, F(a[0], a[1] - 6), F(b[0], b[1] - 6));
        foreach (var e in eyes) {
            if (e[2] < 3) continue; double rx = e[2] + 3, ry = e[3] + 1;
            if (Face == "glasses") { if (edge == null) using (var pen = new Pen(Main, 5)) g.DrawEllipse(pen, (float)(e[0] - rx), (float)(e[1] - ry), (float)rx * 2, (float)ry * 2); }
            else if (Face == "hearts") { var q = g.Save(); g.TranslateTransform((float)e[0], (float)e[1]); g.ScaleTransform((float)(rx / 25), 1); Put(g, edge, Main, Heart(0, 0, 26)); if (edge == null) Put(g, null, Color.FromArgb(150, 255, 255, 255), Oval(-12, -11, 4, 6)); g.Restore(q); }
            else { Put(g, edge, Dark, Oval(e[0], e[1], rx, ry * 0.86)); if (edge == null) { var q = g.Save(); g.TranslateTransform((float)(e[0] - rx * 0.35), (float)(e[1] - ry * 0.35)); g.RotateTransform(35); g.FillEllipse(Coat.Solid(Color.FromArgb(120, 255, 255, 255)), (float)(-rx * 0.13), (float)(-ry * 0.3), (float)(rx * 0.26), (float)(ry * 0.6)); g.Restore(q); } }
        }
    }
}
