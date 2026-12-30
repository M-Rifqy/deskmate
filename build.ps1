# Builds dist\Deskmate.exe with the C# compiler that ships with Windows, then dist\Deskmate-Setup.exe if Inno Setup 6 is installed.
#   powershell -ExecutionPolicy Bypass -File build.ps1 [-Test] [-Version]
param([switch]$Test, [switch]$Version)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$v = [regex]::Match((Get-Content app\Program.cs -Raw), 'AssemblyVersion\("(\d+\.\d+\.\d+)').Groups[1].Value
if ($Version) { return $v }
New-Item -ItemType Directory -Force dist, build | Out-Null
$res = Get-ChildItem sounds\*.wav | ForEach-Object { "/resource:$($_.FullName),$($_.Name)" }
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /optimize+ /target:winexe /platform:x64 /out:dist\Deskmate.exe /win32icon:app\icon.ico /r:System.dll /r:System.Core.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll $res app\Program.cs app\Brain.cs app\Rig.cs app\Updates.cs app\Reminders.cs app\Panel.cs app\Coats.cs app\Wear.cs app\Sounds.cs app\Toys.cs app\Roofs.cs app\Music.cs
if ($LASTEXITCODE) { throw 'compile failed' }
if ($Test) {
    $p = Start-Process dist\Deskmate.exe -ArgumentList '--selftest', 'build' -PassThru -Wait
    Get-Content build\selftest.txt
    if ($p.ExitCode) { throw 'self-test failed' }
}
$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($iscc) { & $iscc /Q "/DAppVersion=$v" installer.iss; if ($LASTEXITCODE) { throw 'installer failed' } } else { Write-Host 'Inno Setup not found, installer skipped.' }
Get-Item dist\Deskmate*.exe | Select-Object Name, Length
