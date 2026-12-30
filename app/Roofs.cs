// Tops of other programs' windows, for her to sit on. Only positions and sizes are read, never titles or contents.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Forms;

class Roof { public long Id; public double L, R; public Rectangle Win, Area; public double Y { get { return Win.Top; } } }   // L..R = the part of the top edge you can see

static class Roofs {
    [StructLayout(LayoutKind.Sequential)] struct Rect { public int L, T, R, B; }
    delegate bool Each(IntPtr h, IntPtr p);
    [DllImport("user32.dll")] static extern bool EnumWindows(Each f, IntPtr p);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsZoomed(IntPtr h);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out Rect r);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
    [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr h, int a, out int v, int size);

    // where a window is now; false when it is closed, minimised, maximised or on another virtual desktop
    public static bool Where(long id, out Rectangle at) {
        var h = new IntPtr(id); Rect r; int cloaked; at = Rectangle.Empty;
        if (!IsWindowVisible(h) || IsIconic(h) || IsZoomed(h) || !GetWindowRect(h, out r)) return false;
        if (DwmGetWindowAttribute(h, 14, out cloaked, 4) == 0 && cloaked != 0) return false;
        at = Rectangle.FromLTRB(r.L, r.T, r.R, r.B); return true;
    }

    public static List<Roof> Look() {
        var wins = new List<KeyValuePair<long, Rectangle>>(); var full = new HashSet<long>(); var name = new StringBuilder(64);   // front to back
        EnumWindows((h, p) => {
            Rect r; int cloaked; if (!IsWindowVisible(h) || IsIconic(h) || (Native.GetWindowLong(h, -20) & 0xA0) != 0 || !GetWindowRect(h, out r) || r.R <= r.L || r.B <= r.T) return true;   // skips tool windows and click-through overlays
            if (DwmGetWindowAttribute(h, 14, out cloaked, 4) == 0 && cloaked != 0) return true;
            name.Length = 0; GetClassName(h, name, 64); string n = name.ToString(); if (n == "Progman" || n == "WorkerW" || n == "Shell_TrayWnd") return true;
            long id = h.ToInt64(); if (IsZoomed(h)) full.Add(id); wins.Add(new KeyValuePair<long, Rectangle>(id, Rectangle.FromLTRB(r.L, r.T, r.R, r.B))); return true;
        }, IntPtr.Zero);
        var areas = new List<Rectangle>(); foreach (var s in Screen.AllScreens) areas.Add(s.WorkingArea); return Tops(wins, full, areas);
    }

    public static List<Roof> Tops(List<KeyValuePair<long, Rectangle>> wins, HashSet<long> full, List<Rectangle> areas) {
        var all = new List<Roof>();
        for (int i = 0; i < wins.Count; i++) {
            var w = wins[i].Value; if (full.Contains(wins[i].Key) || w.Width < 200 || w.Height < 120) continue;
            foreach (var a in areas) {
                if (w.Top < a.Top || w.Top >= a.Bottom || w.Right <= a.Left || w.Left >= a.Right) continue;
                var free = new List<double[]> { new double[] { Math.Max(w.Left, a.Left), Math.Min(w.Right, a.Right) } };
                for (int j = 0; j < i; j++) {                           // windows in front hide parts of the edge
                    var b = wins[j].Value; if (b.Top > w.Top + 2 || b.Bottom <= w.Top) continue; var rest = new List<double[]>();
                    foreach (var f in free) { if (b.Right <= f[0] || b.Left >= f[1]) { rest.Add(f); continue; } if (b.Left > f[0]) rest.Add(new[] { f[0], (double)b.Left }); if (b.Right < f[1]) rest.Add(new[] { (double)b.Right, f[1] }); }
                    free = rest;
                }
                foreach (var f in free) all.Add(new Roof { Id = wins[i].Key, L = f[0], R = f[1], Win = w, Area = a });
            }
        }
        return all;
    }
}
