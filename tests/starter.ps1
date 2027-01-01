$ErrorActionPreference='Stop'
. "$PSScriptRoot\..\pc_start.ps1"
if (@(Test-Starter $true 8192 16 32 $true).Count) { throw 'valid spec rejected' }
if (@(Test-Starter $false 2048 4 7 $false).Count -ne 5) { throw 'failed to detect missing prerequisites' }
if (@(Test-Starter $true 4096 7.6 16 $true).Count) { throw 'threshold rejected' }
$base=Join-Path $env:TEMP ([guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($base)
$target=Join-Path $base 'fixture'
[IO.File]::WriteAllText($target,'sample')
$good=(Get-FileHash -LiteralPath $target).Hash
if ((Get-VerifiedFile 'https://example.invalid' fixture 6 $good) -ne $target) { throw 'cache failed' }
$rejected=$false
try { Get-VerifiedFile 'https://example.invalid' fixture 6 ('0'*64) } catch { $rejected=$true }
if (!$rejected -or (Get-FileHash -LiteralPath $target).Hash -ne $good) { throw 'mismatch not preserved' }
$portable=$base
$rejected=$false
try { Install-Starter } catch { $rejected=$true }
if (!$rejected) { throw 'existing install must be protected' }
Write-Host 'Starter tests passed'

$before=$env:CUDA_FORCE_PTX_JIT
try {
    $env:CUDA_FORCE_PTX_JIT='1'
    $engine=Join-Path $base 'not-installed.exe'
    $rejected=$false
    try { Start-MangaEngine } catch { $rejected=$true }
    if (!$rejected -or $env:CUDA_FORCE_PTX_JIT -ne '1') { throw 'environment restore failed' }
} finally { $env:CUDA_FORCE_PTX_JIT=$before }
