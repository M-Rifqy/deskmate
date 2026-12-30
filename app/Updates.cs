// Checks GitHub Releases for a newer version and installs it. Runs only when the user asks.
using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Text.RegularExpressions;

class Release { public string Tag, Setup; public Version Version; }

static class Updates {
    public const string Repo = "M-Rifqy/deskmate", Api = "https://api.github.com/repos/" + Repo + "/releases/latest", Page = "https://github.com/" + Repo + "/releases/latest",
        Files = "https://github.com/" + Repo + "/releases/download/";

    static HttpWebResponse Open(string url, int timeout) {
        ServicePointManager.SecurityProtocol |= (SecurityProtocolType)3072;                    // TLS 1.2
        var q = (HttpWebRequest)WebRequest.Create(url); q.UserAgent = "Deskmate"; q.Timeout = q.ReadWriteTimeout = timeout; return (HttpWebResponse)q.GetResponse();
    }
    public static Release Parse(string json) {
        var tag = Regex.Match(json, "\"tag_name\"\\s*:\\s*\"(v?(\\d+)\\.(\\d+)\\.(\\d+))\""); if (!tag.Success) throw new InvalidDataException("no version in the answer");
        var file = Regex.Match(json, "\"browser_download_url\"\\s*:\\s*\"([^\"]+/Deskmate-Setup\\.exe)\"");
        return new Release { Tag = tag.Groups[1].Value, Version = new Version(int.Parse(tag.Groups[2].Value), int.Parse(tag.Groups[3].Value), int.Parse(tag.Groups[4].Value)), Setup = file.Success ? file.Groups[1].Value : null };
    }
    public static Release Latest(string api) { using (var r = Open(api, 8000)) using (var s = new StreamReader(r.GetResponseStream())) return Parse(s.ReadToEnd()); }

    public static string Download(string url, string path) {
        Directory.CreateDirectory(Path.GetDirectoryName(path)); string part = path + ".part";
        using (var r = Open(url, 30000)) using (var s = r.GetResponseStream()) using (var f = File.Create(part)) s.CopyTo(f);
        bool ok; using (var f = File.OpenRead(part)) ok = f.Length > 1000000 && f.ReadByte() == 'M' && f.ReadByte() == 'Z';
        if (!ok) { File.Delete(part); throw new InvalidDataException("the download is not an installer"); }
        File.Delete(path); File.Move(part, path); return path;
    }

    // waits for this app to close, installs quietly, and opens the new version
    public static void Launch(string setup, int pid) {
        string script = "Wait-Process -Id " + pid + " -Timeout 60 -ErrorAction SilentlyContinue; Start-Process -FilePath '" + setup.Replace("'", "''") + "' -ArgumentList '/SILENT','/SUPPRESSMSGBOXES','/NORESTART','/RELAUNCH=1'";
        Process.Start(new ProcessStartInfo("powershell.exe", "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -Command \"" + script + "\"") { UseShellExecute = false, CreateNoWindow = true });
    }
}
