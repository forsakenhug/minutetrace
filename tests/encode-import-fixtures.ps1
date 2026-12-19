# Windows PowerShell 5.1: convert an authorized synthetic WAV to two native test fixtures.
param([Parameter(Mandatory=$true)][string]$SourceWav, [Parameter(Mandatory=$true)][string]$OutputDir)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$storage=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$folderType=[Windows.Storage.StorageFolder,Windows.Storage,ContentType=WindowsRuntime]
$profile=[Windows.Media.MediaProperties.MediaEncodingProfile,Windows.Media.MediaProperties,ContentType=WindowsRuntime]
$tc=[Windows.Media.Transcoding.MediaTranscoder,Windows.Media.Transcoding,ContentType=WindowsRuntime]
$prep=[Windows.Media.Transcoding.PrepareTranscodeResult,Windows.Media.Transcoding,ContentType=WindowsRuntime]
$as=[System.WindowsRuntimeSystemExtensions].GetMethods()|Where-Object {$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1}
function Await-Result($op,[Type]$type){$m=$as|Where-Object {$_.IsGenericMethod -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'}|Select-Object -First 1; $task=$m.MakeGenericMethod($type).Invoke($null,@($op)); $task.Wait();return $task.Result}
$dir=(Resolve-Path -LiteralPath $OutputDir).Path;$src=Await-Result ($storage::GetFileFromPathAsync((Resolve-Path -LiteralPath $SourceWav).Path)) $storage; $out=Await-Result ($folderType::GetFolderFromPathAsync($dir)) $folderType
foreach($ext in 'm4a','mp3'){ $dest=Await-Result ($out.CreateFileAsync("import-fixture.$ext",[Windows.Storage.CreationCollisionOption,Windows.Storage,ContentType=WindowsRuntime]::FailIfExists)) $storage
$p=if($ext -eq 'm4a'){$profile::CreateM4a('Medium')}else{$profile::CreateMp3('Medium')}; $t=New-Object $tc.FullName; $r=Await-Result ($t.PrepareFileTranscodeAsync($src,$dest,$p)) $prep; if(!$r.CanTranscode){throw $r.FailureReason};$op=$r.TranscodeAsync();$m=$as|Where-Object {$_.IsGenericMethod -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncActionWithProgress`1'} | Select-Object -First 1;$task=$m.MakeGenericMethod([double]).Invoke($null,@($op));$task.Wait();Get-Item "$dir\import-fixture.$ext" | Select-Object Name,Length }
