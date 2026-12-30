// C# port of cat.js + design/character.js: the approved cat as a list of numbers per pose, drawn with GDI+.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;

class Pose {
    public double[] N; public bool Back; public int TailTop;           // TailTop: 0 behind, 1 over the body, 2 over everything
    public string Under, Top;                                          // legs behind the body / after the head: a = far hind, b = far front, c = near hind, d = near front
    public static Pose Mix(Pose a, Pose b, double t) { return Blend(a, b, t, t > 0.5 ? b : a); }
    public static Pose Ease(Pose p, Pose target, double t) { return Blend(p, target, t, target); }
    static Pose Blend(Pose a, Pose b, double t, Pose flags) {
        var n = new double[a.N.Length]; for (int i = 0; i < n.Length; i++) n[i] = a.N[i] + (b.N[i] - a.N[i]) * t;
        return new Pose { N = n, Back = flags.Back, TailTop = flags.TailTop, Under = flags.Under, Top = flags.Top };
    }
}

class Gait { public double Phase, Step, Up; public bool Frontal; }

class Look {                                                            // everything that is layered over a pose for one frame
    public Pose Pose; public double Dir = 1, Squash, Rot, Lift, LookX, LookY, Blink, Wag, Time, Breathe, Tilt, Twitch, Wiggle, Wave = -1;
    public string Eyes = "open"; public Gait Gait; public bool Edge; public Coat Coat = Coat.All[0]; public Wear Wear; public double Spin, Nod, Swing;
}

static class Rig {
    const int HF = 20, FF = 29, HN = 38, FN = 47, TAIL = 56, GROUP = 80, HEAD = 83, VW = 93;
    public static readonly Dictionary<string, Pose> P = new Dictionary<string, Pose>();
    static readonly double[] Front = { -37, -26, -0.42, 26, 64, 1, 37, -26, 0.42, 26, 64, -1, -26, 5, 21, 26, 0.09, 26, 5, 21, 26, -0.09, 0 },
        Quarter = { -33, -26, -0.42, 27, 66, 1, 34, -32, 0.34, 19, 57, 1, 0, 5, 21.5, 26.5, 0.07, 43, 3, 15, 24, -0.05, 1.5 },
        Side = { -14, -30, -0.12, 26, 64, 1, 20, -34, 0.3, 19, 54, 0, 34, 3, 17.5, 25.5, -0.04, 62, 3, 0, 22, 0, 2 },
        BackV = { -37, -26, -0.42, 26, 64, 0, 37, -26, 0.42, 26, 64, 0, 62, 3, 0, 22, 0, 62, 3, 0, 22, 0, 0 };
    static readonly double[] HookPts = { 0, 0, 11, 22, 12, 11.5, 48, 14, 12, 72, 2, 12.3, 85, -20, 12.6, 83, -44, 13, 68, -58, 13.3, 52, -58, 13.5 };

    static double[] A(params double[] v) { return v; }
    static double[] Hook(double x, double y, double side, double s, double a) {
        var o = new double[24];
        for (int i = 0; i < 24; i += 3) {
            double X = HookPts[i] * side * s, Y = HookPts[i + 1] * s;
            o[i] = x + X * Math.Cos(a) - Y * Math.Sin(a); o[i + 1] = y + X * Math.Sin(a) + Y * Math.Cos(a); o[i + 2] = HookPts[i + 2] * s;
        }
        return o;
    }
    static void Add(string name, double[] view, string under, string top, int tailTop, double[] body, double[] hf, double[] ff, double[] hn, double[] fn, double[] tail, double[] g, double[] h) {
        var head = A(0, 0, 0, 1, 1, 0, 0, 1, 1, 1); Array.Copy(h, head, h.Length);
        var n = new List<double>(); foreach (var part in new[] { body, hf, ff, hn, fn, tail, g, head, view }) n.AddRange(part);
        if (n.Count != VW + 23) throw new Exception("bad pose " + name);
        P[name] = new Pose { N = Plump(n.ToArray(), view == Front || view == BackV, name == "sleep"), Under = under, Top = top, TailTop = tailTop, Back = view == BackV };
    }
    // the poses were drawn slim; this makes every one of them round: wide belly, short thick legs, big round head, small ears, stubby tail
    static double[] Plump(double[] n, bool facing, bool curled) {
        double cx = 0, cy = 0; for (int i = 0; i < 20; i += 2) { cx += n[i] / 10; cy += n[i + 1] / 10; }
        double rx = curled ? 82 : facing ? 74 : 64, ry = curled ? 48 : facing ? 48 : 43, k = curled ? 0.6 : facing ? 0.88 : 0.62, my = facing ? -47 : curled ? -47 : cy;   // pull the outline towards an egg
        for (int i = 0; i < 20; i += 2) {
            double dx = n[i] - cx, dy = n[i + 1] - cy, a = Math.Atan2(dy / ry, dx / rx);
            n[i] += (cx + Math.Cos(a) * rx * (1 + 0.12 * Math.Sin(a)) - n[i]) * k; n[i + 1] = Math.Min(-1, n[i + 1] + (my + Math.Sin(a) * ry - n[i + 1]) * k);
        }
        foreach (int o in new[] { HF, FF, HN, FN }) for (int i = o; i < o + 9; i += 3) { if (facing && n[i + 1] > -62) n[i] *= 1.25; n[i + 2] *= 1.16; if (i == o + 6 && n[i + 1] > -16 && n[i + 1] < 0) n[i + 1] = -n[i + 2]; }
        double bx = n[TAIL], by = n[TAIL + 1]; for (int i = TAIL; i < GROUP; i += 3) { if (!curled) { n[i] = bx * (facing ? 1.5 : 1.12) + (n[i] - bx) * 0.78; n[i + 1] = by + (n[i + 1] - by) * 0.78; } n[i + 2] *= curled ? 1.12 : 1.28; }
        n[HEAD + 1] += curled ? 0 : 10; n[HEAD + 3] *= 1.1; n[HEAD + 4] *= 1.05;
        foreach (int e in new[] { VW, VW + 6 }) { n[e + 1] -= 3; n[e + 4] *= 0.8; n[e + 3] *= 1.05; }
        foreach (int e in new[] { VW + 12, VW + 17 }) { n[e + 2] *= 1.06; n[e + 3] *= 1.04; }
        return n;
    }
    static Rig() {
        var g0 = A(0, 0, 0);
        Add("front", Front, "ac", "", 0, A(0, -92, 24, -84, 32, -58, 37, -32, 24, -16, 0, -13, -24, -16, -37, -32, -32, -58, -24, -84),
            A(26, -30, 14, 28, -20, 12.5, 31, -11, 11.5), A(15, -52, 12, 16, -28, 12.5, 16, -12, 13.5), A(-26, -30, 14, -28, -20, 12.5, -31, -11, 11.5), A(-15, -52, 12, -16, -28, 12.5, -16, -12, 13.5),
            Hook(24, -26, 1, 0.92, 0), g0, A(0, -130, -0.05, 1, 1, 0.03, 0.1));
        double[] qh = A(-14, -34, 12, -13, -24, 11.5, -12, -16, 11), qf = A(34, -40, 12, 37, -26, 12, 39, -14, 12), qn = A(-32, -38, 17, -35, -22, 14, -31, -12, 13.5), qm = A(14, -56, 13, 15, -30, 12.5, 18, -12, 13.5);
        Add("quarter", Quarter, "ab", "", 0, A(18, -92, 38, -78, 42, -52, 28, -28, 0, -18, -28, -18, -46, -32, -42, -54, -20, -72, 0, -86), qh, qf, qn, qm, Hook(-32, -36, -1, 0.98, 0.1), g0, A(14, -130, 0.06));
        Add("side", Side, "ab", "", 0, A(34, -86, 48, -64, 40, -40, 16, -26, -20, -23, -50, -28, -62, -48, -50, -68, -22, -72, 8, -78),
            A(-28, -38, 13, -26, -24, 12, -24, -12, 11.5), A(34, -44, 13, 37, -28, 12, 40, -12, 11.5), A(-44, -46, 19, -50, -26, 14, -44, -12, 13.5), A(18, -54, 14, 17, -30, 12.5, 22, -12, 13.5),
            Hook(-46, -50, -1, 0.95, 0.3), g0, A(34, -124, 0.02));
        Add("back", BackV, "acbd", "", 1, A(0, -92, 25, -84, 35, -58, 41, -32, 28, -13, 0, -9, -28, -13, -41, -32, -35, -58, -25, -84),
            A(22, -30, 15, 25, -20, 14, 27, -12, 13), A(14, -40, 12, 15, -26, 12, 16, -16, 12), A(-22, -30, 15, -25, -20, 14, -27, -12, 13), A(-14, -40, 12, -15, -26, 12, -16, -16, 12),
            Hook(6, -40, 1, 0.92, 0.12), g0, A(0, -130, 0.05));
        double[] sb = A(0, -96, 23, -88, 33, -62, 45, -34, 42, -10, 0, -4, -42, -10, -45, -34, -33, -62, -23, -88), sh = A(34, -12, 12, 29, -11, 12, 24, -10, 12.5), sn = A(-34, -12, 12, -29, -11, 12, -24, -10, 12.5),
            sf = A(11, -58, 11, 12, -30, 11, 13, -11, 12.5), sm = A(-11, -58, 11, -12, -30, 11, -13, -11, 12.5), st = Hook(28, -24, 1, 0.98, 0);
        Add("sit", Front, "ac", "", 0, sb, sh, sf, sn, sm, st, g0, A(0, -134, -0.05, 1, 1, 0.06, 0.14));
        Add("sitTurn", Quarter, "ac", "", 0, sb, sh, sf, sn, sm, Hook(-28, -24, -1, 0.98, 0), g0, A(8, -134, 0.1));
        Add("walk", Side, "ab", "", 0, A(36, -90, 49, -68, 42, -44, 16, -30, -20, -27, -48, -33, -60, -52, -48, -72, -20, -76, 10, -82),
            A(-28, -42, 14, -28, -26, 12.5, -26, -12, 12.5), A(32, -48, 13, 34, -28, 12, 36, -12, 12), A(-42, -48, 19, -48, -28, 14, -46, -12, 13.5), A(22, -56, 14.5, 24, -32, 13, 24, -12, 14),
            Hook(-44, -54, -1, 0.98, 0.5), g0, A(34, -130, -0.09, 1, 1, -0.08));
        Add("run", Side, "ab", "", 0, A(54, -82, 64, -60, 52, -38, 18, -30, -26, -33, -60, -38, -72, -56, -58, -74, -22, -76, 18, -80),
            A(-50, -46, 14, -78, -32, 12.5, -104, -30, 12.5), A(50, -46, 13, 78, -34, 12, 104, -40, 12.5), A(-54, -50, 19, -80, -22, 14, -108, -10, 13.5), A(40, -50, 14.5, 66, -22, 13, 92, -14, 14),
            Hook(-58, -60, -1, 1, 0.08), A(-8, -16, 0), A(54, -120, 0.14, 1.05, 0.96, -0.62, -0.5));
        Add("gather", Side, "ab", "", 0, A(34, -92, 46, -70, 40, -48, 14, -42, -14, -42, -38, -38, -50, -56, -42, -80, -14, -96, 12, -98),
            A(-28, -46, 14, -8, -32, 12.5, 18, -20, 12.5), A(30, -50, 13, 22, -32, 12, 4, -16, 12.5), A(-34, -52, 19, -22, -30, 14, 4, -14, 13.5), A(24, -54, 14.5, 8, -34, 13, -14, -20, 14),
            Hook(-42, -62, -1, 1, 0.45), g0, A(42, -128, 0.04, 0.97, 1.03, -0.4, -0.3));
        Add("jump", Quarter, "ab", "", 0, A(46, -92, 59, -70, 50, -46, 18, -32, -22, -28, -54, -32, -67, -51, -54, -70, -22, -74, 14, -84),
            A(-44, -42, 14, -62, -18, 12.5, -60, 6, 12.5), A(48, -60, 13, 86, -60, 12, 122, -72, 13.5), A(-52, -44, 19, -80, -24, 14, -96, -2, 13.5), A(34, -54, 14.5, 64, -34, 13, 92, -34, 14.5),
            Hook(-52, -50, -1, 1, 0.3), A(-4, -46, -0.34), A(8, -178, -0.12, 0.98, 1.04, -0.12, 0.12, 1.12, 1.12, 0.82));
        Add("crouch", Side, "ab", "", 0, A(36, -58, 50, -42, 44, -22, 18, -14, -20, -14, -50, -20, -66, -44, -54, -66, -24, -62, 8, -56),
            A(-32, -34, 14, -24, -20, 12.5, -16, -12, 12), A(38, -30, 13, 52, -18, 12, 66, -11, 12), A(-46, -40, 19, -52, -22, 15, -40, -12, 13.5), A(24, -34, 14, 38, -20, 13, 54, -12, 13.5),
            Hook(-52, -48, -1, 0.95, 0.35), g0, A(44, -84, 0.08, 1.04, 0.95, -0.3, -0.2, 0.95, 1.06, 1.1));
        Add("startled", Quarter, "ab", "", 0, A(18, -98, 38, -84, 42, -56, 28, -32, 0, -24, -28, -26, -46, -40, -42, -62, -20, -80, 0, -92),
            A(-14, -38, 12, 4, -22, 11.5, 16, -6, 12), A(34, -56, 12, 56, -46, 12, 74, -40, 13), A(-32, -42, 17, -50, -26, 14, -60, -8, 13.5), A(14, -56, 13, 8, -34, 12.5, -8, -16, 13.5),
            Hook(-34, -48, -1, 1, 0.95), g0, A(14, -142, -0.1, 0.96, 1.07, 0.08, -0.08, 1.25, 1.18, 0.55));
        Add("sleep", Quarter, "abcd", "", 2, A(-14, -86, 22, -76, 46, -46, 42, -12, 10, -2, -28, -1, -66, -7, -86, -34, -76, -64, -48, -82),
            A(-20, -24, 12, -14, -16, 12, -8, -13, 12), A(20, -26, 12, 30, -18, 12, 38, -14, 12), A(-46, -30, 18, -46, -22, 16, -40, -18, 14), A(14, -26, 12, 26, -16, 12, 40, -13, 12),
            A(-78, -40, 11, -94, -24, 11.5, -82, -9, 12, -56, -6, 12.2, -28, -7, 12.6, 0, -9, 13, 26, -12, 13.4, 48, -18, 13.5), g0, A(40, -62, 0.14, 1.02, 0.95, -0.12, 0.1, 0.9));
        Add("hug", Front, "ac", "bd", 0, sb, sh, A(24, -66, 11, 76, -104, 12, 58, -168, 13.5), sn, A(-24, -66, 11, -76, -104, 12, -58, -168, 13.5), st, g0, A(0, -124, 0, 1.03, 0.94, -0.4, 0.4, 0.8));
        Add("roll", Front, "ac", "bd", 0, A(0, -112, 40, -100, 62, -66, 52, -26, 28, -8, 0, -4, -28, -8, -52, -26, -62, -66, -40, -100), A(38, -24, 13, 46, -18, 13, 34, -12, 14), A(34, -52, 12, 42, -38, 12, 24, -30, 14), A(-38, -24, 13, -46, -18, 13, -34, -12, 14), A(-34, -52, 12, -42, -38, 12, -24, -30, 14),
            A(30, -16, 12, 50, -14, 12, 62, -26, 12, 68, -42, 12, 68, -58, 12, 62, -72, 12, 54, -82, 12, 46, -88, 12), g0, A(0, -92, 0, 1, 0.96, -0.3, 0.3, 0.7));
        Add("held", Front, "ac", "bd", 0, A(0, -96, 24, -88, 36, -62, 42, -34, 28, -14, 0, -9, -28, -14, -42, -34, -36, -62, -24, -88), A(20, -28, 13, 24, -8, 12.5, 24, 10, 13), A(26, -70, 12, 42, -54, 12, 46, -34, 13.5), A(-20, -28, 13, -24, -8, 12.5, -24, 10, 13), A(-26, -70, 12, -42, -54, 12, -46, -34, 13.5),
            A(18, -22, 11, 34, -6, 11.5, 48, 8, 12, 60, 14, 12.3, 72, 10, 12.6, 78, -2, 13, 74, -14, 13.3, 64, -18, 13.5), g0, A(0, -134, 0, 1, 1, 0.12, -0.12, 0.9));
        Add("wave", Front, "ac", "b", 0, sb, sh, A(20, -66, 12, 66, -80, 12, 98, -122, 14), sn, sm, st, g0, A(-6, -134, -0.16, 1, 1, 0.05, 0.12));
    }

    // ---- shapes ----
    static bool outline;                                                // first pass of the optional white edge: strokes only
    static Coat coat;                                                   // the coat being drawn
    static readonly Pen EdgePen = new Pen(Color.White, 8.5f) { LineJoin = LineJoin.Round };
    static readonly Brush Clear = new SolidBrush(Color.Transparent);
    static PointF F(double x, double y) { return new PointF((float)x, (float)y); }
    static void Turn(Graphics g, double rad) { g.RotateTransform((float)(rad * 180 / Math.PI)); }
    static void Ink(Graphics g, GraphicsPath p, Brush b) { if (outline) g.DrawPath(EdgePen, p); else g.FillPath(b, p); }

    static void Blob(Graphics g, double[] v, Brush fill) {
        int n = v.Length / 2; const double k = 0.17;
        using (var path = new GraphicsPath(FillMode.Winding)) {
            for (int i = 0; i < n; i++) {
                int a = (i + n - 1) % n * 2, b = i * 2, d = (i + 1) % n * 2, e = (i + 2) % n * 2;
                path.AddBezier(F(v[b], v[b + 1]), F(v[b] + (v[d] - v[a]) * k, v[b + 1] + (v[d + 1] - v[a + 1]) * k), F(v[d] - (v[e] - v[b]) * k, v[d + 1] - (v[e + 1] - v[b + 1]) * k), F(v[d], v[d + 1]));
            }
            path.CloseFigure(); Ink(g, path, fill);
        }
    }

    // tip = second colour from tipAt (0..1 along the tube) to the end; ring = coloured bands
    static void Tube(Graphics g, double[] v, double gap, double crease, Color fill, Color tip, double tipAt, Color ring) {
        int n = v.Length / 3, m = (n - 1) * 10 + 1; var s = new double[m, 3];
        for (int i = 0, o = 0; i < n - 1; i++) for (int j = 0; j < 10; j++, o++) {
            double t = j / 10.0; int a = Math.Max(0, i - 1) * 3, b = i * 3, d = (i + 1) * 3, e = Math.Min(n - 1, i + 2) * 3;
            for (int q = 0; q < 3; q++) s[o, q] = 0.5 * (2 * v[b + q] + (v[d + q] - v[a + q]) * t + (2 * v[a + q] - 5 * v[b + q] + 4 * v[d + q] - v[e + q]) * t * t + (3 * v[b + q] - v[a + q] - 3 * v[d + q] + v[e + q]) * t * t * t);
        }
        for (int q = 0; q < 3; q++) s[m - 1, q] = v[(n - 1) * 3 + q];
        if (gap > 0 && !outline) using (var cut = new GraphicsPath(FillMode.Winding)) {
            for (int i = 0; i < m; i++) {
                double u = (i / (m - 1.0) - crease) / 0.25; if (u <= 0) continue;
                float r = (float)(s[i, 2] + gap * Math.Min(1, u)); cut.AddEllipse((float)s[i, 0] - r, (float)s[i, 1] - r, r * 2, r * 2);
            }
            g.CompositingMode = CompositingMode.SourceCopy; g.FillPath(Clear, cut); g.CompositingMode = CompositingMode.SourceOver;
        }
        Strip(g, s, 0, m - 1, true, true, fill); if (outline) return;
        if (!ring.IsEmpty) for (int i = 1; i < 5; i++) { int c = (int)(m * (i * 0.2 + 0.04)); Strip(g, s, c, c + (int)(m * 0.08), false, false, ring); }
        if (tipAt < 1) Strip(g, s, (int)(m * tipAt), m - 1, true, true, tip);
    }
    static void Strip(Graphics g, double[,] s, int from, int to, bool capA, bool capB, Color fill) {
        const int C = 9; int m = to - from + 1, last = s.GetLength(0) - 1; var pts = new List<PointF>(); var back = new List<PointF>(); double ang = 0, a0 = 0;
        for (int i = from; i <= to; i++) {
            int q = Math.Min(i + 1, last), o = Math.Max(i - 1, 0); ang = Math.Atan2(s[q, 1] - s[o, 1], s[q, 0] - s[o, 0]); if (i == from) a0 = ang;
            double nx = -Math.Sin(ang) * s[i, 2], ny = Math.Cos(ang) * s[i, 2]; pts.Add(F(s[i, 0] + nx, s[i, 1] + ny)); back.Add(F(s[i, 0] - nx, s[i, 1] - ny));
        }
        if (capB) for (int i = 0; i < C; i++) { double w = ang + Math.PI / 2 - Math.PI * (i + 1) / (C + 1); pts.Add(F(s[to, 0] + Math.Cos(w) * s[to, 2], s[to, 1] + Math.Sin(w) * s[to, 2])); }
        back.Reverse(); pts.AddRange(back);
        if (capA) for (int i = 0; i < C; i++) { double w = a0 - Math.PI / 2 - Math.PI * (i + 1) / (C + 1); pts.Add(F(s[from, 0] + Math.Cos(w) * s[from, 2], s[from, 1] + Math.Sin(w) * s[from, 2])); }
        using (var path = new GraphicsPath(FillMode.Winding)) { path.AddPolygon(pts.ToArray()); Ink(g, path, Coat.Solid(fill)); }
    }

    static GraphicsPath EarPath(double w, double h, double r) {
        var p = new GraphicsPath();
        p.AddBezier(F(-w, 14), F(-w * 1.02, -h * 0.3), F(-w * 0.5, -h * 0.78), F(-r, -h + r * 0.7));
        PointF a = F(-r, -h + r * 0.7), q = F(0, -h - r * 0.55), b = F(r, -h + r * 0.8);
        p.AddBezier(a, F(a.X + (q.X - a.X) * 2 / 3, a.Y + (q.Y - a.Y) * 2 / 3), F(b.X + (q.X - b.X) * 2 / 3, b.Y + (q.Y - b.Y) * 2 / 3), b);
        p.AddBezier(b, F(w * 0.62, -h * 0.72), F(w * 1.05, -h * 0.28), F(w, 14)); p.CloseFigure(); return p;
    }
    static void Ear(Graphics g, double x, double y, double rot, double w, double h, double inner, Color fill) {
        var st = g.Save(); g.TranslateTransform((float)x, (float)y); Turn(g, rot); w *= 1.12; h *= 0.84;
        using (var p = EarPath(w, h, 11)) Ink(g, p, Coat.Solid(fill));
        double m = Math.Abs(inner);
        if (m > 0.1 && !outline) { g.TranslateTransform((float)(inner * w * 0.14), (float)(-h * 0.1)); using (var p = EarPath(w * 0.42 * m, h * 0.58 * m, 3 * m)) g.FillPath(Coat.Solid(coat.Inner), p); }
        g.Restore(st);
    }

    static void Eye(Graphics g, Look s, double[] n, int o, double es, double ps, int side) {
        double rx = n[o + 2], ry = n[o + 3]; if (rx < 3 || outline) return;
        var st = g.Save(); g.TranslateTransform((float)n[o], (float)n[o + 1]); Turn(g, n[o + 4]);
        using (var pen = new Pen(coat.Line, s.Eyes == "dizzy" ? 3.4f : 5f) { StartCap = LineCap.Round, EndCap = LineCap.Round, LineJoin = LineJoin.Round }) {
            if (s.Eyes == "closed") g.DrawBezier(pen, F(-rx * 0.8, 1), F(-rx * 0.27, 10.3), F(rx * 0.27, 10.3), F(rx * 0.8, 1));
            else if (s.Eyes == "happy") g.DrawBezier(pen, F(-rx * 0.8, 7), F(-rx * 0.27, -9), F(rx * 0.27, -9), F(rx * 0.8, 7));
            else if (s.Eyes == "squeeze") g.DrawLines(pen, new[] { F(side * rx * 0.7, -11), F(-side * rx * 0.6, 0), F(side * rx * 0.7, 11) });
            else if (s.Eyes == "dizzy") {
                var pts = new PointF[50]; for (int i = 0; i < 50; i++) { double a = i * 0.3; pts[i] = F(Math.Cos(a + s.Time * 9) * a * 1.3 * rx / 21, Math.Sin(a + s.Time * 9) * a * 1.3); }
                g.DrawLines(pen, pts);
            } else if (s.Eyes == "angry") {                             // the same eyes, cut off by a frown
                foreach (bool pupil in new[] { false, true }) {
                    double w = pupil ? rx * 0.6 : rx * es, h = pupil ? ry * 0.62 : ry * es; var pts = new PointF[40];
                    for (int i = 0; i < 40; i++) { double a = i * Math.PI / 20, x = Math.Cos(a) * w, y = Math.Sin(a) * h + (pupil ? 3 : 0); pts[i] = F(x, Math.Max(y, -ry * 0.22 - side * x * 0.5)); }
                    g.FillPolygon(pupil ? Brushes.Black : Coat.Solid(coat.Eye), pts);
                }
            } else {
                g.ScaleTransform(1, (float)Math.Max(0.07, 1 - s.Blink));
                Oval(g, Coat.Solid(coat.Eye), 0, 0, rx * es, ry * es); Oval(g, Brushes.Black, s.LookX * rx * 0.25, s.LookY * ry * 0.21, rx * 0.72 * ps, ry * 0.76 * ps);
            }
        }
        g.Restore(st);
    }
    static void Oval(Graphics g, Brush b, double x, double y, double rx, double ry) { g.FillEllipse(b, (float)(x - rx), (float)(y - ry), (float)rx * 2, (float)ry * 2); }

    static double[] Skull(double bump) {
        var v = new double[40];
        for (int i = 0; i < 20; i++) {
            double a = i / 20.0 * Math.PI * 2, cs = Math.Cos(a), sn = Math.Sin(a), d = (a - 0.3 + Math.PI) % (Math.PI * 2) - Math.PI;
            v[i * 2] = Math.Sign(cs) * Math.Pow(Math.Abs(cs), 0.94) * (69 + sn * 6) + bump * Math.Exp(-d * d / 0.12); v[i * 2 + 1] = Math.Sign(sn) * Math.Pow(Math.Abs(sn), 0.97) * 56;
        }
        return v;
    }
    static void Head(Graphics g, Look s, double[] n, double dx, double dy, bool back) {
        int h = HEAD, v = VW; var st = g.Save();
        g.TranslateTransform((float)(n[h] + dx), (float)(n[h + 1] + dy)); Turn(g, n[h + 2] + s.Tilt); g.ScaleTransform((float)(n[h + 3] * 1.1), (float)(n[h + 4] * 1.1));
        double turn = back ? 0 : (n[v + 12] + n[v + 17]) / 2; var edge = outline ? EdgePen : null; if (s.Wear != null && n[h + 1] < -76) s.Wear.Under(g, edge, turn);
        Ear(g, n[v + 6], n[v + 7], n[v + 8] + n[h + 6] + s.Twitch, n[v + 9], n[v + 10] * n[h + 7], n[v + 11], coat.EarR);
        Ear(g, n[v], n[v + 1], n[v + 2] + n[h + 5], n[v + 3], n[v + 4] * n[h + 7], n[v + 5], coat.EarL);
        Blob(g, Skull(n[v + 22]), coat.HeadBrush(back, (n[v + 12] + n[v + 17]) / 2));
        Eye(g, s, n, v + 12, n[h + 8], n[h + 9], -1); Eye(g, s, n, v + 17, n[h + 8], n[h + 9], 1);
        if (s.Wear != null) s.Wear.Over(g, edge, turn, new[] { n[v + 12], n[v + 13], back ? 0 : n[v + 14], n[v + 15] }, new[] { n[v + 17], n[v + 18], back ? 0 : n[v + 19], n[v + 20] });
        g.Restore(st);
    }

    public static void Draw(Graphics g, Look s) { lock (P) Both(g, s); }      // the desktop cat and the preview draw from different threads
    static void Both(Graphics g, Look s) {
        coat = s.Coat; EdgePen.Color = coat.Edge; if (s.Edge) { outline = true; Pass(g, s); outline = false; }
        Pass(g, s);
    }

    static void Pass(Graphics g, Look s) {
        Pose p = s.Pose; var n = (double[])p.N.Clone(); double bob = 0, sway = 0;
        if (s.Gait != null) {
            var G = s.Gait; bob = -Math.Abs(Math.Sin(G.Phase)) * G.Up * 0.42; sway = G.Frontal ? Math.Sin(G.Phase) * 5 : 0;
            int[] legs = { HF, FF, HN, FN }; double[] shift = { 0, Math.PI, Math.PI, 0 };
            for (int i = 0; i < 4; i++) {
                double a = G.Phase + shift[i], dx = G.Frontal ? 0 : Math.Sin(a) * G.Step, up = Math.Max(0, Math.Cos(a)) * G.Up; int o = legs[i];
                n[o + 6] += dx; n[o + 7] -= up; n[o + 3] += dx * 0.45; n[o + 4] -= up * 0.55;
            }
        }
        for (int i = 0; i < 20; i += 2) { double k = Math.Min(1, -n[i + 1] / 80); n[i] += sway * k + Math.Sign(n[i]) * s.Breathe * 0.5; n[i + 1] += (bob - s.Breathe) * k; }
        if (s.Wave >= 0) { double w = Math.Sin(s.Wave * 13); n[FF + 6] += w * 11; n[FF + 7] -= Math.Abs(w) * 7; n[FF + 3] += w * 3; }
        for (int i = 8; i <= 16; i += 2) n[i] += s.Wiggle;

        Action<char, double> leg = (c, gap) => { int o = c == 'a' ? HF : c == 'b' ? FF : c == 'c' ? HN : FN; var v = new double[9]; Array.Copy(n, o, v, 0, 9); Tube(g, v, gap, 0.55, c == 'a' || c == 'c' ? coat.Hind : coat.Front, coat.Paw, coat.Sock, Color.Empty); };
        Action<double> tail = gap => {
            double bx = n[TAIL], by = n[TAIL + 1]; var v = new double[24];
            for (int i = 0; i < 8; i++) {                               // the swing grows towards the tip
                double x = n[TAIL + i * 3] - bx, y = n[TAIL + i * 3 + 1] - by, a = s.Wag * (0.3 + i / 7.0 * 0.9);
                v[i * 3] = bx + x * Math.Cos(a) - y * Math.Sin(a); v[i * 3 + 1] = by + bob * 0.5 + x * Math.Sin(a) + y * Math.Cos(a); v[i * 3 + 2] = n[TAIL + i * 3 + 2];
            }
            Tube(g, v, gap, 0.04, coat.Tail, coat.Tip, coat.TipAt, coat.Ring);
        };
        Action<Action> group = f => { var q = g.Save(); g.TranslateTransform((float)n[GROUP], (float)n[GROUP + 1]); Turn(g, n[GROUP + 2]); f(); g.Restore(q); };
        Action face = () => Head(g, s, n, sway * 1.5, bob * 1.25 - s.Breathe * 1.4 + s.Nod, p.Back);

        var st = g.Save(); g.TranslateTransform(0, (float)-s.Lift);
        if (s.Spin != 0) { g.TranslateTransform(0, -72); Turn(g, s.Spin); g.TranslateTransform(0, 72); }
        if (s.Swing != 0) { g.TranslateTransform(0, -160); Turn(g, s.Swing); g.TranslateTransform(0, 160); }   // hanging from the pointer
        double flat = Math.Abs(s.Dir) < 0.5 ? (s.Dir < 0 ? -0.5 : 0.5) : s.Dir;
        g.ScaleTransform((float)(flat * (1 - s.Squash * 0.75)), (float)(1 + s.Squash)); Turn(g, s.Rot);
        if (p.Back) face();
        group(() => {
            if (p.TailTop == 0) tail(0);
            foreach (char c in "abcd") if (p.Under.IndexOf(c) >= 0) leg(c, 0);
            var b = new double[20]; Array.Copy(n, b, 20); Blob(g, b, coat.BodyBrush(p.Back, (n[VW + 12] + n[VW + 17]) / 2));
            foreach (char c in "abcd") if (p.Under.IndexOf(c) < 0 && p.Top.IndexOf(c) < 0) leg(c, 2.2);
            if (p.TailTop == 1) tail(2.4);
        });
        if (!p.Back) face();
        group(() => { foreach (char c in p.Top) leg(c, 2.4); if (p.TailTop == 2) tail(2.6); });
        g.Restore(st);
    }
}
