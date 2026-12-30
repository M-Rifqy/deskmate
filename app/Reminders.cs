// Break and water reminders, and the Pomodoro timer. No window code, so the self-test can run it.
using System;
using System.Collections.Generic;

class Reminders {
    const double ActiveIdle = 60, BreakReset = 300;                     // in use if touched in the last minute; five minutes away counts as a break
    public int BreakEvery, WaterEvery, FocusMin = 25, RestMin = 5;      // minutes; 0 = off
    public string Phase; public double Remaining;                       // Phase: null, "focus" or "rest"
    double sinceBreak, sinceWater;

    // returns what became due: "break", "water", "focus", "rest"
    public List<string> Tick(double dt, double idle) {
        var due = new List<string>(); double used = idle < ActiveIdle ? Math.Min(dt, 5) : 0;
        if (idle >= BreakReset) sinceBreak = sinceWater = 0;
        sinceBreak = BreakEvery == 0 || Phase != null ? 0 : sinceBreak + used;   // a running Pomodoro already decides the breaks
        sinceWater = WaterEvery == 0 ? 0 : sinceWater + used;
        if (BreakEvery > 0 && sinceBreak >= BreakEvery * 60) { sinceBreak = 0; due.Add("break"); }
        if (WaterEvery > 0 && sinceWater >= WaterEvery * 60) { sinceWater = 0; due.Add("water"); }
        if (Phase != null && (Remaining -= dt) <= 0) { Phase = Phase == "focus" ? "rest" : "focus"; Remaining = (Phase == "focus" ? FocusMin : RestMin) * 60; due.Add(Phase); }
        return due;
    }
    public void Start() { Phase = "focus"; Remaining = FocusMin * 60; }
    public void Stop() { Phase = null; Remaining = 0; }
    public string Left { get { int s = Math.Max(0, (int)Math.Ceiling(Remaining)); return s / 60 + ":" + (s % 60).ToString("00"); } }
}

// How full the cat is. It only goes down while the computer is in use; nothing bad happens at zero, she just gets slow and asks for food.
class Hunger {
    public const double Drain = 100 / (4 * 3600.0), Low = 30; const double AskAgain = 20 * 60;
    public bool On = true; public double Full = 80; double asked = AskAgain;
    public bool Hungry { get { return On && Full < Low; } }
    // true when she should ask for food now
    public bool Tick(double dt, double idle, bool quiet) {
        if (!On || idle >= 60) return false; dt = Math.Min(dt, 5); Full = Math.Max(0, Full - dt * Drain); asked += dt;
        if (!Hungry || quiet || asked < AskAgain) return false; asked = 0; return true;
    }
    public static double Worth(string food) { return food == "fish" ? 40 : food == "kibble" ? 25 : 15; }
    public bool Eat(string food) { if (On && Full > 96) return false; Full = Math.Min(100, Full + Worth(food)); asked = AskAgain; return true; }
}
