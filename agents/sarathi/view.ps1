# Sarathi's eyes and hand, through Windows' own accessibility (UI Automation):
# no picture, no model, no mouse and no keyboard. desk.py puts one ask in the
# environment variable SARATHI_ASK as JSON and gets one line of JSON back.
#
#   do      look | check | press | write
#   class, title   which window; exactly one must fit
#   window, id, kind, name, value   what the look said, for all but look
#   words   what to write
#
# Exit 0 done, 2 not possible, 4 changed since the look (nothing done in both),
# 8 the action began and failed, so nobody can say what it did.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$ask = $env:SARATHI_ASK | ConvertFrom-Json
$most = 200
$script:began = $false

function Say($what, [int]$code) {
    [Console]::Out.WriteLine(($what | ConvertTo-Json -Compress -Depth 5))
    exit $code
}

trap {
    $why = "$($_.Exception.Message)"
    if ($script:began) { Say @{ why = $why } 8 } else { Say @{ why = $why } 2 }
}

Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
# Older programs (WinForms, plain Windows) say what is a button, and what is a
# password field, only through Windows' own helpers, which PowerShell does not
# load by itself. The screen must be asked for first, or loading them fails.
# If they cannot be loaded, stop here: a password field would look harmless.
[void][System.Windows.Automation.AutomationElement]::RootElement.Current.Name
$helpers = [System.Reflection.Assembly]::Load('UIAutomationClientsideProviders, Version=4.0.0.0, Culture=neutral, PublicKeyToken=31bf3856ad364e35')
[System.Windows.Automation.ClientSettings]::RegisterClientSideProviderAssembly($helpers.GetName())
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class Dpi { [DllImport("user32.dll")] public static extern IntPtr SetProcessDpiAwarenessContext(IntPtr v); }
// A plain Windows text box of many lines can be read but not written through
// UI Automation, so its own messages add the words at the end.
public static class Box {
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowLong(IntPtr box, int what);
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr SendMessageTimeout(IntPtr box, uint message, IntPtr a, IntPtr b, uint how, uint ms, out IntPtr answer);
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr SendMessageTimeout(IntPtr box, uint message, IntPtr a, string b, uint how, uint ms, out IntPtr answer);
    const int Style = -16, ReadOnly = 0x800, Password = 0x20;
    const uint Length = 0x0E, Select = 0xB1, Replace = 0xC2, IfNotHung = 2;
    public static bool Open(IntPtr box) { return (GetWindowLong(box, Style) & (ReadOnly | Password)) == 0; }
    public static void Add(IntPtr box, string words) {
        IntPtr n, no;
        if (SendMessageTimeout(box, Length, IntPtr.Zero, IntPtr.Zero, IfNotHung, 3000, out n) == IntPtr.Zero
            || SendMessageTimeout(box, Select, n, n, IfNotHung, 3000, out no) == IntPtr.Zero
            || SendMessageTimeout(box, Replace, (IntPtr)1, words, IfNotHung, 3000, out no) == IntPtr.Zero)
            throw new Exception("the text box did not answer");
    }
}
"@
[void][Dpi]::SetProcessDpiAwarenessContext([IntPtr](-4))

$A = [System.Windows.Automation.AutomationElement]
$children = [System.Windows.Automation.TreeScope]::Children
$below = [System.Windows.Automation.TreeScope]::Descendants
$anything = [System.Windows.Automation.Condition]::TrueCondition
$values = [System.Windows.Automation.ValuePattern]::Pattern
$texts = [System.Windows.Automation.TextPattern]::Pattern

# One line, whatever the window wrote: the same as `kept` in desk.py.
function Kept([string]$text) {
    $text.Replace('\', '\\').Replace("`r`n", "`n").Replace("`r", "`n").Replace("`n", '\n').Replace("`t", '\t')
}

function TheWindow {
    $fit = @()
    foreach ($w in $A::RootElement.FindAll($children, $anything)) {
        if ($ask.class -and $w.Current.ClassName -ne $ask.class) { continue }
        if ($ask.title -and $w.Current.Name -ne $ask.title) { continue }
        $fit += $w
    }
    if ($fit.Count -eq 0) { Say @{ why = "$($ask.app) is not open" } 2 }
    if ($fit.Count -gt 1) { Say @{ why = "$($fit.Count) windows of $($ask.app) are open, so I will not guess which" } 2 }
    return $fit[0]
}

# The window's handle with its process and when that started: a new window
# never passes for the old one.
function WindowId($w) {
    $process = Get-Process -Id $w.Current.ProcessId
    "$($w.Current.NativeWindowHandle).$($process.Id).$($process.StartTime.ToFileTimeUtc())"
}

function ThingId($e) { ($e.GetRuntimeId() -join '.') }

function KindOf($e) { $e.Current.ControlType.ProgrammaticName -replace '^ControlType\.', '' }

function ValueOf($e) {
    if ($e.Current.IsPassword) { return '' }
    $pattern = $null
    if ($e.TryGetCurrentPattern($values, [ref]$pattern)) { return [string]$pattern.Current.Value }
    if ((KindOf $e) -in @('Document', 'Edit') -and $e.TryGetCurrentPattern($texts, [ref]$pattern)) { return [string]$pattern.DocumentRange.GetText(-1) }
    return ''
}

function ViewOf($w) {
    $things = New-Object System.Collections.ArrayList
    $whole = $true
    foreach ($e in $w.FindAll($below, $anything)) {
        try {
            $info = $e.Current
            if ($info.IsOffscreen) { continue }
            $kind = KindOf $e
            if (-not $info.Name -and $kind -notin @('Edit', 'Document')) { continue }
            if ($things.Count -ge $most) { $whole = $false; break }
            [void]$things.Add([ordered]@{ id = (ThingId $e); kind = $kind; name = [string]$info.Name; value = (ValueOf $e)
                                          on = [bool]$info.IsEnabled; secret = [bool]$info.IsPassword })
        } catch [System.Windows.Automation.ElementNotAvailableException] {
            $whole = $false  # it went away while being read
        }
    }
    return [ordered]@{ window = (WindowId $w); title = [string]$w.Current.Name; whole = $whole; things = @($things) }
}

$window = TheWindow
if ($ask.do -eq 'look') { Say (ViewOf $window) 0 }

# Is it still exactly what was seen?
if ((WindowId $window) -ne $ask.window) { Say @{ why = "it is another window now" } 4 }
$thing = $null
foreach ($e in $window.FindAll($below, $anything)) {
    if ((ThingId $e) -eq $ask.id) { $thing = $e; break }
}
if ($null -eq $thing) { Say @{ why = "'$($ask.name)' is gone" } 4 }
if ((KindOf $thing) -cne $ask.kind -or (Kept $thing.Current.Name) -cne $ask.name -or (Kept (ValueOf $thing)) -cne $ask.value) {
    Say @{ why = "'$($ask.name)' is not as it was" } 4
}
$box = $thing.Current.BoundingRectangle
if ($ask.do -eq 'check') {
    if ($box.IsEmpty -or $thing.Current.IsOffscreen) { Say @{ why = "'$($ask.name)' is not on the screen now" } 4 }
    Say ([ordered]@{ x = [int]($box.X + $box.Width / 2); y = [int]($box.Y + $box.Height / 2) }) 0
}
if (-not $thing.Current.IsEnabled) { Say @{ why = "'$($ask.name)' is switched off" } 2 }
if ($thing.Current.IsPassword) { Say @{ why = "'$($ask.name)' is a password field" } 2 }

$pattern = $null
if ($ask.do -eq 'write') {
    $words = ([string]$ask.words).Replace("`r`n", "`n").Replace("`n", "`r`n")
    $handle = [IntPtr]$thing.Current.NativeWindowHandle
    if ($thing.TryGetCurrentPattern($values, [ref]$pattern) -and -not $pattern.Current.IsReadOnly) {
        $all = [string]$pattern.Current.Value + $words
        $script:began = $true
        $pattern.SetValue($all)
    } elseif ($null -eq $pattern -and $handle -ne [IntPtr]::Zero -and $thing.Current.ClassName -match '^(Edit$|WindowsForms\d+\.EDIT\.)' -and [Box]::Open($handle)) {
        $script:began = $true
        [Box]::Add($handle, $words)
    } else {
        Say @{ why = "'$($ask.name)' cannot be written in" } 2
    }
} elseif ($thing.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$pattern)) {
    $script:began = $true
    $pattern.Invoke()
} elseif ($thing.TryGetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern, [ref]$pattern)) {
    $script:began = $true
    $pattern.Toggle()
} elseif ($thing.TryGetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern, [ref]$pattern)) {
    $script:began = $true
    $pattern.Select()
} elseif ($thing.TryGetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern, [ref]$pattern)) {
    $script:began = $true
    $pattern.Expand()
} else {
    $offers = ($thing.GetSupportedPatterns() | ForEach-Object { $_.ProgrammaticName -replace 'PatternIdentifiers\.Pattern$', '' }) -join ', '
    Say @{ why = "'$($ask.name)' cannot be pressed. Windows offers for it: $(if ($offers) { $offers } else { 'nothing' })" } 2
}

# Give the program a moment, then look until two looks agree (3 s at most).
Start-Sleep -Milliseconds 400
$last = ''
for ($i = 0; $i -lt 8; $i++) {
    $now = ViewOf (TheWindow)
    $said = $now | ConvertTo-Json -Compress -Depth 5
    if ($said -eq $last) { break }
    $last = $said
    Start-Sleep -Milliseconds 300
}
Say $now 0
