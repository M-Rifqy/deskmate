// The cat's coats: flat colours for each part, plus painted patterns for the face and body. Same shape and poses for all of them.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;

class Coat {
    public string Id, En, In; public Color Head, Body, Front, Hind, Paw, Tail, Tip, EarL, EarR, Inner, Eye, Line, Edge, Stage, Ring = Color.Empty;
    public bool Bib;                                                    // the body pattern is a chest: it turns with the face and is hidden from behind
    public double Sock = 2, TipAt = 2;                                  // where along a leg or the tail the second colour starts; above 1 = never
    Action<Graphics> face, nape, body; TextureBrush faceB, napeB, bodyB;
    const int Half = 150, Res = 2;                                      // patterns cover 300 x 300 units, two pixels per unit

    static TextureBrush Make(Color ground, Action<Graphics> art) {
        using (var b = new Bitmap(Half * 2 * Res, Half * 2 * Res, PixelFormat.Format32bppPArgb)) using (var g = Graphics.FromImage(b)) {
            g.Clear(ground); g.SmoothingMode = SmoothingMode.AntiAlias; g.ScaleTransform(Res, Res); g.TranslateTransform(Half, Half); art(g); g.Flush(); return new TextureBrush(b, WrapMode.TileFlipXY);
        }
    }
    static Brush At(TextureBrush b, double x, double y) { b.ResetTransform(); b.TranslateTransform((float)x - Half, (float)y - Half); b.ScaleTransform(1f / Res, 1f / Res); return b; }
    // shift = how far the face is turned to the side
    public Brush HeadBrush(bool back, double shift) {
        var art = back ? nape : face; if (art == null) return Solid(Head);
        if (back) return At(napeB ?? (napeB = Make(Head, nape)), 0, 0); return At(faceB ?? (faceB = Make(Head, face)), shift, 0);
    }
    public Brush BodyBrush(bool back, double shift) { return body == null || Bib && back ? Solid(Body) : At(bodyB ?? (bodyB = Make(Body, body)), Bib ? shift : 0, -48); }
    static readonly Dictionary<int, SolidBrush> solids = new Dictionary<int, SolidBrush>();
    public static Brush Solid(Color c) { SolidBrush b; if (!solids.TryGetValue(c.ToArgb(), out b)) solids[c.ToArgb()] = b = new SolidBrush(c); return b; }

    static Color C(int rgb) { return Color.FromArgb(255, rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255); }
    static void Spot(Graphics g, Color c, double x, double y, double rx, double ry, double turn) {
        var q = g.Save(); g.TranslateTransform((float)x, (float)y); g.RotateTransform((float)turn); g.FillEllipse(Solid(c), (float)-rx, (float)-ry, (float)rx * 2, (float)ry * 2); g.Restore(q);
    }
    static void Stripe(Graphics g, Color c, float w, float x1, float y1, float x2, float y2, float x3, float y3) { using (var p = new Pen(c, w) { StartCap = LineCap.Round, EndCap = LineCap.Round }) g.DrawBezier(p, x1, y1, x2, y2, x2, y2, x3, y3); }
    static void Muzzle(Graphics g, Color c, Color nose) {
        Spot(g, c, -12, 42, 19, 15, 0); Spot(g, c, 12, 42, 19, 15, 0); using (var p = new GraphicsPath()) { p.AddBezier(-6, 31, -3, 29, 3, 29, 6, 31); p.AddBezier(6, 31, 5, 36, 2, 38, 0, 38); p.AddBezier(0, 38, -2, 38, -5, 36, -6, 31); g.FillPath(Solid(nose), p); }
    }

    public static readonly Coat[] All = Build();
    public static Coat Find(string id) { foreach (var c in All) if (c.Id == id) return c; return All[0]; }
    static Coat[] Build() {
        Color ink = Color.Black, white = Color.White, snow = C(0xFFFBF4), pink = C(0xF2A0A0), brown = C(0x4A2C1A);
        Color rust = C(0xCB6420), cream = C(0xFFE8C9), coal = C(0x35323A), ginger = C(0xEE9038), bean = C(0x6A4F43);
        return new[] {
            new Coat { Id = "black", En = "Black", In = "Hitam", Head = ink, Body = ink, Front = ink, Hind = ink, Tail = ink, EarL = ink, EarR = ink, Paw = ink, Inner = white, Eye = white, Line = white, Edge = white, Stage = C(0xF4C45C) },
            new Coat { Id = "orange", En = "Orange tabby", In = "Oranye", Head = C(0xF39C45), Body = C(0xEA8C35), Front = C(0xF39C45), Hind = C(0xEA8C35), Tail = C(0xEA8C35), Ring = rust, Paw = cream, Sock = 0.72, EarL = C(0xEA8C35), EarR = C(0xEA8C35), Inner = C(0xFFC9A3), Eye = white, Line = brown, Edge = white, Stage = C(0x8CC9D6),
                face = g => { Stripe(g, rust, 9, 0, -62, 0, -48, 0, -34); Stripe(g, rust, 8, -19, -60, -18, -48, -14, -38); Stripe(g, rust, 8, 19, -60, 18, -48, 14, -38); foreach (int s in new[] { -1, 1 }) { Stripe(g, rust, 7, s * 82, 14, s * 70, 14, s * 58, 18); Stripe(g, rust, 7, s * 82, 30, s * 68, 31, s * 54, 32); } Muzzle(g, cream, C(0xD9695F)); },
                nape = g => { foreach (int x in new[] { -28, 0, 28 }) Stripe(g, rust, 10, x, -62, x * 0.9f, -30, x * 0.8f, 0); },
                body = g => { foreach (int s in new[] { -1, 1 }) for (int i = 0; i < 3; i++) Stripe(g, rust, 8, s * 90, -18 + i * 20, s * 70, -16 + i * 20, s * 56, -10 + i * 20); foreach (int x in new[] { -34, -12, 10 }) Stripe(g, rust, 8, x, -62, x - 2, -38, x + 2, -22); } },
            new Coat { Id = "calico", En = "Calico", In = "Calico", Head = snow, Body = C(0xF3EBDF), Front = snow, Hind = C(0xF3EBDF), Tail = ginger, Paw = snow, Tip = coal, TipAt = 0.62, EarL = coal, EarR = ginger, Inner = pink, Eye = C(0xF7C948), Line = brown, Edge = brown, Stage = C(0x93C9A5),
                face = g => { Spot(g, coal, -52, -38, 44, 38, -20); Spot(g, ginger, 54, -30, 40, 46, 25); Muzzle(g, white, C(0xE98A8A)); },
                nape = g => { Spot(g, coal, -40, -30, 42, 36, -20); Spot(g, ginger, 42, -10, 36, 44, 20); },
                body = g => { Spot(g, ginger, -62, 8, 30, 28, 20); Spot(g, coal, 58, -14, 30, 24, -20); Spot(g, coal, -26, -46, 26, 18, 10); Spot(g, ginger, 22, -44, 18, 16, 0); } },
            new Coat { Id = "tuxedo", En = "Tuxedo", In = "Tuxedo", Head = C(0x1D1C22), Body = C(0x1D1C22), Front = C(0x1D1C22), Hind = C(0x1D1C22), Tail = C(0x1D1C22), Tip = white, TipAt = 0.8, Paw = white, Sock = 0.42, Bib = true, EarL = C(0x1D1C22), EarR = C(0x1D1C22), Inner = pink, Eye = C(0xC9E265), Line = white, Edge = white, Stage = C(0xEFA6A0),
                face = g => { using (var p = new GraphicsPath()) { p.AddBezier(0, -36, 6, -4, 10, 16, 34, 34); p.AddBezier(34, 34, 40, 60, 20, 74, 0, 74); p.AddBezier(0, 74, -20, 74, -40, 60, -34, 34); p.AddBezier(-34, 34, -10, 16, -6, -4, 0, -36); g.FillPath(Solid(white), p); } Muzzle(g, white, C(0xE98A8A)); },
                body = g => Spot(g, white, 0, -8, 25, 50, 0) },
            new Coat { Id = "ragdoll", En = "Ragdoll", In = "Ragdoll", Head = C(0xFBF1E2), Body = C(0xF1E3D0), Front = C(0xFBF1E2), Hind = C(0xF1E3D0), Tail = bean, Paw = bean, Sock = 0.7, EarL = bean, EarR = bean, Inner = C(0xE8B7A6), Eye = C(0x7CC4F2), Line = brown, Edge = brown, Stage = C(0x86A9DC),
                face = g => { Spot(g, C(0x8A6B5B), -30, 2, 33, 36, 12); Spot(g, C(0x8A6B5B), 30, 2, 33, 36, -12); Spot(g, C(0xFBF1E2), 0, -30, 9, 26, 0); Muzzle(g, C(0xFBF1E2), C(0xD98880)); } },
            new Coat { Id = "gray", En = "Gray", In = "Abu-abu", Head = C(0x8792A3), Body = C(0x7A8597), Front = C(0x8792A3), Hind = C(0x7A8597), Tail = C(0x7A8597), Paw = C(0x8792A3), EarL = C(0x7A8597), EarR = C(0x7A8597), Inner = C(0xE3B9BC), Eye = C(0xFFC24D), Line = C(0x2B303A), Edge = white, Stage = C(0xF0B98A) },
        };
    }
}
