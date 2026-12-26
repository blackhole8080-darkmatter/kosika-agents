# A small window to practise on, with nothing of yours in it:
#   powershell -STA -File practice.ps1
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()
$form = New-Object System.Windows.Forms.Form
$form.Text = 'Kosika practice'
$form.ClientSize = New-Object System.Drawing.Size(460, 300)
$form.StartPosition = 'CenterScreen'
$form.TopMost = $true
$form.Font = New-Object System.Drawing.Font('Segoe UI', 11)

$note = New-Object System.Windows.Forms.TextBox
$note.AccessibleName = 'Note'; $note.Multiline = $true
$note.SetBounds(20, 20, 420, 90)
$secret = New-Object System.Windows.Forms.TextBox
$secret.AccessibleName = 'Password'; $secret.UseSystemPasswordChar = $true
$secret.SetBounds(20, 124, 420, 30)
$form.Controls.AddRange(@($note, $secret))

$said = New-Object System.Windows.Forms.Label
$said.SetBounds(20, 250, 420, 30)
$form.Controls.Add($said)

function Button($name, $x, $y, $does) {
    $b = New-Object System.Windows.Forms.Button
    $b.Text = $name; $b.SetBounds($x, $y, 130, 36); $b.Add_Click($does)
    $form.Controls.Add($b)
}
Button 'Save' 20 168 { $said.Text = 'Saved' }
Button 'Send' 165 168 { $said.Text = 'Sent' }
Button 'Quiet' 310 168 { }
Button 'Open' 20 210 { }
Button 'Open' 165 210 { }
Button 'Question' 310 210 { [void][System.Windows.Forms.MessageBox]::Show($form, 'Still here?', 'Practice question') }
[void]$form.ShowDialog()
