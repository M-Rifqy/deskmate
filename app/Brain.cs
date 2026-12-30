// What the cat does. No window code here: Step() takes the pointer and the clock, Paint() draws the result.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;

class Bit { public string Kind; public double X, Y, VX, VY, Life, T; }

class Brain {
    public const double Box = 460, Ground = 0.86;                       // drawing area around the cat, in units of U pixels
    public double X, Y, U = 1; public string State = "sit";
    public bool Follow = true, React = true, Edge;
    public Action<string> Sound = n => { };
    double t, time, vx, vy, yaw, dir = 1, phase, lookX, lookY, tilt, rot, lift, blink, nextBlink = 2, cool = 3, love, shake, sq, sqv, nextIdle = 4, twitch;
    double mx, my, still, lastDx, ox, oy, lx, ly, clickCool, wheelCool; int dirTo = 1; bool run, moved; string view = "front";
    Pose pose = Rig.P["sit"]; readonly List<Bit> bits = new List<Bit>(); readonly Random rnd = new Random();

    static double Clamp(double v, double a, double b) { return Math.Max(a, Math.Min(b, v)); }
    static double Wrap(double a) { return Math.Atan2(Math.Sin(a), Math.Cos(a)); }
    static double Ease(double rate, double dt) { return 1 - Math.Exp(-rate * dt); }
    void Go(string s) { State = s; t = 0; }
    bool Calm { get { return State == "sit" || State == "chase" || State == "pet" || State == "wave" || State == "tail"; } }
    void Pop(string kind, double up) { bits.Add(new Bit { Kind = kind, X = X + (rnd.NextDouble() - 0.5) * 70 * U, Y = Y - up * U, VX = (rnd.NextDouble() - 0.5) * 50 * U, VY = (-40 - rnd.NextDouble() * 30) * U, Life = 1.3 }); }
    void Dust() { for (int s = -1; s < 2; s += 2) for (int i = 0; i < 2; i++) bits.Add(new Bit { Kind = "dust", X = X + s * 26 * U, Y = Y - 3 * U, VX = s * (60 + i * 50) * U, VY = (-18 - i * 16) * U, Life = 0.4 }); }

    public void Hello() { Go("wave"); sqv += 3; }
    public void Hug() { Go("hug"); sqv -= 4; }
    public bool Resting { get { return bits.Count == 0 && (State == "sit" || State == "sleep") && Math.Abs(sq) < 0.004 && t > 1 && still > 0.7; } }

    // area = usable part of the monitor the pointer is on
    public void Step(double dt, double px, double py, bool click, bool wheel, Rectangle area) {
        time += dt; t += dt; still += dt; cool -= dt; clickCool -= dt; wheelCool -= dt;
        double ddx = px - mx, ddy = py - my, d = Math.Sqrt(ddx * ddx + ddy * ddy); mx = px; my = py;
        if (!moved) { moved = true; d = 0; }
        if (d >= 1) {
            still = 0; nextIdle = 4;
            if (ddx * lastDx < 0 && Math.Abs(ddx) > 25 * U) shake += 1;  // quick changes of direction
            if (ddx != 0) lastDx = ddx;
            if (Dist(mx - X, my - (Y - 90 * U)) < 80 * U && d < 45 * U) love += d / U;
        }
        // aim just below the pointer; near the bottom edge aim beside it, so the pointer never covers the face
        double tx = mx, ty = my + 150 * U;
        if (ty > area.Bottom - 14 * U) tx += (mx < (area.Left + area.Right) / 2.0 ? 1 : -1) * 120 * U * Math.Min(1, (ty - area.Bottom + 14 * U) / (60 * U));
        tx = Clamp(tx, area.Left + 90 * U, area.Right - 90 * U); ty = Clamp(ty, area.Top + 185 * U, area.Bottom - 4 * U);
        if (!Follow) { tx = X; ty = Y; }
        double dx = tx - X, dy = ty - Y, dist = Dist(dx, dy);
        love = Math.Max(0, love - 60 * dt); shake = Math.Max(0, shake - 2.5 * dt);
        bool close = Dist(mx - X, my - (Y - 90 * U)) < 260 * U;

        if (State == "sleep" && (dist > 150 * U || d >= 1 && close)) { Go("sit"); sqv += 5; Sound("meow3"); }
        if (React && click && close && clickCool < 0 && State != "hug" && State != "leap") { clickCool = 7; still = 0; Go("startled"); sqv += 6; Sound("meow2"); }
        if (React && wheel && close && wheelCool < 0 && Calm && State != "tail") { wheelCool = 14; still = love = 0; Go("tail"); }
        if (Calm && shake > 5 && close) { shake = 0; Go("dizzy"); }
        else if (Calm && love > 150 && State != "pet") { Go("pet"); Sound("purr"); }

        double want = 0;
        if (State == "sit" || State == "wave") {
            if (dist > 130 * U) { Go("chase"); sqv += 3; }
            else if (State == "wave") { if (t > 1.9) Go("sit"); }
            else if (still > 14) { Go("sleep"); sqv -= 4; }
            else if (still > nextIdle) { nextIdle = still + 5; if (rnd.NextDouble() < 0.65) Hello(); else Go("tail"); }
        } else if (State == "chase") {
            want = Clamp(dist * 2.6, 90 * U, 620 * U);
            if (dist < 14 * U) { Go("sit"); sqv -= 4; }
            else if (cool < 0 && dist > 110 * U && dist < 240 * U && still > 0.25) { Go("crouch"); sqv -= 3; cool = 9; }
        } else if (State == "crouch") {
            if (t > 0.75) { ox = X; oy = Y; lx = tx; ly = ty; Go("leap"); sqv += 7; Sound("meow3"); }
        } else if (State == "leap") {
            double k = Math.Min(1, t / 0.46); X = ox + (lx - ox) * k; Y = oy + (ly - oy) * k; lift = Math.Sin(k * Math.PI) * 62;
            if (k == 1) { lift = 0; sqv -= 9; Dust(); Go("land"); }
        } else if (State == "land") { if (t > 0.35) Go("sit"); }
        else if (State == "startled") {
            double k = Math.Min(1, t / 0.5), was = lift; lift = Math.Sin(k * Math.PI) * 85;
            if (k == 1) { lift = 0; if (was > 1) { sqv -= 9; Dust(); } }
            if (t > 0.95) Go("sit");
        } else if (State == "pet") { if (rnd.NextDouble() < dt * 2.5) Pop("heart", 165); if (love < 5 && t > 1) Go("sit"); }
        else if (State == "tail") { if (dist > 180 * U && still < 0.3) Go("chase"); else if (t > 1.9) { Go(rnd.NextDouble() < 0.4 ? "dizzy" : "sit"); sqv -= 4; } }
        else if (State == "dizzy") { if (t > 2) Go("sit"); }
        else if (State == "hug") { if (t > 2.4) { Go("sit"); sqv += 4; } }
        else if (State == "sleep") { if (rnd.NextDouble() < dt * 0.7) Pop("z", 110); }

        double e = Ease(6, dt), n = dist < 1e-6 ? 1 : dist; vx += (dx / n * want - vx) * e; vy += (dy / n * want - vy) * e;
        if (State == "chase") { X += vx * dt; Y += vy * dt; }
        double sp = Dist(vx, vy) / U; run = sp > 270; phase += dt * (run ? 15 : 6 + sp * 0.03);

        double y = yaw;                                                 // which side of the cat we see
        if (State == "chase" && sp > 25) y = Math.Atan2(vx, vy); else if (State == "tail") y = Wrap(t * 13);
        else if (State == "crouch") y = dx < 0 ? -1.57 : 1.57; else if (State == "sit") y = 0;
        yaw = State == "tail" ? y : Wrap(yaw + Wrap(y - yaw) * Ease(12, dt));
        double ay = Math.Abs(yaw), hx = (mx - X) / U, hy = (my - (Y - 105 * U)) / U, hd = Math.Max(1e-6, Dist(hx, hy));
        if (ay > 0.38 && ay < 2.65) dirTo = Math.Sign(yaw);
        view = ay < 0.38 ? "front" : ay < 1.1 ? "quarter" : ay < 2.65 ? "side" : "back";
        Pose to; double rate = 14, lean = 0;
        if (State == "chase" || State == "tail") {
            to = Rig.P[view];
            if (view == "side") { to = Rig.P["walk"]; lean = Clamp(vy / U / 560, -0.3, 0.3); if (run) { to = Pose.Mix(Rig.P["gather"], Rig.P["run"], (Math.Sin(phase) + 1) / 2); rate = 30; } }
            if (State == "tail") { rate = 34; lean = 0.16; }
        } else if (State == "sit" || State == "pet") { bool turn = Math.Abs(hx) > 75; to = Rig.P[turn ? "sitTurn" : "sit"]; if (turn) dirTo = Math.Sign(hx); }
        else to = Rig.P[State == "dizzy" ? "sit" : State == "land" ? "side" : State == "leap" ? "jump" : State];
        if (State == "startled" || State == "leap") rate = 30;
        if (State == "startled" && t > 0.55) { to = Rig.P["quarter"]; rate = 18; }
        pose = Pose.Ease(pose, to, Ease(rate, dt)); dir += (dirTo - dir) * Ease(State == "tail" ? 40 : 22, dt); rot += (lean - rot) * Ease(10, dt);

        sqv += (-240 * sq - 13 * sqv) * dt; sq = Clamp(sq + sqv * dt, -0.34, 0.3);   // springy squash and stretch
        double f = Math.Min(1, hd / 60) / hd, le = Ease(18, dt); lookX += (hx * f - lookX) * le; lookY += (hy * f - lookY) * le;
        double ti = State == "sit" ? Math.Sin(time * 0.8) * 0.09 : State == "pet" ? Math.Sin(time * 4) * 0.1 : State == "wave" ? Math.Sin(time * 6.5) * 0.06 : State == "dizzy" ? Math.Sin(time * 6) * 0.2 : State == "chase" ? Math.Sin(phase) * 0.05 : 0;
        tilt += (ti - tilt) * Ease(12, dt);
        if (time > nextBlink) { blink = 1.2; nextBlink = time + 2 + rnd.NextDouble() * 4; if (rnd.NextDouble() < 0.5) twitch = 1; }
        blink = Math.Max(0, blink - dt * 7); twitch = Math.Max(0, twitch - dt * 3);
        foreach (var b in bits) { b.T += dt; b.X += b.VX * dt; b.Y += b.VY * dt; }
        bits.RemoveAll(b => b.T > b.Life);
    }
    static double Dist(double x, double y) { return Math.Sqrt(x * x + y * y); }

    // draws into a square of Box * U pixels whose ground point is the cat's position
    public void Paint(Graphics g) {
        g.SmoothingMode = SmoothingMode.AntiAlias; g.PixelOffsetMode = PixelOffsetMode.HighQuality; g.Clear(Color.Transparent);
        double sp = Dist(vx, vy) / U; bool walking = State == "chase" || State == "tail";
        var home = g.Save(); g.TranslateTransform((float)(Box * U / 2), (float)(Box * U * Ground)); var mid = g.Save(); g.ScaleTransform((float)(0.8 * U), (float)(0.8 * U));
        Rig.Draw(g, new Look {
            Pose = pose, Dir = dir, Squash = sq, Rot = rot, Lift = lift, Time = time, Tilt = tilt, LookX = lookX * dirTo, LookY = lookY, Blink = Math.Min(1, blink), Edge = Edge,
            Eyes = State == "sleep" ? "closed" : State == "pet" || State == "wave" ? "happy" : State == "dizzy" ? "dizzy" : State == "hug" ? "squeeze" : "open",
            Gait = walking && !(run && view == "side") ? new Gait { Phase = phase * (State == "tail" ? 2 : 1), Step = view == "quarter" ? 13 : 20, Up = Clamp(6 + sp * 0.05, 8, 20), Frontal = view == "front" || view == "back" } : null,
            Wag = State == "sleep" ? 0 : Math.Sin(time * (State == "crouch" ? 11 : walking ? 7 : 2.2)) * (State == "tail" ? 0.05 : 0.14),
            Breathe = walking ? 0 : Math.Sin(time * (State == "sleep" ? 1.7 : 2.8)) * (State == "sleep" ? 2.6 : 1.5),
            Wave = State == "wave" ? t : -1, Wiggle = State == "crouch" ? Math.Sin(t * 26) * 4 : 0, Twitch = Math.Sin(twitch * 18) * twitch * 0.2,
        });
        g.Restore(mid);
        if (State == "startled" && t < 0.6) using (Pen ink = new Pen(Color.Black, (float)(6 * U)) { StartCap = LineCap.Round, EndCap = LineCap.Round }, rim = new Pen(Color.White, (float)(10 * U)) { StartCap = LineCap.Round, EndCap = LineCap.Round })
            foreach (Pen pen in new[] { rim, ink }) foreach (double a in new[] { -0.45, -0.8, -1.15 }) {
                double cx = dirTo * 52, cy = -165 - lift * 0.8;
                g.DrawLine(pen, (float)((cx + dirTo * Math.Cos(a) * 34) * U), (float)((cy + Math.Sin(a) * 34) * U), (float)((cx + dirTo * Math.Cos(a) * 50) * U), (float)((cy + Math.Sin(a) * 50) * U));
            }
        foreach (var b in bits) {
            int alpha = (int)(255 * Clamp(1 - b.T / b.Life, 0, 1)); var q = g.Save(); g.TranslateTransform((float)(b.X - X), (float)(b.Y - Y)); g.ScaleTransform((float)U, (float)U);
            if (b.Kind == "dust") { float r = (float)(4 + b.T * 14); using (var br = new SolidBrush(Color.FromArgb(alpha, 225, 225, 225))) g.FillEllipse(br, -r, -r, r * 2, r * 2); }
            else using (var path = new GraphicsPath()) {
                if (b.Kind == "heart") { path.AddBezier(0, 9, -20, -4, -9, -17, 0, -7); path.AddBezier(0, -7, 9, -17, 20, -4, 0, 9); }
                else { float z = (float)(6 + b.T * 4); path.AddLines(new[] { new PointF(-z, -z), new PointF(z, -z), new PointF(-z, z), new PointF(z, z) }); }
                if (b.Kind == "heart") using (var br = new SolidBrush(Color.FromArgb(alpha, 232, 52, 78))) g.FillPath(br, path);
                else foreach (float w in new[] { 8f, 4f }) using (var pen = new Pen(Color.FromArgb(alpha, w > 5 ? Color.White : Color.Black), w) { LineJoin = LineJoin.Round, StartCap = LineCap.Round, EndCap = LineCap.Round }) g.DrawPath(pen, path);
            }
            g.Restore(q);
        }
        g.Restore(home);
    }
}
