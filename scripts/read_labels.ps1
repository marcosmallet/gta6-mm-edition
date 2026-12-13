param([Parameter(Mandatory=$true)][string]$Folder)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime]
$method = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
 $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1'
} | Select-Object -First 1
function Wait-StudioResult($Operation, [Type]$Type) {
 $task=$method.MakeGenericMethod($Type).Invoke($null,@($Operation))
 $task.GetAwaiter().GetResult()
}
$engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (!$engine) {throw "OCR indisponivel"}
$root=(Resolve-Path -LiteralPath 'D:\GTA6\MM-transfer\candidates').Path
$target=(Resolve-Path -LiteralPath $Folder).Path
if ((Split-Path $target) -ne $root) {throw "Pasta invalida"}
$labels=foreach ($image in Get-ChildItem -LiteralPath $target -Filter '*.jpg' -File) {
 if ($image.BaseName -notmatch '^\d+$') {continue}
 $file=Wait-StudioResult ([Windows.Storage.StorageFile]::GetFileFromPathAsync($image.FullName)) ([Windows.Storage.StorageFile])
 $stream=Wait-StudioResult ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
 try {
  $decoder=Wait-StudioResult ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $bitmap=Wait-StudioResult ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
  try {
   $result=Wait-StudioResult ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
   if ($result.Text) { [PSCustomObject]@{Index=$image.BaseName;Text=$result.Text} }
  } finally { $bitmap.Dispose() }
 } finally { $stream.Dispose() }
}
$labels | Export-Csv -LiteralPath (Join-Path $target 'labels.csv') -Encoding UTF8 -NoTypeInformation
Write-Output "Textos detectados: $($labels.Count)"
$labels | Where-Object { $_.Text -match 'VICE|CITY|V1CE|C1TY' } | Format-Table -AutoSize
