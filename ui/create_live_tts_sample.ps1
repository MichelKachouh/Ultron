# Optional standalone sample. This does not call ULTRON's voice backend.
$ErrorActionPreference = 'Stop'
$targetPath = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../artifacts/live_core/tts_motion.wav'))
New-Item -ItemType Directory -Force -Path (Split-Path $targetPath) | Out-Null
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
    $synth.SetOutputToWaveFile($targetPath, $format)
    $synth.Speak('Ultron is online. The reactor now follows my actual speech. Listen to the pauses. Internal circuits rotate independently, while energy flows through the golden core.')
} finally {
    $synth.Dispose()
}
Write-Output $targetPath
