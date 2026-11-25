# Runs the Unity editor in batch mode on its own hidden Windows desktop.
# A batch-mode editor still activates a window when it enters play mode, which takes the foreground away from
# whatever the user is doing. A window on another desktop cannot become the foreground window of this one.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File Tools\ci\unity.ps1 -Arguments "-quit -executeMethod X -logFile build.log"
#
# Prints "pid: <n> exited: <bool> code: <n>". Not exited after -Wait seconds: poll with Get-Process -Id <pid>.
#
# A built player, windowed and rendering, for the smoke capture of the loadout screen and HUD:
#   ... -File Tools\ci\unity.ps1 -Raw -Unity Builds\Windows\DryRun.exe -Arguments "-screen-fullscreen 0 -screen-width 1280 -screen-height 720 -smoke <folder>"
param(
    [Parameter(Mandatory = $true)][string]$Arguments,
    [string]$Project = '',
    [string]$Unity = 'C:\Program Files\Unity\Hub\Editor\6000.4.8f1\Editor\Unity.exe',
    [int]$Wait = 100,
    [switch]$Raw    # pass -Arguments as they are: for a built player, which must not get -batchmode
)

if (-not $Project) { $Project = (Resolve-Path (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) '..\..')).Path }

Add-Type @"
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;

public static class HiddenDesktop
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO
    {
        public int cb;
        public string lpReserved, lpDesktop, lpTitle;
        public int dwX, dwY, dwXSize, dwYSize, dwXCountChars, dwYCountChars, dwFillAttribute, dwFlags;
        public short wShowWindow, cbReserved2;
        public IntPtr lpReserved2, hStdInput, hStdOutput, hStdError;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_INFORMATION
    {
        public IntPtr hProcess, hThread;
        public int dwProcessId, dwThreadId;
    }

    [DllImport("user32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern IntPtr CreateDesktop(string name, IntPtr device, IntPtr devmode, int flags, uint access, IntPtr security);

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool CreateProcess(string app, StringBuilder commandLine, IntPtr processAttributes, IntPtr threadAttributes,
        bool inheritHandles, uint flags, IntPtr environment, string directory, ref STARTUPINFO startup, out PROCESS_INFORMATION info);

    [DllImport("kernel32.dll")]
    static extern bool CloseHandle(IntPtr handle);

    // The desktop handle stays open for the life of the calling process; the child keeps the desktop alive after that.
    public static int Start(string exe, string arguments, string desktop)
    {
        const uint GenericAll = 0x10000000;
        if (CreateDesktop(desktop, IntPtr.Zero, IntPtr.Zero, 0, GenericAll, IntPtr.Zero) == IntPtr.Zero)
            throw new Win32Exception(Marshal.GetLastWin32Error(), "CreateDesktop failed");

        var startup = new STARTUPINFO();
        startup.cb = Marshal.SizeOf(typeof(STARTUPINFO));
        startup.lpDesktop = "WinSta0\\" + desktop;
        PROCESS_INFORMATION info;
        var commandLine = new StringBuilder("\"" + exe + "\" " + arguments);
        if (!CreateProcess(null, commandLine, IntPtr.Zero, IntPtr.Zero, false, 0, IntPtr.Zero, null, ref startup, out info))
            throw new Win32Exception(Marshal.GetLastWin32Error(), "CreateProcess failed");

        CloseHandle(info.hThread);
        CloseHandle(info.hProcess);
        return info.dwProcessId;
    }
}
"@

if (-not $Raw) { $Arguments = "-batchmode -projectPath `"$Project`" $Arguments" }
$id = [HiddenDesktop]::Start($Unity, $Arguments, 'DryRunCI')
$process = Get-Process -Id $id
$null = $process.Handle   # keeps the exit code readable after the process ends
$deadline = (Get-Date).AddSeconds($Wait)
while ((Get-Date) -lt $deadline -and -not $process.HasExited) { Start-Sleep -Seconds 2 }
"pid: $id exited: $($process.HasExited) code: $($process.ExitCode)"
