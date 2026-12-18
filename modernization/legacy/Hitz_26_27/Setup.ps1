# Windows PowerShell alternative for PCs without Python. Run from the extracted package.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2
function Confirm-FileHash([string]$Path, [string]$Expected) {
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Expected) {
        throw "Checksum mismatch for $Path. Use an unmodified USA installation."
    }
}
function Write-SpeechDelta([string]$BankPath, [string]$DeltaPath) {
    $source = [IO.BinaryReader]::new([IO.File]::OpenRead($DeltaPath))
    try {
        $dest = [IO.File]::Open($BankPath, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite)
        try {
            $magic = [Text.Encoding]::ASCII.GetString($source.ReadBytes(4))
            $count = $source.ReadUInt32()
            if ($magic -ne 'HNZ1' -or $count -lt 1 -or $count -gt 20000) { throw 'Bad patch header' }
            for ($i=0; $i -lt $count; $i++) {
                $at = $source.ReadUInt32()
                $size = $source.ReadUInt32()
                if ($at -lt $dest.Position -or $size -lt 1 -or ($at + $size) -gt $dest.Length -or ($at % 2048) -or ($size % 2048)) { throw 'Bad patch range' }
                $block = $source.ReadBytes($size)
                if ($block.Length -ne $size) { throw 'Truncated patch' }
                $dest.Position = $at
                $dest.Write($block,0,$size)
            }
            if ($source.BaseStream.Position -ne $source.BaseStream.Length) { throw 'Extra patch bytes' }
        } finally { $dest.Dispose() }
    } finally { $source.Dispose() }
}
$root = 'C:\Games\NHL Hitz Pro'
$exe = 'nhl_hitz_pro_recomp.exe'
if (!(Test-Path -LiteralPath "$root\$exe" -PathType Leaf)) {
    $root = (Read-Host 'Folder containing the game EXE').Trim().Trim('"')
}
$root = (Get-Item -LiteralPath $root).FullName
if (!(Test-Path -LiteralPath "$root\$exe" -PathType Leaf)) { throw 'Game EXE missing.' }
$variants = @('WPG-UTA','SEA-VGK','WPG-SEA','WPG-VGK','SEA-UTA','VGK-UTA')
for ($i=0; $i -lt 6; $i++) { Write-Host ($i+1) $variants[$i] }
$choice = Read-Host 'Choose your two extra teams [1]'
if (!$choice) { $choice = '1' }
if ($choice -notmatch '^[1-6]$') { throw 'Select 1 through 6.' }
$variant = $variants[[int]$choice-1]
$voices = (Read-Host 'Include synthetic player calls? [Y/n]') -notmatch '^[nN]'
$source = Join-Path $root 'game_files'
$content = Join-Path $PSScriptRoot 'Content'
$meta = Get-Content -LiteralPath "$content\manifest.json" -Raw | ConvertFrom-Json
$target = Join-Path (Split-Path -Parent $root) "Hitz 26-27 $variant"
$banks = @()
if ($voices) {
    $banks += 'BaSpeech'
    if ($meta.output.PSObject.Properties.Name -contains 'announcer') { $banks += 'announcer' }
} else { $target += ' Rosters' }
if (Test-Path -LiteralPath $target) { throw "$target already exists. Nothing was replaced." }
Write-Host 'Checking original files and patch...'
Confirm-FileHash "$source\default.xbe" '42b7f3f3e7487320aeee1445281c673313b904fe290bc6d1e2a5b69dc57efb1d'
foreach ($file in @('players.db','teams.db','rosters.db','lineups.db')) {
    Confirm-FileHash "$source\FE\$file" $meta.input."FE/$file"
}
foreach ($file in @('players.db','teams.db')) {
    Confirm-FileHash "$content\$variant\$file" $meta.payload."$variant/$file"
}
foreach ($bank in $banks) {
    foreach ($ext in @('hdr','dat')) { Confirm-FileHash "$source\Sound\$bank.$ext" $meta.input."Sound/$bank.$ext" }
    Confirm-FileHash "$content\$bank.patch" $meta.payload."$bank.patch"
    Confirm-FileHash "$content\$variant\$bank.hdr" $meta.payload."$variant/$bank.hdr"
}
$stage = "$target.stage-$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory -Path $stage | Out-Null
try {
    Write-Host 'Copying the game to a separate folder...'
    $game = Join-Path $stage 'game_files'
    & robocopy.exe $source $game /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP /XJ /XD UDATA TDATA SaveData Cache TitleCache
    if ($LASTEXITCODE -ge 8) { throw 'Game copy failed.' }
    foreach ($file in @($exe,'config.exe','version.txt','SDL3.dll','shader_keys.txt','LICENSES')) {
        if (Test-Path -LiteralPath "$root\$file") { Copy-Item -LiteralPath "$root\$file" -Destination $stage -Recurse }
    }
    [IO.Directory]::CreateDirectory("$stage\data") | Out-Null
    [IO.File]::WriteAllText("$stage\data\.moved-from-appdata",'')
    foreach ($file in @('players.db','teams.db')) {
        Copy-Item -Force -LiteralPath "$content\$variant\$file" -Destination "$game\FE\$file"
        Confirm-FileHash "$game\FE\$file" $meta.payload."$variant/$file"
    }
    foreach ($bank in $banks) {
        Write-Host "Applying and checking $bank..."
        $dat = "$game\Sound\$bank.dat"
        (Get-Item -LiteralPath $dat).IsReadOnly = $false
        Write-SpeechDelta $dat "$content\$bank.patch"
        Confirm-FileHash $dat $meta.output.$bank
        Copy-Item -Force -LiteralPath "$content\$variant\$bank.hdr" -Destination "$game\Sound\$bank.hdr"
        Confirm-FileHash "$game\Sound\$bank.hdr" $meta.payload."$variant/$bank.hdr"
    }
    [IO.Directory]::Move($stage,$target)
} catch {
    if (Test-Path -LiteralPath $stage) { Remove-Item -Recurse -Force -LiteralPath $stage }
    throw
}
Write-Host "Ready. Launch $target\$exe"
Start-Process explorer.exe -ArgumentList ('"' + $target + '"')
exit 0
