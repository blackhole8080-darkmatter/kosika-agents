param([string]$way)
$ErrorActionPreference='Stop'
trap { "[$way] FAIL: $($_.Exception)"; "[$way] AT: $($_.ScriptStackTrace)"; exit 0 }
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$full='UIAutomationClientsideProviders, Version=4.0.0.0, Culture=neutral, PublicKeyToken=31bf3856ad364e35'
if ($way -eq 'register') { $h=[Reflection.Assembly]::Load($full); [Windows.Automation.ClientSettings]::RegisterClientSideProviderAssembly($h.GetName()); "[$way] registered" }
if ($way -eq 'rootfirst') { $null=[Windows.Automation.AutomationElement]::RootElement.Current.Name; $h=[Reflection.Assembly]::Load($full); [Windows.Automation.ClientSettings]::RegisterClientSideProviderAssembly($h.GetName()); "[$way] registered" }
if ($way -eq 'load') { Add-Type -AssemblyName UIAutomationClientsideProviders }
if ($way -eq 'csharp') {
 Add-Type -ReferencedAssemblies UIAutomationClient,UIAutomationTypes,WindowsBase -TypeDefinition @"
using System; using System.Windows.Automation;
public static class P { public static string Go() { string s="";
 foreach (AutomationElement w in AutomationElement.RootElement.FindAll(TreeScope.Children, Condition.TrueCondition)) { if (w.Current.Name!="Kosika practice") continue;
  foreach (AutomationElement e in w.FindAll(TreeScope.Descendants, Condition.TrueCondition)) { s+=e.Current.Name+" | "+e.Current.ControlType.ProgrammaticName+" | "+e.Current.IsPassword+" | "; foreach (var p in e.GetSupportedPatterns()) s+=p.ProgrammaticName+" "; s+="\n"; } } return s; } }
"@
 "[$way]"; [P]::Go(); exit 0 }
$A=[Windows.Automation.AutomationElement]; $t=[Windows.Automation.Condition]::TrueCondition
foreach ($w in $A::RootElement.FindAll('Children',$t)) { if ($w.Current.Name -ne 'Kosika practice') { continue }
 "[$way] window found"
 foreach ($e in $w.FindAll('Descendants',$t)) { "[$way] $($e.Current.Name) | $($e.Current.ControlType.ProgrammaticName) | $($e.Current.ClassName) | pw=$($e.Current.IsPassword) | $(($e.GetSupportedPatterns()|%{$_.ProgrammaticName}) -join ' ')" } }
"[$way] end"
