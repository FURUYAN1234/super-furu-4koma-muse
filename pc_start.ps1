[CmdletBinding()]
param([switch]$Check,[switch]$PrepareOnly)
$ErrorActionPreference='Stop'
$base=Join-Path $env:LOCALAPPDATA 'MuseManga'
$portable=Join-Path $base 'ComfyUI_windows_portable'
$engine=Join-Path $portable 'python_embeded\python.exe'
$root=Join-Path $portable 'ComfyUI\models'
$model='v1-5-pruned-emaonly-fp16.safetensors'
$archiveHash='ee186ed7678eba4ce4afde6c1d4c0ff8eff708043fa7bf926c2bdb28e7b59f1d'
$modelHash='e9476a13728cd75d8279f6ec8bad753a66a1957ca375a1464dc63b37db6e3916'
$archiveURL='https://github.com/Comfy-Org/ComfyUI/releases/download/v0.50.0/ComfyUI_windows_portable_nvidia.7z'
$modelURL='https://huggingface.co/Comfy-Org/stable-diffusion-1.5/resolve/9cfd069101959ca3828bf9c04a4419870832b74f/'+$model

function Get-ComfyState {
    try {
        $request=[Net.HttpWebRequest]::Create('http://127.0.0.1:8188/system_stats')
        $request.Proxy=$null
        $request.AllowAutoRedirect=$false
        $request.Timeout=3500
        $response=$request.GetResponse()
        try {
            if ([int]$response.StatusCode -ne 200) { throw '応答が違います' }
            $stats=(New-Object IO.StreamReader($response.GetResponseStream())).ReadToEnd() | ConvertFrom-Json
            if ($stats.system.comfyui_version) { return $stats }
        } finally { $response.Dispose() }
    } catch {}
}
function Test-Starter($x64,$vram,$ram,$free,$tools) {
    if (!$x64) { '64ビット版 Windows (x64) が必要です' }
    if ($vram -lt 4096) { 'NVIDIA の専用メモリ 4 GiB 以上を確認できません。ドライバーも確認してください' }
    if ($ram -lt 7.5) { '搭載メモリ 8 GB が目安です' }
    if ($free -lt 16) { '保存先に 16 GiB の空きが必要です' }
    if (!$tools) { 'Windows の curl.exe と 7z 対応の tar.exe を確認してください' }
}
function Get-VerifiedFile($url,$name,$size,$hash) {
    $file=Join-Path $base $name
    if (!(Test-Path -LiteralPath $file)) {
        $part=$file+'.part'
        Write-Host "取得中  $name  通信が切れた場合は再実行できます"
        if (!(Test-Path -LiteralPath $part) -or (Get-Item -LiteralPath $part).Length -lt $size) {
            & "$env:SystemRoot\System32\curl.exe" -fL --proto '=https' --proto-redir '=https' --speed-time 80 --speed-limit 512 --connect-timeout 25 -C - -o $part $url
            if ($LASTEXITCODE) { throw "取得できません。通信を確認し再実行してください。再開非対応の場合は $part を別名で保管してください" }
        }
        if ((Get-Item -LiteralPath $part).Length -ne $size -or (Get-FileHash -LiteralPath $part).Hash -ne $hash) { throw "取得データが一致しません。実行しません。 $part を別名で保管してください" }
        [IO.File]::Move($part,$file)
    } elseif ((Get-Item -LiteralPath $file).Length -ne $size -or (Get-FileHash -LiteralPath $file).Hash -ne $hash) {
        throw "保存済みデータが一致しません。上書きしません。 $file を確認してください"
    }
    return $file
}
function Install-Starter {
    if (Test-Path -LiteralPath $portable) { throw '同じ場所に環境があります。上書きしません' }
    [void][IO.Directory]::CreateDirectory($base)
    $zip=Get-VerifiedFile $archiveURL 'portable.7z' 1970315900 $archiveHash
    $weights=Get-VerifiedFile $modelURL 'sd15.safetensors' 2132696762 $modelHash
    $temp=Join-Path $base ([guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($temp)
    Write-Host '展開中です。数分かかる場合があります'
    & "$env:SystemRoot\System32\tar.exe" -xf $zip -C $temp
    if ($LASTEXITCODE) { throw '展開に失敗しました。空き容量と tar の 7z 対応を確認し、手動導入は README.md を参照してください' }
    $build=Join-Path $temp 'ComfyUI_windows_portable'
    foreach ($rel in @('python_embeded\python.exe','ComfyUI\main.py','ComfyUI\models\checkpoints')) {
        if (!(Test-Path -LiteralPath (Join-Path $build $rel))) { throw '展開先が想定と異なります。起動しません' }
    }
    [IO.File]::Copy($weights,(Join-Path $build "ComfyUI\models\checkpoints\$model"))
    [IO.File]::WriteAllText((Join-Path $build '.muse-starter'),$archiveHash)
    [IO.Directory]::Move($build,$portable)
}

function Connect-Muse($models,$python) {
    $ts=Join-Path $env:ProgramFiles 'Tailscale'
    if (Test-Path -LiteralPath "$ts\tailscale.exe") { $env:Path=$ts+';'+$env:Path }
    if (!(Get-Command tailscale.exe -ErrorAction SilentlyContinue)) {
        Write-Host 'PC と Muse を非公開でつなぐには Tailscale が必要です。https://tailscale.com/download/windows'
        if ((Read-Host '公式インストーラーを取得し、署名を確認して開きますか？ Y / N') -ne 'Y') { return }
        $installer=Join-Path $env:TEMP ('tailscale-'+[guid]::NewGuid().ToString('N')+'.exe')
        & "$env:SystemRoot\System32\curl.exe" -fL --proto '=https' --proto-redir '=https' -o $installer https://pkgs.tailscale.com/stable/tailscale-setup-latest.exe
        if ($LASTEXITCODE) { throw 'Tailscale を取得できません' }
        $sig=Get-AuthenticodeSignature -LiteralPath $installer
        if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.GetNameInfo('SimpleName',$false) -notmatch '^Tailscale Inc\.?$') { throw 'Tailscale の署名を確認できません。起動しません' }
        Start-Process -FilePath $installer -Wait
        $env:Path=$ts+';'+$env:Path
    }
    Write-Host 'PC の Tailscale と Muse の Tailscale コネクタを同じネットワークに接続してください。'
    Write-Host 'https://login.tailscale.com/admin/machines で自分の端末を確認。表示名が違うときだけ入力します。'
    $peer=(Read-Host '端末名（初期値 muse） Enter で接続へ').Trim()
    if (!$peer) { $peer='muse' }
    if ($peer -notmatch '^[a-zA-Z0-9][a-zA-Z0-9-]{0,62}$') { throw '端末名を確認してください' }
    $parameters=@('--peer',$peer)
    if ($models) { $parameters+=$models }
    $launcher=@()
    if (!$python) {
        if (Test-Path -LiteralPath "$PSScriptRoot\..\python_embeded\python.exe") { $python="$PSScriptRoot\..\python_embeded\python.exe" }
        elseif (Get-Command py.exe -ErrorAction SilentlyContinue) { $python='py.exe'; $launcher=@('-3') }
        else { $python='python.exe' }
    }
    & $python @launcher -I -B -X utf8 -c "import sys,runpy,os;sys.path.insert(0,os.getcwd());runpy.run_path('pc_setup.py',run_name='__main__')" @parameters
    if ($LASTEXITCODE) { throw '接続を確認できません。上の表示と COMFYUI.md の対処をご覧ください。既存版では Python 3.10 以上が必要です' }
}
function Get-RunningPortable {
    try {
        $listeners=@(Get-NetTCPConnection -LocalPort 8188 -State Listen -ErrorAction Stop | Where-Object { $_.LocalAddress -eq '127.0.0.1' })
        if ($listeners.Count -ne 1) { return }
        $exe=(Get-Process -Id $listeners[0].OwningProcess -ErrorAction Stop).Path
        if ($exe -ne $engine) { return }
        if ((Get-Content -LiteralPath "$portable\.muse-starter" -Raw) -eq $archiveHash) { return $root }
    } catch {}
}
function Start-MangaEngine([int]$port=8188) {
    # Only adjust the environment inherited by the isolated starter, never the user's settings.
    $before=$env:CUDA_FORCE_PTX_JIT
    try {
        if ($before -eq '1') { $env:CUDA_FORCE_PTX_JIT=$null }
        & $engine -s -c "import torch,sys;sys.exit(0 if torch.cuda.is_available() and torch.ones(1,device='cuda').item()==1 else 1)"
        if ($LASTEXITCODE) { throw 'GPU での演算を確認できません。ドライバーと GPU の対応を確認してください。既存環境は 1、Muse 単独なら PC は不要です' }
        return Start-Process -FilePath $engine -WorkingDirectory $portable -ArgumentList "-s ComfyUI/main.py --windows-standalone-build --listen 127.0.0.1 --port $port --disable-auto-launch" -PassThru
    } finally { $env:CUDA_FORCE_PTX_JIT=$before }
}


function Start-Guide {
    Write-Host 'Super FURU AI 4-koma System for Muse   |   PC セットアップ'
    $live=Get-ComfyState
    $ram=0; $vram=0; $free=0
    try { $ram=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB } catch {}
    try { $free=[IO.DriveInfo]::new([IO.Path]::GetPathRoot($base)).AvailableFreeSpace / 1GB } catch {}
    try {
        $rows=& nvidia-smi.exe --query-gpu=memory.total --format=csv,noheader,nounits
        if ($LASTEXITCODE -eq 0) { $vram=[int](@($rows)[0]) }
    } catch {}
    $x64=($env:PROCESSOR_ARCHITECTURE -eq 'AMD64')
    $tools=(Test-Path "$env:SystemRoot\System32\curl.exe") -and (Test-Path "$env:SystemRoot\System32\tar.exe")
    $issues=@(Test-Starter $x64 $vram $ram $free $tools)
    Write-Host ('メモリ {0:N1} GiB  /  NVIDIA 先頭GPU {1} MiB  /  空き {2:N1} GiB  （0 は未確認）' -f $ram,$vram,$free)
    if ($live) {
        Write-Host '既存の ComfyUI を検出。再インストールしません。'
        foreach ($device in $live.devices) { Write-Host ('使用中のデバイス {0}  専用領域の報告値 {1:N1} GiB' -f $device.type,($device.vram_total / 1GB)) }
    } else { Write-Host '127.0.0.1:8188 に応答なし。導入済みなら先に ComfyUI を起動してください。' }
    if ($issues.Count) { Write-Host '新規自動導入の条件を確認できません。既存環境や Muse 単独は別途利用できます。'; $issues|ForEach-Object { Write-Host "・$_" } }
    else { Write-Host 'SD 1.5 入門用の容量・基本条件 OK。GPU とドライバーの互換性は起動時、作画可否は画像で確認します。' }
    if ($Check) { return }
    if (!$PrepareOnly) {
        Write-Host '1  既存の ComfyUI を使う（入れ直しなし）'
        Write-Host '2  入門セットを新規導入 / 起動する'
        Write-Host '0  終了。Muse だけなら ZIP を添付し「設定して」と送ってください'
        $choice=Read-Host '番号を入力'
        if ($choice -eq '1') {
            if (!$live) { throw '既存の ComfyUI を起動し、もう一度 1 を選んでください' }
            $models=Get-RunningPortable
            if ($models) { Write-Host '起動中の入門セットに再接続します'; Connect-Muse $models $engine; return }
            $models=(Read-Host 'models の場所（自動検出は Enter、フォルダーの貼り付けも可）').Trim().Trim('"')
            $python=$null
            if ($models) {
                if (![IO.Path]::IsPathRooted($models) -or !(Test-Path -LiteralPath $models -PathType Container)) { throw 'models の場所を確認してください' }
                if ($models -eq $root -and (Test-Path $engine)) { $python=$engine }
                else {
                    $embedded=Join-Path (Split-Path (Split-Path $models -Parent) -Parent) 'python_embeded\python.exe'
                    if (Test-Path -LiteralPath $embedded -PathType Leaf) {
                        Write-Host "検出した付属 Python  $embedded"
                        if ((Read-Host 'ご自身の Portable 版と一致し、この Python を使うときは Y') -eq 'Y') { $python=$embedded }
                    }
                }
            }
            Connect-Muse $models $python
            return
        }
        if ($choice -ne '2') { return }
        if ($live -or (Get-NetTCPConnection -LocalPort 8188 -State Listen -ErrorAction SilentlyContinue)) { throw '8188 は使用中です。実行中の環境は止めません。既存なら 1 を選んでください' }
    }
    if (!(Test-Path -LiteralPath $portable)) {
        if ($issues.Count) { throw 'ダウンロードを開始しません。上の項目を確認してください' }
        Write-Host "専用フォルダー $base"
        Write-Host 'ComfyUI Portable v0.50.0 と SD 1.5（合計約 4.1 GB）を取得します。'
        Write-Host 'https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.50.0'
        Write-Host 'https://huggingface.co/Comfy-Org/stable-diffusion-1.5   CreativeML OpenRAIL-M'
        if ((Read-Host '利用条件と保存先を確認し、取得と展開を許可しますか？ Y / N') -ne 'Y') { return }
        Install-Starter
    }
    if (!(Test-Path $engine) -or !(Test-Path "$root\checkpoints\$model") -or (Get-Content -LiteralPath "$portable\.muse-starter" -Raw) -ne $archiveHash) { throw '専用環境を確認できません。上書きせず停止します' }
    if ($PrepareOnly) { Write-Host '準備完了'; return }
    Write-Host 'ComfyUI を起動します。作画中はウィンドウを閉じないでください。'
    $job=Start-MangaEngine
    for ($i=0;$i -lt 90;$i++) {
        Start-Sleep 2
        if ($job.HasExited) { throw '起動できません。GPU ドライバーと COMFYUI.md を確認してください' }
        if (Get-ComfyState) { Connect-Muse $root $engine; return }
    }
    throw '起動を待っています。起動後は 1 から接続してください'
}
if ($MyInvocation.InvocationName -ne '.') {
    try { Start-Guide } catch { Write-Host $_.Exception.Message; exit 1 }
}
