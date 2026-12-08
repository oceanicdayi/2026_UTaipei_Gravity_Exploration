# 用 Windows 內建語音把每一句台詞合成 wav。
# 用法：pwsh video/tts.ps1 -Lines build/lines.json -OutDir build/voice [-Voice "Microsoft Hanhan Desktop"] [-Rate 0]
# lines.json：[{ "id": "01_00", "say": "……" }, …]；已存在且文字沒變的句子不重做。
param(
    [Parameter(Mandatory)] [string] $Lines,
    [Parameter(Mandatory)] [string] $OutDir,
    [string] $Voice = "Microsoft Hanhan Desktop",
    [int] $Rate = 0
)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech
New-Item -ItemType Directory -Force $OutDir | Out-Null
# .NET 不跟著 PowerShell 的目前位置走，路徑要先轉成絕對路徑
$OutDir = (Resolve-Path $OutDir).Path
$Lines = (Resolve-Path $Lines).Path

$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(
    44100,
    [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,
    [System.Speech.AudioFormat.AudioChannel]::Mono)
$items = Get-Content $Lines -Raw -Encoding utf8 | ConvertFrom-Json
$made = 0
foreach ($item in $items) {
    $wav = Join-Path $OutDir "$($item.id).wav"
    $stamp = Join-Path $OutDir "$($item.id).txt"
    $key = "$Voice|$Rate|$($item.say)"
    if ((Test-Path $wav) -and (Test-Path $stamp) -and ((Get-Content $stamp -Raw -Encoding utf8).Trim() -eq $key)) { continue }
    $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
    try {
        $synth.SelectVoice($Voice)
        $synth.Rate = $Rate
        $synth.SetOutputToWaveFile($wav, $format)
        $synth.Speak($item.say)
    } finally {
        $synth.Dispose()
    }
    Set-Content -Path $stamp -Value $key -Encoding utf8 -NoNewline
    $made++
}
Write-Output "合成 $made 句（共 $($items.Count) 句）-> $OutDir"
