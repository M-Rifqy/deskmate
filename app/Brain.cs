// What the cat does. No window code here: Step() takes the pointer and the clock, Paint() draws the result.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;

class Note { public string State, Text; public double Length; }
class Bit { public string Kind; public double X, Y, VX, VY, Life, T; }

class Brain {
    public const double Box = 460, Ground = 0.86;                       // drawing area around the cat, in units of U pixels
    public double X, Y, U = 1; public string State = "sit";
    public bool Follow = true, React = true, Edge; public Coat Coat = Coat.All[0]; public Wear Wear = new Wear(); public double Full = 1; public bool Meter, Weak; public string Food = "fish";   // Full: 0..1, Weak: starving, so slow
    public Action<string> Sound = n => { };
    double t, time, vx, vy, yaw, dir = 1, phase, lookX, lookY, tilt, rot, lift, blink, nextBlink = 2, cool = 3, love, shake, sq, sqv, nextIdle = 4, twitch;
    double mx, my, still, lastDx, ox, oy, lx, ly, clickCool, wheelCool; double spin, spinTo; int spinDir = 1, turns; int dirTo = 1; bool run, moved; string view = "front";
    Pose pose = Rig.P["sit"]; readonly List<Bit> bits = new List<Bit>(); readonly Random rnd = new Random();

    // things she has to tell you, one after the other: a speech bubble plus a pose ("break", "drink" or "wave")
    readonly Queue<Note> notes = new Queue<Note>(); Note note; double noteT; Rectangle room; bool focus; double homeX, homeY;
    public void Tell(string state, string text, double length) { notes.Enqueue(new Note { State = state, Text = text, Length = length }); }
    // while you focus she works on her laptop in the corner and leaves the pointer alone
    public bool Focus {
        get { return focus; }
        set { focus = value; if (value) { homeX = Follow && room.Width > 0 ? room.Right - 110 * U : X; homeY = Follow && room.Width > 0 ? room.Bottom - 6 * U : Y; } else if (State == "work") Go("sit"); }
    }
    // asleep where she is until you wake her, whatever the pointer does
    bool nap;
    public bool Nap { get { return nap; } set { if (nap == value) return; nap = value; still = 0; if (value) { if (Calm) { Go("sleep"); sqv -= 4; } } else if (State == "sleep") { Go("sit"); sqv += 5; Sound("meow3"); } } }
    // the toy that is out, if any. Yarn: chase, pounce, bat it away. Laser: she goes for the pointer itself. Box: she jumps in and stays.
    Toy toy; double rest; public int Kicks; int streak;
    public Toy Toy { get { return toy; } set { toy = value; rest = 0; streak = 0; still = 0; if (value != null) Nap = false; if (State == "box") { Go("sit"); sqv += 4; } } }
    bool Playing(string kind) { return toy != null && toy.Kind == kind && !focus && !nap && rest <= 0; }
    // picked up: she hangs from the pointer and swings; too long and she gets cross. Let go and she drops, with whatever speed you gave her.
    double swing, swingV, wasVx, dropV; bool cross; public bool Wait; public string Grumble = "Put me down!";
    public bool Held { get { return State == "held"; } }
    public void Grab() { on = goal = aim = null; ClimbIn = Math.Max(ClimbIn, 30); Go("held"); note = null; cross = false; wasVx = vx = vy = 0; still = love = shake = 0; sqv += 6; Sound("meow2"); }
    public void Release() {
        if (!Held) return; double s = Dist(vx, vy), most = 1500 * U; if (s > most) { vx *= most / s; vy *= most / s; }
        dropV = Math.Min(260, s / U * 0.25); if (note != null && note.State == "held") note = null; double feet = Y - lift * 0.8 * U;
        var under = !Climb || s > 500 * U ? null : Tops.Find(w => X > w.L && X < w.R && w.R - w.L > 100 * U && w.Y > w.Area.Top + 90 * U && feet > w.Y - 220 * U && feet < w.Y + 35 * U);
        if (under != null) { Y = feet; Drop(under); return; } Go("fall");
    }
    void Carry(double dt, Rectangle area) {
        double k = Ease(20, dt), x = X, y = Y - lift * 0.8 * U, nx = x + (Clamp(mx, area.Left + 40 * U, area.Right - 40 * U) - x) * k, ny = y + (Math.Min(my + 128 * U, area.Bottom - 4 * U) - y) * k;
        if (dt > 0) { double e = Ease(12, dt); vx += ((nx - x) / dt - vx) * e; vy += ((ny - y) / dt - vy) * e; }
        X = nx; Y = Math.Min(ny + 60 * U, area.Bottom - 4 * U); lift = Math.Max(0, (Y - ny) / (0.8 * U));
        swingV += (-70 * swing - 3.2 * swingV) * dt + (vx - wasVx) / U * 0.006; wasVx = vx; if (cross) swingV += Math.Sin(time * 19) * 26 * dt; swing = Clamp(swing + swingV * dt, -0.8, 0.8); still = 0;
        if (!cross && t > 4) { cross = true; Sound("meow2"); note = new Note { State = "held", Text = Grumble, Length = 3 }; noteT = 0; }
        if (cross && rnd.NextDouble() < dt * 1.6) Pop("cross", 190 + lift * 0.8);
    }
    // windows she can sit on. Now and then, while the pointer rests, she runs to one, climbs its side and stays on top for a while.
    public List<Roof> Tops = new List<Roof>(); public bool Climb = true; public double ClimbIn = 20; Roof on, goal, aim; double goalX, goalT, upT, stay, floorY, dropY;
    public bool Up { get { return on != null; } }
    public long Watching { get { var w = on ?? goal ?? aim; return w == null ? 0 : w.Id; } }
    public void Track(long id, bool alive, Rectangle now) {             // that window moved, changed size or went away
        if (!alive) { Tops.RemoveAll(w => w.Id == id); return; }
        var mine = on ?? goal ?? aim; if (mine != null && mine.Id == id && mine.Win != now) {
            double l = now.Left - mine.Win.Left, both = l == now.Right - mine.Win.Right ? l : 0; if (on != null) { X += both; Y += now.Top - mine.Win.Top; } else goalX += both; if (State == "climb") { X += both; Y += now.Top - mine.Win.Top; }
        }
        foreach (var w in Tops) if (w.Id == id) Move(w, now); if (mine != null && mine.Id == id && !Tops.Contains(mine)) Move(mine, now);
    }
    static void Move(Roof w, Rectangle now) { w.L += now.Left - w.Win.Left; w.R += now.Right - w.Win.Right; w.Win = now; }
    Roof Find(Roof w, double x) { return w == null ? null : Tops.Find(o => o.Id == w.Id && x > o.L - 10 * U && x < o.R + 10 * U && o.R - o.L > 80 * U && o.Y > o.Area.Top + 90 * U); }
    void Drop(Roof onto) {
        if (note != null && Busy) note = null; on = goal = null; aim = onto; goalX = X; floorY = Math.Min(room.Bottom - 4 * U, Y + 300 * U); dropY = lift = vx = vy = spin = 0; ClimbIn = 60 + rnd.NextDouble() * 60; Go("drop"); sqv += 5;
    }
    void Look() {                                                       // picks the nearest window that is big enough and has room above it
        Roof best = null; double least = 1e9, at = 0; ClimbIn = 5;
        foreach (var w in Tops) {
            if (w.R - w.L < 170 * U || w.Win.Height < 190 * U || w.Y < w.Area.Top + 150 * U || !w.Area.Contains((int)X, (int)Y - 8)) continue;
            double x = Math.Abs(X - w.L) < Math.Abs(X - w.R) ? w.L + 62 * U : w.R - 62 * U, far = Dist(x - X, w.Y + 250 * U - Y); if (far < least) { least = far; best = w; at = x; }
        }
        if (best != null) { goal = best; goalX = at; goalT = 0; }
    }
    // out of the way: while you type or the pointer rests she goes to a bottom corner, and comes back when the pointer moves
    public bool Typing; bool away; double wander, cornerX, typed = 99; double Pace { get { return Math.Max(U, 0.7); } }   // small cats still keep up
    void StepAside(double d, double dt, Rectangle area) {
        typed = Typing ? 0 : typed + dt; wander = Math.Max(0, wander - 40 * dt); if (!Typing) wander += d; if (wander > 24 || !Follow) away = false;
        if (away || !Follow || !Typing && still < 2.5 || focus || nap || toy != null || on != null || goal != null || note != null || biting != 0 || Held || Wait) return;
        double l = area.Left + 90 * U, r = area.Right - 90 * U, clear = 320 * U; bool left = X - l < r - X;
        if (my > area.Bottom - 300 * U && Math.Abs(mx - (left ? l : r)) < clear) left = !left; cornerX = left ? l : r; away = true; wander = 0;
    }
    // now and then she bites a resting pointer, trots around with it and puts it back; it is yours again the moment you move the mouse
    public bool Bite = true, Pressed; public PointF? Pull; int biting; double biteIn = 8, startX, startY, side; readonly List<PointF> route = new List<PointF>();
    public bool Carrying { get { return biting == 2; } }
    const double Mouth = 66, Chin = 71;                                 // where the pointer sits in her mouth
    public void LetGo() { if (biting == 2 && State == "carry") { Go("sit"); sqv += 5; still = 0; away = false; } biting = 0; Pull = null; biteIn = 45; }
    void Hunt(double dt, bool click, Rectangle area) {
        biteIn -= dt; bool no = !Bite || !Follow || Typing || click || Pressed || focus || nap || toy != null || note != null || notes.Count > 0 || Held || Wait || on != null || goal != null;
        if (biting == 2) { if (no || State != "carry") LetGo(); return; }
        if (biting == 1) { if (no || still < 0.1 || State != "sit" && State != "chase" && State != "vibe") { biting = 0; biteIn = 15; } return; }
        if (no || still < 6 || biteIn > 0 || typed < 4 || Weak || State != "sit" && State != "vibe") return;
        if (mx < area.Left + 20 || mx > area.Right - 20 || my < area.Top + 60 * U || my > area.Bottom - (Chin + 6) * U) return;
        startX = mx; startY = my; side = X < mx ? 1 : -1; if (mx - side * Mouth * U < area.Left + 60 * U) side = -1; else if (mx - side * Mouth * U > area.Right - 60 * U) side = 1;
        biting = 1; route.Clear(); double way = mx < (area.Left + area.Right) / 2.0 ? 1 : -1;
        for (int i = 0; i < 3; i++) route.Add(new PointF((float)Clamp(mx + (i == 1 ? -0.4 : 1) * way * (240 + rnd.NextDouble() * 260) * Pace, area.Left + 90 * U, area.Right - 90 * U), (float)Clamp(my + Chin * U + (rnd.NextDouble() - 0.5) * 360 * Pace, area.Top + 150 * U, area.Bottom - 4 * U)));
    }
    void Trot(double dt) {
        bool last = route.Count == 0; double gx = last ? startX - side * Mouth * U : route[0].X, gy = last ? startY + Chin * U : route[0].Y, dx = gx - X, dy = gy - Y, far = Dist(dx, dy), v = 300 * Pace;
        if (last && t > 0) { double s = startX > X ? 1 : -1; if (Math.Abs(startX - X) > 90 * U) side = s; } else if (Math.Abs(dx) > 20 * U) side = Math.Sign(dx);
        if (far <= v * dt + 1) { X = gx; Y = gy; if (last) { Pull = new PointF((float)startX, (float)startY); biting = 0; biteIn = 45; still = 3; Go("sit"); sqv += 5; Sound("pop"); return; } route.RemoveAt(0); }
        else { X += dx / far * v * dt; Y += dy / far * v * dt; }
        dirTo = (int)side; Pull = new PointF((float)(X + dir * Mouth * U), (float)(Y - (Chin + Math.Abs(Math.Sin(phase)) * 4) * U));
    }
    // vibing while something plays: a nod on every beat, and headphones when nothing else is on her head
    public bool Music; double beat, beatAt, demo; int swayTo = 1;
    public void Beat() { beat = 1; beatAt = time; swayTo = -swayTo; if (State == "vibe") { sqv -= 2.2; if (rnd.NextDouble() < 0.3) Pop("note", 165); } }
    void Bat() {                                                        // sends the yarn away from her, or back to the middle when it lies near an edge
        lock (toy) {
            if (toy.Held) return; double way = toy.X < X ? -1 : 1; if (toy.X < room.Left + 260 * U) way = 1; else if (toy.X > room.Right - 260 * U) way = -1;
            double up = (rnd.NextDouble() - 0.5) * 420; if (toy.Y > room.Bottom - 120 * U) up = -Math.Abs(up) - 60; else if (toy.Y < room.Top + 260 * U) up = Math.Abs(up) + 60;
            toy.VX = way * (420 + rnd.NextDouble() * 420) * U; toy.VY = up * U; Kicks++;
        }
        if (++streak >= 7) { streak = 0; rest = 14; }                   // tired; dragging the yarn wakes her interest again
    }
    void Roll(int way) { spinDir = way; spin = 0; spinTo = Math.PI * 2; turns = 1; still = love = 0; lift = 0; Go("roll"); Sound("meow3"); }
    // plays one reaction on the spot, for the preview in the Deskmate window
    public void Act(string s, string text) {
        note = null; notes.Clear(); Focus = false; lift = still = shake = 0; love = s == "pet" ? 200 : 0; demo = s == "vibe" ? 7 : 0; vx = vy = 0; Go("sit"); sqv += 5;
        if (s == "work") { focus = true; homeX = X; homeY = Y; } else if (text != null) Tell(s, text, 5); else if (s == "roll") { Roll(1); return; } else Go(s);
        if (s == "startled") Sound("meow2"); else if (s == "pet") Sound("purr");
    }
    bool Busy { get { return State == "break" || State == "drink" || State == "work" || State == "eat" || State == "hungry"; } }

    static double Clamp(double v, double a, double b) { return Math.Max(a, Math.Min(b, v)); }
    static double Wrap(double a) { return Math.Atan2(Math.Sin(a), Math.Cos(a)); }
    static double Ease(double rate, double dt) { return 1 - Math.Exp(-rate * dt); }
    void Go(string s) { State = s; t = 0; }
    bool Calm { get { return State == "sit" || State == "chase" || State == "pet" || State == "wave" || State == "tail" || State == "vibe"; } }
    void Pop(string kind, double up) { bits.Add(new Bit { Kind = kind, X = X + (rnd.NextDouble() - 0.5) * 70 * U, Y = Y - up * U, VX = (rnd.NextDouble() - 0.5) * 50 * U, VY = (-40 - rnd.NextDouble() * 30) * U, Life = 1.3 }); }
    void Dust() { for (int s = -1; s < 2; s += 2) for (int i = 0; i < 2; i++) bits.Add(new Bit { Kind = "dust", X = X + s * 26 * U, Y = Y - 3 * U, VX = s * (60 + i * 50) * U, VY = (-18 - i * 16) * U, Life = 0.4 }); }

    public void Hello() { Go("wave"); sqv += 3; }
    public void Hug() { Go("hug"); sqv -= 4; }
    public bool Resting { get { return bits.Count == 0 && note == null && (State == "sit" || State == "sleep" || State == "box") && Math.Abs(sq) < 0.004 && t > 1 && still > 0.7; } }

    // area = usable part of the monitor the pointer is on
    public void Step(double dt, double px, double py, bool click, int wheel, Rectangle area) {
        time += dt; t += dt; still += dt; cool -= dt; clickCool -= dt; wheelCool -= dt;
        double ddx = px - mx, ddy = py - my, d = Math.Sqrt(ddx * ddx + ddy * ddy); mx = px; my = py;
        if (!moved) { moved = true; d = 0; }
        if (biting == 2) d = ddx = 0;                                   // that was her, not you
        Pull = null; beat = Math.Max(0, beat - dt * 3.5); if ((Music || demo > 0) && time - beatAt > 0.75) Beat();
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
        room = area; Hunt(dt, click, area); StepAside(d, dt, area);
        rest -= rest > 0 && still < 60 ? dt : 0; if (toy != null && toy.Held && toy.Kind == "yarn") { rest = 0; streak = 0; still = 0; }
        bool yarn = Playing("yarn"), laser = Playing("laser"), box = Playing("box"); double gap = 130 * U, face = 0;
        if (toy != null && toy.Covers(mx, my, U)) click = false;
        // on a window, or on her way to one
        if (on != null) {
            var w = Find(on, X); area = on.Area; room = area; upT += dt;
            if (w == null || !Climb) { Drop(null); Sound("meow2"); }
            else {
                on = w; X = Clamp(X, w.L + 40 * U, Math.Max(w.L + 40 * U, w.R - 40 * U)); if (State != "leap") Y = w.Y; bool tight = notes.Count > 0 && Y < area.Top + 275 * U;
                if (State == "sleep" && !nap && (upT > stay && d >= 1 || focus || toy != null || tight)) { Go("sit"); sqv += 5; }
                if (Calm && note == null && !nap && (focus || toy != null || tight || upT > stay && (!Follow || Dist(tx - X, ty - Y) > 260 * U))) Drop(null);
            }
        } else if (goal != null) {
            goal = Find(goal, goalX); goalT += dt; if (goal != null && State != "climb" && State != "leap" && (!Climb || goalT > 12 || note != null || focus || nap || toy != null || State == "sleep")) goal = null;
            if (goal == null && State == "climb") Drop(null);
        } else if ((ClimbIn -= dt) < 0 && Climb && (State == "sit" || State == "vibe") && still > 1.2 && !Typing && biting == 0 && note == null && notes.Count == 0 && !focus && !nap && toy == null && !Wait) Look();
        if (yarn) { double side = X < toy.X ? -1 : 1; tx = Clamp(toy.X + side * 74 * U, area.Left + 60 * U, area.Right - 60 * U); ty = Clamp(toy.Y + Toy.R * U, area.Top + 150 * U, area.Bottom - 4 * U); gap = 36 * U; face = toy.X - X; }
        else if (laser) { tx = Clamp(mx, area.Left + 60 * U, area.Right - 60 * U); ty = Clamp(my + 30 * U, area.Top + 150 * U, area.Bottom - 4 * U); gap = 34 * U; }
        else if (box) { tx = toy.X; ty = toy.Y; gap = -1; }
        else if (toy != null && toy.Kind == "yarn" && !focus && !nap) { tx = X; ty = Y; }      // resting beside it
        if (away && toy == null) { tx = cornerX; ty = area.Bottom - 4 * U; gap = 40 * U; }
        if (biting == 1) { tx = mx - side * Mouth * U; ty = my + Chin * U; gap = 8 * U; }
        if (focus) { tx = homeX; ty = homeY; } else if (nap || !Follow && toy == null) { tx = X; ty = Y; }
        if (on != null) { tx = X; ty = Y; gap = 1e9; }
        else if (goal != null) { gap = 8 * U; tx = goalX; ty = Clamp(Y, goal.Y + 170 * U, Math.Max(goal.Y + 170 * U, Math.Min(Math.Min(goal.Win.Bottom, goal.Area.Bottom - 4 * U), goal.Y + 420 * U))); }
        if (Held || State == "fall" || State == "drop" || State == "climb" || State == "carry" || Wait && goal == null) { tx = X; ty = Y; gap = 1e9; } if (Wait || Held) click = false;
        double dx = tx - X, dy = ty - Y, dist = Dist(dx, dy);
        love = Math.Max(0, love - 60 * dt); shake = Math.Max(0, shake - 2.5 * dt);
        bool close = Dist(mx - X, my - (Y - 90 * U)) < 260 * U && !focus && !nap && note == null;

        if (State == "sleep" && !nap && Music) { Go("sit"); sqv += 5; }
        if (State == "sleep" && !nap && (dist > 150 * U || d >= 1 && close)) { Go("sit"); sqv += 5; Sound("meow3"); }
        if (React && click && close && clickCool < 0 && State != "hug" && State != "leap" && State != "climb" && State != "drop" && State != "carry") { clickCool = 7; still = 0; Go("startled"); sqv += 6; Sound("meow2"); }
        if (React && wheel != 0) {                                      // scrolling rolls her over; keep scrolling and she keeps rolling
            if (State == "roll") { if (turns < 4 && spinTo - spin < Math.PI) { spinTo += Math.PI * 2; turns++; } }
            else if (close && wheelCool < 0 && Calm) Roll(wheel);
        }
        if (Calm && shake > 5 && close) { shake = 0; Go("dizzy"); }
        else if (Calm && love > 150 && State != "pet") { Go("pet"); Sound("purr"); }

        if (note != null && (noteT += dt) > note.Length) { note = null; if (State != "work" && Busy) { Go("sit"); sqv += 3; } }
        if (note == null && notes.Count > 0 && (Calm || State == "sleep" || State == "work" || State == "box")) { note = notes.Dequeue(); noteT = 0; still = 0; Go(note.State); sqv += 6; Sound(note.State == "eat" ? "pop" : "meow3"); }
        if (note != null && !Held && on == null) Y += (Math.Max(Y, Math.Min(area.Bottom - 4 * U, area.Top + 275 * U)) - Y) * Ease(8, dt);   // keep the bubble on the screen
        if (focus && (State == "sit" || State == "pet" || State == "tail" || State == "sleep" || State == "box" || State == "vibe") && note == null) { if (dist > 20 * U) Go("chase"); else { Go("work"); sqv -= 3; } }

        double want = 0;
        if (State == "sit" || State == "wave") {
            if (note != null) { if (State == "wave" && t > 1.9) Go("sit"); }
            else if (dist > gap || yarn && t > 0.35 && toy.Speed < 60 * U) { Go("chase"); sqv += 3; }
            else if (State == "wave") { if (t > 1.9) Go("sit"); }
            else if ((Music || demo > 0) && !nap && State == "sit" && t > 0.5) Go("vibe");
            else if (nap || still > 14 && !yarn) { Go("sleep"); sqv -= 4; }
            else if (still > nextIdle) { nextIdle = still + 5; if (rnd.NextDouble() < 0.65) Hello(); else Go("tail"); }
        } else if (State == "vibe") {
            demo -= dt; if (dist > gap) { Go("chase"); sqv += 3; } else if (!Music && demo <= 0) Go("sit");
        } else if (State == "carry") Trot(dt);
        else if (State == "held") { Carry(dt, area); }
        else if (State == "fall") {
            dropV -= 1500 * dt; lift = Math.Max(0, lift + dropV * dt); X = Clamp(X + vx * dt, area.Left + 90 * U, area.Right - 90 * U); Y = Clamp(Y + vy * dt, area.Top + 185 * U, area.Bottom - 4 * U);
            if (lift <= 0) { bool hard = Dist(vx, vy) > 900 * U; vx = vy = 0; sqv -= 10; Dust(); cool = 3; clickCool = 1; Go(hard ? "dizzy" : "land"); }
        }
        else if (State == "drop") {                                     // off a window, or out of your hand onto one
            if (aim != null && (aim = Find(aim, X)) != null) floorY = aim.Y; dropY += 1900 * U * dt; Y = Y < floorY ? Math.Min(floorY, Y + dropY * dt) : floorY;
            if (Y >= floorY) { on = aim; aim = null; if (on != null) { upT = 0; stay = 25 + rnd.NextDouble() * 25; } sqv -= 10; Dust(); cool = 3; Go("land"); }
        }
        else if (State == "climb") {
            Y -= (150 + 120 * Math.Abs(Math.Sin(phase))) * (Weak ? 0.5 : 1) * U * dt; X += (goalX - X) * Ease(10, dt); still = Math.Min(still, 2);
            if (Y < goal.Y + 95 * U) { ox = X; oy = Y; Go("leap"); sqv += 7; Sound("meow3"); }
        }
        else if (State == "chase") {
            want = Clamp(dist * 2.6, 90 * U, (away ? 430 : 620) * Pace) * (Weak ? 0.45 : laser || yarn ? 1.3 : 1);
            if (goal != null) { if (dist < 14 * U) { Go("climb"); sqv += 4; } }
            else if (biting == 1) { if (dist < 14 * U) { biting = 2; dirTo = (int)side; Go("carry"); sqv -= 4; Sound("meow3"); } }
            else if (yarn && dist < 40 * U) { if (toy.Speed < 90 * U || toy.Held) { Go("crouch"); sqv -= 3; } }
            else if (box && dist < 180 * U && !toy.Held) { ox = X; oy = Y; lx = tx; ly = ty; Go("leap"); sqv += 7; }
            else if (laser && cool < 0 && still > 0.12 && dist > 50 * U && dist < 260 * U) { Go("crouch"); sqv -= 3; cool = 2.2; }
            else if (dist < 14 * U && !box) { Go("sit"); sqv -= 4; }
            else if (cool < 0 && !focus && !away && dist > 110 * U && dist < 240 * U && still > 0.25) { Go("crouch"); sqv -= 3; cool = 9; }
        } else if (State == "crouch") {
            if (yarn && toy.Speed > 200 * U) Go("chase");
            else if (t > (yarn || laser ? 0.45 : 0.75)) { ox = X; oy = Y; lx = yarn ? toy.X - Math.Sign(face) * 34 * U : tx; ly = ty; Go("leap"); sqv += 7; Sound("meow3"); }
        } else if (State == "leap") {
            if (box) { lx = toy.X; ly = toy.Y; } if (goal != null) { lx = goalX; ly = goal.Y; } double k = Math.Min(1, t / 0.46); X = ox + (lx - ox) * k; Y = oy + (ly - oy) * k; lift = Math.Sin(k * Math.PI) * 62;
            if (k == 1) { lift = 0; sqv -= 9; Dust(); if (yarn) Bat(); Go(box ? "box" : "land"); if (box) still = 0; if (goal != null) { on = goal; goal = null; upT = 0; stay = 25 + rnd.NextDouble() * 25; ClimbIn = 60; } }
        } else if (State == "land") { if (t > 0.35) Go("sit"); }
        else if (State == "box") {                                      // carried along when you move the box
            if (toy == null || toy.Kind != "box") Go("sit"); else { if (Math.Abs(toy.X - X) + Math.Abs(toy.Y - Y) > 1) still = Math.Min(still, 5); X = toy.X; Y = toy.Y; vx = vy = 0; if (Snug && rnd.NextDouble() < dt * 0.7) Pop("z", 130); }
        }
        else if (State == "startled") {
            double k = Math.Min(1, t / 0.5), was = lift; lift = Math.Sin(k * Math.PI) * 85;
            if (k == 1) { lift = 0; if (was > 1) { sqv -= 9; Dust(); } }
            if (t > 0.95) Go("sit");
        } else if (State == "pet") { if (rnd.NextDouble() < dt * 2.5) Pop("heart", 165); if (love < 5 && t > 1) Go("sit"); }
        else if (State == "tail") { if (dist > 180 * U && still < 0.3) Go("chase"); else if (t > 1.9) { Go(rnd.NextDouble() < 0.4 ? "dizzy" : "sit"); sqv -= 4; } }
        else if (State == "roll") {
            double a = Math.Min(spinTo - spin, 10.5 * dt); spin += a; if (rnd.NextDouble() < dt * 5) Dust();
            if (spinTo - spin < 1e-6) { wheelCool = 1.5; Go(turns > 2 ? "dizzy" : "sit"); spin = 0; sqv -= 5; Dust(); }
        }
        else if (State == "dizzy") { if (t > 2) Go("sit"); }
        else if (State == "hug") { if (t > 2.4) { Go("sit"); sqv += 4; } }
        else if (State == "sleep") { if (rnd.NextDouble() < dt * 0.7) Pop("z", 110); }

        double e = Ease(Held || State == "fall" ? 0 : 6, dt), n = dist < 1e-6 ? 1 : dist; if (!Held) { swing += (0 - swing) * Ease(12, dt); if (Math.Abs(swing) < 0.002) swing = 0; } vx += (dx / n * want - vx) * e; vy += (dy / n * want - vy) * e;
        if (State == "chase") { X += vx * dt; Y += vy * dt; }
        double sp = Dist(vx, vy) / U; run = sp > 270 && State != "carry"; phase += dt * (State == "climb" || State == "carry" ? 11 : run ? 15 : 6 + sp * 0.03);

        double y = yaw;                                                 // which side of the cat we see
        if (State == "chase" && sp > 25) y = Math.Atan2(vx, vy); else if (State == "climb") y = Math.PI; else if (State == "carry") y = side * 1.57; else if (State == "tail") y = Wrap(t * 13);
        else if (State == "crouch") y = (yarn ? face : dx) < 0 ? -1.57 : 1.57; else if (State == "sit" || State == "vibe" || State == "box" || Held || State == "fall" || State == "drop" || State == "roll" || Busy) y = 0;
        yaw = State == "tail" ? y : Wrap(yaw + Wrap(y - yaw) * Ease(12, dt));
        double ay = Math.Abs(yaw), hx = (mx - X) / U, hy = (my - (Y - 105 * U)) / U, hd = Math.Max(1e-6, Dist(hx, hy));
        if (ay > 0.38 && ay < 2.65) dirTo = Math.Sign(yaw);
        view = ay < 0.38 ? "front" : ay < 1.1 ? "quarter" : ay < 2.65 ? "side" : "back";
        Pose to; double rate = 14, lean = 0;
        if (State == "chase" || State == "tail" || State == "climb" || State == "carry") {
            to = Rig.P[view];
            if (view == "side") { to = Rig.P["walk"]; lean = Clamp(vy / U / 560, -0.3, 0.3); if (run) { to = Pose.Mix(Rig.P["gather"], Rig.P["run"], (Math.Sin(phase) + 1) / 2); rate = 30; } }
            if (State == "tail") { rate = 34; lean = 0.16; }
        } else if (State == "sit" || State == "pet") { bool turn = Math.Abs(hx) > 75; to = Rig.P[turn ? "sitTurn" : "sit"]; if (turn) dirTo = Math.Sign(hx); }
        else to = Rig.P[State == "dizzy" || State == "vibe" || Busy ? "sit" : State == "land" ? "side" : State == "leap" ? "jump" : State == "box" ? "roll" : State == "fall" || State == "drop" ? "held" : State];
        if (State == "startled" || State == "leap" || State == "roll" || Held) rate = 30;
        if (State == "startled" && t > 0.55) { to = Rig.P["quarter"]; rate = 18; }
        pose = Pose.Ease(pose, to, Ease(rate, dt)); dir += (dirTo - dir) * Ease(State == "tail" ? 40 : 22, dt); rot += (lean - rot) * Ease(10, dt);

        sqv += (-240 * sq - 13 * sqv) * dt; sq = Clamp(sq + sqv * dt, -0.34, 0.3);   // springy squash and stretch
        if (Busy) { hx = State == "work" ? Math.Sin(time * 1.3) * 25 : 0; hy = State == "work" ? 70 : State == "drink" ? 60 : State == "eat" ? 80 : State == "hungry" ? -60 : 0; hd = Math.Max(1e-6, Dist(hx, hy)); }
        double f = Math.Min(1, hd / 60) / hd, le = Ease(18, dt); lookX += (hx * f - lookX) * le; lookY += (hy * f - lookY) * le;
        double ti = State == "sit" ? Math.Sin(time * 0.8) * 0.09 : State == "pet" ? Math.Sin(time * 4) * 0.1 : State == "wave" ? Math.Sin(time * 6.5) * 0.06 : State == "box" ? Math.Sin(time * 0.8) * 0.08 : State == "dizzy" ? Math.Sin(time * 6) * 0.2 : State == "chase" ? Math.Sin(phase) * 0.05 : State == "vibe" || State == "work" && Music ? swayTo * 0.17 : State == "work" ? Math.Sin(time * 1.3) * 0.05 : State == "break" ? Math.Sin(time * 4) * 0.08 : 0;
        tilt += (ti - tilt) * Ease(12, dt);
        if (time > nextBlink) { blink = 1.2; nextBlink = time + 2 + rnd.NextDouble() * 4; if (rnd.NextDouble() < 0.5) twitch = 1; }
        blink = Math.Max(0, blink - dt * 7); twitch = Math.Max(0, twitch - dt * 3);
        foreach (var b in bits) { b.T += dt; b.X += b.VX * dt; b.Y += b.VY * dt; }
        bits.RemoveAll(b => b.T > b.Life);
    }
    bool Snug { get { return nap || still > 14; } }                     // asleep in the box
    static double Dist(double x, double y) { return Math.Sqrt(x * x + y * y); }

    // draws into a square of Box * U pixels whose ground point is the cat's position
    public void Paint(Graphics g) {
        g.SmoothingMode = SmoothingMode.AntiAlias; g.PixelOffsetMode = PixelOffsetMode.HighQuality; g.Clear(Color.Transparent);
        double sp = Dist(vx, vy) / U; bool walking = State == "chase" || State == "tail" || State == "climb" || State == "carry";
        var home = g.Save(); g.TranslateTransform((float)(Box * U / 2), (float)(Box * U * Ground)); var mid = g.Save(); g.ScaleTransform((float)(0.8 * U), (float)(0.8 * U));
        if (State == "box") Toy.Back(g);
        bool vibing = State == "vibe" || State == "work" && Music; var wear = vibing && Wear.Head == "none" ? Wear.With("head", "phones") : Wear;
        Rig.Draw(g, new Look {
            Pose = pose, Dir = dir, Squash = sq, Rot = rot, Lift = State == "box" ? 30 : lift, Time = time, Tilt = tilt, LookX = lookX * dirTo, LookY = lookY, Blink = Math.Min(1, blink), Edge = Edge, Coat = Coat, Wear = wear, Spin = State == "roll" ? spin * spinDir : 0, Swing = swing, Nod = vibing ? beat * 10 : State == "box" ? (Snug ? 14 : 34 * Clamp(Math.Sin(time * 0.9) * 6 - 4.6, 0, 1)) : State == "eat" ? 13 + Math.Sin(t * 9) * 7 : 0,
            Eyes = State == "sleep" || State == "box" && Snug ? "closed" : State == "pet" || State == "wave" || State == "vibe" && Math.Sin(time * 0.5) > -0.5 ? "happy" : State == "dizzy" ? "dizzy" : Held && cross ? "angry" : State == "hug" || State == "roll" ? "squeeze" : State == "eat" && Math.Sin(t * 1.7) < 0.2 ? "happy" : "open",
            Gait = walking && !(run && view == "side") ? new Gait { Phase = phase * (State == "tail" ? 2 : 1), Step = view == "quarter" ? 13 : 20, Up = Clamp(6 + sp * 0.05, 8, 20), Frontal = view == "front" || view == "back" } : null,
            Wag = State == "sleep" ? 0 : Math.Sin(time * (State == "crouch" ? 11 : walking ? 7 : 2.2)) * (State == "tail" ? 0.05 : 0.14),
            Breathe = walking ? 0 : Math.Sin(time * (State == "sleep" ? 1.7 : 2.8)) * (State == "sleep" ? 2.6 : 1.5),
            Wave = State == "wave" ? t : -1, Wiggle = State == "crouch" ? Math.Sin(t * 26) * 4 : 0, Twitch = Math.Sin(twitch * 18) * twitch * 0.2,
        });
        if (State == "box") Toy.Front(g); else if (Busy) Prop(g);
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
                if (b.Kind == "cross") {                                // the comic-book anger mark
                    using (var pen = new Pen(Color.FromArgb(alpha, 232, 52, 60), 5) { StartCap = LineCap.Round, EndCap = LineCap.Round }) foreach (int sx in new[] { -1, 1 }) foreach (int sy in new[] { -1, 1 }) g.DrawBezier(pen, sx * 4, sy * 14, sx * 4, sy * 5, sx * 5, sy * 4, sx * 14, sy * 4);
                    g.Restore(q); continue;
                }
                if (b.Kind == "note") {
                    foreach (bool rim in new[] { true, false }) using (var pen = new Pen(Color.FromArgb(alpha, rim ? Color.White : Color.Black), rim ? 8 : 4) { LineJoin = LineJoin.Round, StartCap = LineCap.Round, EndCap = LineCap.Round }) { g.DrawLines(pen, new[] { new PointF(4, 9), new PointF(4, -14), new PointF(13, -8) }); using (var br = new SolidBrush(pen.Color)) { float z = rim ? 8 : 6; g.FillEllipse(br, -1 - z, 9 - z * 0.8f, z * 2, z * 1.6f); } }
                    g.Restore(q); continue;
                }
                if (b.Kind == "heart") { path.AddBezier(0, 9, -20, -4, -9, -17, 0, -7); path.AddBezier(0, -7, 9, -17, 20, -4, 0, 9); }
                else { float z = (float)(6 + b.T * 4); path.AddLines(new[] { new PointF(-z, -z), new PointF(z, -z), new PointF(-z, z), new PointF(z, z) }); }
                if (b.Kind == "heart") using (var br = new SolidBrush(Color.FromArgb(alpha, 232, 52, 78))) g.FillPath(br, path);
                else foreach (float w in new[] { 8f, 4f }) using (var pen = new Pen(Color.FromArgb(alpha, w > 5 ? Color.White : Color.Black), w) { LineJoin = LineJoin.Round, StartCap = LineCap.Round, EndCap = LineCap.Round }) g.DrawPath(pen, path);
            }
            g.Restore(q);
        }
        if (Meter && (State == "eat" || State == "hungry")) Gauge(g);
        if (note != null) Bubble(g);
        g.Restore(home);
    }

    // ---- props, in the same units as the poses ----
    static GraphicsPath Round(double x, double y, double w, double h, double r) {
        var p = new GraphicsPath(); float d = (float)r * 2, X = (float)x, Y = (float)y, R = (float)(x + w) - d, B = (float)(y + h) - d;
        p.AddArc(X, Y, d, d, 180, 90); p.AddArc(R, Y, d, d, 270, 90); p.AddArc(R, B, d, d, 0, 90); p.AddArc(X, B, d, d, 90, 90); p.CloseFigure(); return p;
    }
    static void Shape(Graphics g, GraphicsPath p, Color fill) { using (p) using (var b = new SolidBrush(fill)) using (var pen = new Pen(Color.Black, 4) { LineJoin = LineJoin.Round }) { g.FillPath(b, p); g.DrawPath(pen, p); } }
    void Paw(Graphics g, double x, double y) { g.FillEllipse(Coat.Solid(Coat.Edge), (float)x - 15.5f, (float)y - 13.5f, 31, 27); g.FillEllipse(Coat.Solid(Coat.Paw), (float)x - 13, (float)y - 11, 26, 22); }
    void Prop(Graphics g) {
        if (State == "work") {                                          // we see the back of the screen; her paws tap beside it
            Shape(g, Round(-58, -66, 116, 60, 9), Color.FromArgb(226, 228, 234)); Shape(g, Round(-68, -9, 136, 11, 5), Color.FromArgb(196, 200, 209));
            g.FillEllipse(Brushes.White, -8, -40, 16, 13); foreach (int i in new[] { -1, 0, 1 }) g.FillEllipse(Brushes.White, i * 9 - 3.5f, i == 0 ? -51 : -48, 7, 8);
            double k = Math.Sin(time * 17); bool typing = Math.Sin(time * 0.9) > -0.6;
            Paw(g, -72, -10 - (typing ? Math.Max(0, k) * 11 : 0)); Paw(g, 72, -10 - (typing ? Math.Max(0, -k) * 11 : 0)); return;
        }
        if (State == "eat" || State == "hungry") {                      // a bowl that empties while she eats
            double left = State == "hungry" ? 0 : Clamp(1 - t / 5.2, 0, 1), top = -30;
            if (left > 0) Meal(g, Food, 0, top, left);
            var bowl = new GraphicsPath(); bowl.AddBezier(-46, (float)top, -44, -2, -34, 0, -24, 0); bowl.AddLine(-24, 0, 24, 0); bowl.AddBezier(24, 0, 34, 0, 44, -2, 46, (float)top); bowl.CloseFigure(); Shape(g, bowl, Color.FromArgb(232, 96, 96));
            g.FillEllipse(Brushes.White, -7, -16, 14, 10); foreach (int i in new[] { -1, 0, 1 }) g.FillEllipse(Brushes.White, i * 8 - 3, i == 0 ? -23 : -20.5f, 6, 6.5f); return;
        }
        if (State == "drink") {                                         // the glass goes up for a sip and gets emptier
            double sip = Math.Max(0, Math.Sin(t * 2.4)), y = -76 - sip * 26, level = Clamp(1 - t / 7, 0.08, 1);
            var glass = new GraphicsPath(); glass.AddPolygon(new[] { new PointF(-20, (float)y), new PointF(20, (float)y), new PointF(15, (float)y + 52), new PointF(-15, (float)y + 52) });
            using (var clip = (GraphicsPath)glass.Clone()) {
                Shape(g, glass, Color.FromArgb(240, 249, 255)); var q = g.Save(); g.SetClip(clip, CombineMode.Intersect);
                using (var w = new SolidBrush(Color.FromArgb(96, 183, 240))) g.FillRectangle(w, -24, (float)(y + 50 - level * 40), 48, 60); g.Restore(q);
                using (var pen = new Pen(Color.White, 2.5f)) g.DrawPath(pen, clip);
            }
            Paw(g, -21, y + 32); Paw(g, 21, y + 32); return;
        }
        double up = Math.Abs(Math.Sin(t * 4)) * 5;                      // break: a sign with a cup of something warm
        Shape(g, Round(-46, -78 - up, 92, 62, 8), Color.FromArgb(255, 246, 222));
        using (var pen = new Pen(Color.FromArgb(150, 90, 50), 5) { StartCap = LineCap.Round, EndCap = LineCap.Round }) using (var br = new SolidBrush(Color.FromArgb(150, 90, 50))) {
            float y = (float)(-50 - up); g.DrawArc(pen, 8, y + 2, 15, 13, -90, 180); using (var cup = Round(-17, y - 1, 30, 24, 6)) g.FillPath(br, cup);
            pen.Width = 3; foreach (int i in new[] { -8, 4 }) g.DrawBezier(pen, i, y - 7, i - 4, y - 11, i + 4, y - 14, i, y - 18);
        }
        Paw(g, -47, -38 - up); Paw(g, 47, -38 - up);
    }

    public static void Meal(Graphics g, string food, double x, double y, double left) {
        var q = g.Save(); g.TranslateTransform((float)x, (float)y); float k = (float)(0.35 + 0.65 * left);
        if (food == "fish") { Color c = Color.FromArgb(110, 178, 226); g.TranslateTransform(0, 4); g.ScaleTransform(k, k); g.RotateTransform(-18); var p = new GraphicsPath(FillMode.Winding); p.AddEllipse(-26, -24, 42, 24); p.AddPolygon(new[] { new PointF(12, -12), new PointF(30, -25), new PointF(30, 1) }); using (var o = (GraphicsPath)p.Clone()) using (var pen = new Pen(Color.Black, 7) { LineJoin = LineJoin.Round }) g.DrawPath(pen, o); using (p) using (var b = new SolidBrush(c)) g.FillPath(b, p); g.FillEllipse(Brushes.Black, -18, -16, 5, 5); }
        else if (food == "kibble") { var spots = new[] { new PointF(-22, -3), new PointF(-9, -9), new PointF(6, -10), new PointF(20, -4), new PointF(-2, -18), new PointF(-15, -13), new PointF(12, -16) }; using (var b = new SolidBrush(Color.FromArgb(178, 112, 62))) for (int i = 0; i < Math.Ceiling(left * 7); i++) { g.FillEllipse(Brushes.Black, spots[i].X - 9, spots[i].Y - 8, 18, 16); g.FillEllipse(b, spots[i].X - 7, spots[i].Y - 6, 14, 12); } }
        else { g.FillEllipse(Brushes.Black, -40, -8 * k, 80, 16 * k); g.FillEllipse(Brushes.White, -37, -6 * k, 74, 14 * k); }
        g.Restore(q);
    }
    void Gauge(Graphics g) {                                            // how full she is, above her head
        var q = g.Save(); g.ScaleTransform((float)U, (float)U); float y = -198; using (var p = Round(-46, y, 92, 16, 8)) { g.FillPath(Brushes.Black, p); } using (var p = Round(-43, y + 3, 86, 10, 5)) g.FillPath(Brushes.White, p);
        float w = (float)(86 * Clamp(Full, 0, 1)); if (w > 1) using (var p = Round(-43, y + 3, Math.Max(10, w), 10, 5)) using (var b = new SolidBrush(Full < 0.3 ? Color.FromArgb(232, 80, 70) : Color.FromArgb(105, 190, 105))) g.FillPath(b, p); g.Restore(q);
    }

    void Bubble(Graphics g) {
        double k = Math.Min(1, noteT * 6), pop = k < 1 ? k * (1.25 - 0.25 * k) : 1; if (note.Length - noteT < 0.15) pop = Math.Max(0.01, (note.Length - noteT) / 0.15); pop = Math.Max(0.01, pop);
        g.ScaleTransform((float)U, (float)U); if (Held) g.TranslateTransform(0, (float)(-lift * 0.8 - 6)); g.TextRenderingHint = System.Drawing.Text.TextRenderingHint.AntiAliasGridFit;
        string text = note.Text; float fs = (float)Math.Max(21, 14 / U); int cut = -1; if (fs > 26) for (int i = 0; i < text.Length; i++) if (text[i] == ' ' && (cut < 0 || Math.Abs(i - text.Length / 2) < Math.Abs(cut - text.Length / 2))) cut = i;
        if (cut > 0) text = text.Substring(0, cut) + "\n" + text.Substring(cut + 1);
        using (var probe = new Font("Segoe UI", 20, FontStyle.Bold, GraphicsUnit.Pixel)) { var z = g.MeasureString(text, probe); fs = Math.Max(16, Math.Min(fs, Math.Min((float)(Box - 40) / z.Width, 135 / z.Height) * 20)); }
        using (var font = new Font("Segoe UI", fs, FontStyle.Bold, GraphicsUnit.Pixel)) {
            var s = g.MeasureString(text, font); float w = s.Width + 22, h = s.Height + 12, x = -w / 2, y = -218 - h;
            double left = (room.Left - X) / U + 4, right = (room.Right - X) / U - 4; x = (float)Clamp(Clamp(x, left, Math.Max(left, right - w)), 4 - Box / 2, Box / 2 - w - 4);
            g.TranslateTransform(0, -205); g.ScaleTransform((float)pop, (float)pop); g.TranslateTransform(0, 205);
            using (var pen = new Pen(Color.Black, 4) { LineJoin = LineJoin.Round }) using (var p = Round(x, y, w, h, 14)) {
                var tip = new[] { new PointF(-9, y + h - 2), new PointF(0, y + h + 11), new PointF(9, y + h - 2) };
                g.DrawPath(pen, p); g.DrawLines(pen, tip); g.FillPath(Brushes.White, p); g.FillPolygon(Brushes.White, tip);
            }
            g.DrawString(text, font, Brushes.Black, x + 11, y + 6);
        }
    }
}
