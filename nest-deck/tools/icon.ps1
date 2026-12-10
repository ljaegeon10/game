# Saves the icon of an .exe / .lnk / file as a PNG (up to 256 px).
# usage: icon.ps1 <source> <out.png>
param([string]$src, [string]$dst)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class NestDeckIcon {
  [DllImport("user32.dll", CharSet = CharSet.Unicode)]
  public static extern uint PrivateExtractIcons(string file, int index, int cx, int cy,
                                                IntPtr[] icons, uint[] ids, uint count, uint flags);
  [DllImport("user32.dll")]
  public static extern bool DestroyIcon(IntPtr icon);
}
"@

$file = $src
$index = 0
if ($src.ToLower().EndsWith('.lnk')) {
  $sc = (New-Object -ComObject WScript.Shell).CreateShortcut($src)
  if ($sc.IconLocation -and $sc.IconLocation -notmatch '^,') {
    $parts = $sc.IconLocation.Split(',')
    $file = [Environment]::ExpandEnvironmentVariables($parts[0])
    if ($parts.Length -gt 1) { $index = [int]$parts[1] }
  } elseif ($sc.TargetPath) {
    $file = $sc.TargetPath
  }
}

$bmp = $null
foreach ($size in 256, 128, 64, 48) {
  try {
    $handles = New-Object IntPtr[] 1
    $ids = New-Object uint32[] 1
    $n = [NestDeckIcon]::PrivateExtractIcons($file, $index, $size, $size, $handles, $ids, 1, 0)
    if ($n -ge 1 -and $n -ne 0xFFFFFFFF -and $handles[0] -ne [IntPtr]::Zero) {
      $bmp = ([System.Drawing.Icon]::FromHandle($handles[0])).ToBitmap()
      [void][NestDeckIcon]::DestroyIcon($handles[0])
      break
    }
  } catch { }
}
if (-not $bmp) {
  $bmp = ([System.Drawing.Icon]::ExtractAssociatedIcon($src)).ToBitmap()
}
$bmp.Save($dst, [System.Drawing.Imaging.ImageFormat]::Png)
