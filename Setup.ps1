$ErrorActionPreference='Stop'
$dest='D:\Job_Alerts'
$state=Join-Path $env:LOCALAPPDATA 'MohanJobAlerts'
$name='Mohan Job Alerts 7AM IST'
if (!(Test-Path 'D:\')) {throw 'Drive D: is unavailable.'}
if ((Get-TimeZone).Id -ne 'India Standard Time') {throw 'Set Windows time zone to India Standard Time for the 7 AM IST trigger.'}
$python=$null
foreach ($exe in @('python.exe','py.exe')) {
    if (Get-Command $exe -ErrorAction SilentlyContinue) {
        $argsList=@('-c','import sys;print(sys.executable if sys.version_info >= (3,10) else str())')
        if ($exe -eq 'py.exe') {$argsList=@('-3')+$argsList}
        $python=& $exe @argsList
        if ($python -and (Test-Path -LiteralPath $python)){break}
        $python=$null
    }
}
if (!$python){throw 'Install Python 3.10 or newer from python.org with the Python launcher, then retry.'}
foreach($tool in @('curl.exe','Register-ScheduledTask')) {Get-Command $tool | Out-Null}
$existing=Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if ($existing -and $existing.Description -ne 'Personal Job Alerts by Mohan') {throw 'Task name is already in use.'}
New-Item -ItemType Directory -Force -Path $dest,$state | Out-Null
$files=@('alerts.py','settings.json','boards.txt','smart.txt','Install.cmd','Setup.ps1','Preview.cmd','SendNow.cmd','RemoveSchedule.cmd','README.txt','test_alerts.py')
if ($PSScriptRoot.TrimEnd('\') -ne $dest) {
    foreach ($file in $files) {
        $p=Join-Path $dest $file
        if ((Test-Path $p) -and !(Test-Path "$dest\.mohan-alerts")) {throw "Unrelated file already exists: $p. Move it first."}
    }
    foreach ($file in $files) {
        if ($file -eq 'settings.json' -and (Test-Path "$dest\settings.json")) {continue}
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $dest -Force
    }
}
Set-Content "$dest\.mohan-alerts" '1'
Set-Location $dest
$config=Get-Content "$dest\settings.json" -Raw | ConvertFrom-Json
Write-Host "The daily digest and test go to $($config.email) from that same Gmail address."
Write-Host 'Use the 16-character Gmail App Password, NOT your normal password. Input is hidden.'
Start-Process 'https://myaccount.google.com/apppasswords'
$secret=Read-Host 'Gmail App Password' -AsSecureString
if ($secret.Length -lt 16){throw 'No valid app password provided.'}
$path=Join-Path $state 'gmail.dat'
$old=if(Test-Path $path){Get-Content $path -Raw}
$secret | ConvertFrom-SecureString | Set-Content -LiteralPath $path
$secret.Dispose()
try {
    & $python -I "$dest\alerts.py" test
    if ($LASTEXITCODE -ne 0){throw 'Test email failed. Verify the app password and network. No new schedule registered.'}
} catch {
    if ($old){Set-Content -LiteralPath $path -Value ($old.Trim())} else {Remove-Item $path -ErrorAction SilentlyContinue}
    throw
}
Set-Content "$state\python.txt" $python -Encoding Default
$user=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal=New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$trigger=New-ScheduledTaskTrigger -Daily -At '07:00'
$settings=New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -RestartCount 2 -RestartInterval (New-TimeSpan -Minutes 10)
$action=New-ScheduledTaskAction -Execute $python -Argument '-I "D:\Job_Alerts\alerts.py" daily' -WorkingDirectory $dest
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description 'Personal Job Alerts by Mohan' -Force | Out-Null
Get-ScheduledTaskInfo -TaskName $name | Select-Object NextRunTime | Format-List
Write-Host 'Task registered. Running the first search now. This may take a few minutes.'
& $python -I "$dest\alerts.py" send
if ($LASTEXITCODE -ne 0){throw 'Task registered, but first digest failed. See alerts.log in %LOCALAPPDATA%\MohanJobAlerts.'}
Write-Host 'Gmail accepted the first digest. Check Inbox and Spam.'

