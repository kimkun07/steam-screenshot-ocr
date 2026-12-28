param([string]$Folder,[string]$Language)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$eng=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
$m=[System.WindowsRuntimeSystemExtensions].GetMethods()|Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1}|Select-Object -First 1
function Resolve-Operation($op,$type){$m.MakeGenericMethod($type).Invoke($null,@($op)).GetAwaiter().GetResult()}
if ($Language) {
 $lang=[Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]::new($Language)
 $eng=[Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
}
if (!$eng) { throw "OCR language not installed: $Language" }
Get-ChildItem -LiteralPath $Folder -Filter '*.png' | ForEach-Object {
 $f=Resolve-Operation ([Windows.Storage.StorageFile]::GetFileFromPathAsync($_.FullName)) ([Windows.Storage.StorageFile])
 $stream=Resolve-Operation ($f.OpenAsync(0)) ([Windows.Storage.Streams.IRandomAccessStream])
 try {
  $d=Resolve-Operation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $b=Resolve-Operation ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
  try {
   $r=Resolve-Operation ($eng.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult])
   [IO.File]::WriteAllText($_.FullName+'.txt',($r.Lines.Text -join ' '))
  } finally { $b.Dispose() }
 } finally { $stream.Dispose() }
}
