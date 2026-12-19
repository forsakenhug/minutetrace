# MinuteTrace: fetch verified, pinned upstream assets into this checkout only.
# No admin rights, PATH edits or installation outside the project.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
if (-not [Environment]::Is64BitOperatingSystem -or $env:PROCESSOR_ARCHITECTURE -notmatch 'AMD64') {
    throw 'This build requires 64-bit x86 Windows.'
}
$root = [IO.Path]::GetFullPath($PSScriptRoot)
$engine = Join-Path $root 'engine'
$models = Join-Path $root 'models'
New-Item -ItemType Directory -Path $engine,$models -Force | Out-Null
function Get-PinnedAsset([string]$Url,[string]$Path,[string]$Digest) {
    if ((Test-Path -LiteralPath $Path -PathType Leaf) -and (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash -ieq $Digest) { return }
    $part = "$Path.partial-$([Guid]::NewGuid().ToString('N'))"
    try {
        & curl.exe --fail --location --silent --show-error --proto '=https' --proto-redir '=https' --retry 3 --output $part $Url
        if ($LASTEXITCODE -ne 0) { throw 'Download failed. No unverified binary will be opened.' }
        if ((Get-FileHash -Algorithm SHA256 -LiteralPath $part).Hash -ine $Digest) { throw "SHA-256 mismatch: $([IO.Path]::GetFileName($Path))." }
        if(Test-Path -LiteralPath $Path){throw "A different file exists at $Path; move it aside before preparing again."}
        Move-Item -LiteralPath $part -Destination $Path
    } finally {
        if (Test-Path -LiteralPath $part -PathType Leaf) { Remove-Item -LiteralPath $part }
    }
}
$zip = Join-Path $engine 'release.zip'
Get-PinnedAsset 'https://github.com/ggml-org/whisper.cpp/releases/download/b5907/whisper-bin-x64.zip' $zip 'ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b'
$target = Join-Path $engine 'whisper'
Expand-Archive -LiteralPath $zip -DestinationPath $target -Force
if (-not (Test-Path -LiteralPath (Join-Path $target 'Release\whisper-cli.exe') -PathType Leaf)) { throw 'Unexpected layout in the verified whisper.cpp archive.' }
Get-PinnedAsset 'https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin?download=true' (Join-Path $models 'ggml-base.bin') '60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe'
Write-Host 'MinuteTrace: verified CPU engine and multilingual base model are ready. Recording/transcription was not started.'
