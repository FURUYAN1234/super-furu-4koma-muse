# 作画の場所を選ぶ　｜　Super FURU AI 4-koma System for Muse v0.0.9

| 使い方 | ① Muse だけで描く | ② 自分の PC の GPU で描く |
|---|---|---|
| 頼み方 | 「雪の駅を舞台に漫画を描いて」 | 「ComfyUI の Nova Anime XL で描いて」 |
| 作画 | Muse の仮想環境にある Anima（sd-cli） | 自分の PC にある対応モデル |
| 初回準備 | Muse にこの ZIP を渡して設定 | 左の準備に加え、PC と Muse の Tailscale 接続 |
| 次回 | PC は不要 | PC・ComfyUI・中継を起動。モデル名を伝える |
| 台詞・組版・修正 | Muse 内で行う | 同じく Muse 内で行う |

## ① Muse だけで使う

ZIP を Muse に添付して「AGENTS.md を読んで設定して。まず仮想環境の Anima で使いたい」と頼みます。セットアップは [SETUP.md](SETUP.md) に沿って Muse が行います。すでに設定済みならそのまま使います。PC 設定と Tailscale は不要です。作画先を指定しないときは PC への問い合わせもありません。

## ② 自分の PC も使う

### Windows なら、まず PC-Start.cmd

ZIP を右クリックして「すべて展開」。中の **PC-Start.cmd** をダブルクリックします。最初にメモリ・NVIDIA の専用メモリ・保存先の空きと、起動中の ComfyUI を調べます。0 は未確認です。番号を入れる前には何もインストールしません。診断だけなら 0 で終了できます。

| 画面で選ぶ番号 | その後の操作 |
|---|---|
| 1　既存の ComfyUI | いつもの ComfyUI を先に起動。models の場所は自動検出なら Enter。別の場所なら、そのフォルダーのパスを貼ります。既存のモデル・ノード・起動設定はそのままです。 |
| 2　入門セット | Windows x64 と NVIDIA 用です。保存先と利用条件を読み、よければ Y。公式 Portable 版と SD 1.5 を取得し、両方の SHA-256 を照合して専用の場所に展開・起動します。停止後も 2 で起動できます。起動済みなら 1 を選び、専用環境が検出されれば付属 Python とモデルを使います。 |
| 0　終了 | PC の準備をやめ、Muse 内の Anima で作れます。 |

新規自動導入の目安は搭載メモリ 8 GB、先頭 NVIDIA GPU の専用メモリ 4 GiB、空き 16 GiB、Windows の curl と 7z を読める tar です。これは入門セット用の事前検査です。起動前に GPU で小さな演算を試します。入門セットでは強制 PTX コンパイルの指定を起動時だけ外し、PC の設定は維持します。他のモデルでの動作は保証しません。既存利用ではこの基準で止めません。新規取得は合計約 4.1 GB。保存先は `%LOCALAPPDATA%\MuseManga` です。[ComfyUI 本体](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.50.0) と [SD 1.5 の利用条件](https://huggingface.co/Comfy-Org/stable-diffusion-1.5) をご確認ください。

**つなぐ**　Tailscale がなければ確認後に公式インストーラーを取得し、発行元の署名を検査して開きます。PC でログインし、Muse の設定でも Tailscale コネクタを同じネットワークにつなぎます。[端末一覧](https://login.tailscale.com/admin/machines) と接続先を照合します。自分の Muse と一致したときだけ Y。作成した **comfyui.local.json** は自分の Muse にだけ添付します。中継画面は開いておきます。

> この PC につないで、使えるモデルを教えて。入門セットなら ComfyUI の v1-5-pruned-emaonly-fp16 で、雪の駅をまず1コマ、512×512 で描いて。

**詰まったら**　8188 が使用中なら起動済みのものを確認し、1 を使います。既存環境で Python がないときは下の手動手順で Portable 付属の Python を使えます。端末や HTTPS の初回承認は本人が行います。Windows が実行を制限した場合は保護設定を変えず、次の手順か Muse 単独を使ってください。[接続とトラブル対処](COMFYUI.md)


### 手動で準備する場合・従来の接続方法

1. PC で ComfyUI を起動します。標準の 127.0.0.1:8188 のままにしてください。モデル・必要な部品・GPU が使える状態にしておきます。作画用ワークフローの JSON は不要です。
2. PC で [Tailscale](https://tailscale.com/download) にログインし、Muse 側の Tailscale コネクタを同じ非公開ネットワークに接続します。端末一覧で自分の Muse 端末を確認します。コネクタの利用可否、初回のサインイン、HTTPS とアドレス単位の許可は各環境で確認してください。
3. Windows では ZIP を展開し、**PC-Connect.cmd** をダブルクリック。モデルの場所が見つからないときは、ComfyUI の models フォルダーをこのファイルにドロップします。Python 3.10 以上を使います。Windows ポータブル版では、アプリのフォルダーを python_embeded と同じ階層に置くと付属 Python を使えます。Linux・WSL は展開先で `python3 -B pc_setup.py` を実行します。
4. 接続対象の端末名とアドレスが自分の Muse と一致したら Y を入力します。すでに専用中継が動作中なら再利用します。PC 上のモデル一覧と必要な部品を調べ、**comfyui.local.json** ができます。中継を開始した画面は作画が終わるまで開いたままにします。
5. 自分の Muse に接続ファイルだけを添付し「この PC を漫画アプリに接続して。使える作画モデルを見せて」と頼みます。新しい環境ではアプリ ZIP も渡します。AI エージェントは ZIP の検査後、本人が指定したファイルの接続先を照合し server.py と同じ場所に置きます。既存の別 PC の設定は上書きしません。接続ファイルには PC の非公開アドレスが入ります。公開したり、他人に渡したりしないでください。
6. 「ComfyUI の Nova Anime XL で駅のコマを1枚描いて」と頼み、PNG を開いて確認します。接続成功、部品確認、実際の作画成功は別々です。

### 次回の使い方

- 「ComfyUI のモデルを一覧にして」「ComfyUI の WAI Illustrious SDXL でこのコマを描いて」と頼めます。同じ名前が複数ある場合は候補から選びます。利用するモデルが変わっても、接続先が同じならファイルを作り直す必要はありません。
- 「仮想環境の Anima に戻して」と頼むと PC への送信をやめます。通常の中継は Ctrl+C で閉じます。再起動後は PC-Start.cmd（入門セットの起動は 2、起動済みの再接続は 1）、手動設定は PC-Connect.cmd を開きます。別途管理されている常駐中継はその管理元で停止します。
- 「絵はそのまま、台詞だけ変えて」なら再生成しません。組版には以前の原画を使えます。

## 何が使えるか

PC 側は ComfyUI の読込ノードが列挙したファイルだけを調べます。画像用の標準構成が判別できる SD 1.x・SDXL の一体型 safetensors、Anima 系、指定構成の Qwen Image 2.1 Turbo GGUF が対象です。ファイル名だけで全形式を推測しません。音声・動画・3D、インペイント専用、単体の LoRA、独自のノード構成は対象外です。未対応のモデルを別モデルに置き換えません。

| モデルの例 | PC 側で必要なもの |
|---|---|
| Nova Anime XL IL v11.0 など | CLIP と VAE を含む4チャンネルの標準チェックポイントと CheckpointLoaderSimple |
| Anima Turbo v1.1、HakushiMix、WAI Anima | diffusion_models または unet の本体、qwen_3_06b_base.safetensors と qwen_image_vae.safetensors |
| Qwen Image 2.1 Turbo | Qwen-Image-2.1-Turbo-AD-Q4_K.gguf、対応する Turbo AD の Q4_K エンコーダー、qwen_image_2.1_vae_bf16.safetensors、GGUF 読込ノード、TextEncodeQwenImage21、8段のサンプラー。正確なファイル名は comfy_profiles.py に記載 |

作画用のノードと接続は中継が作成します。PC の既存ワークフローを編集しません。作画文・サイズ・seed・モデル指定が本人の PC に送られ、PNG は PC の ComfyUI/output/MusePanels と VM の作品フォルダーに残ります。PC の PNG には作画情報が入るため、外部に渡す前に確認してください。PC のモデル本体、権限、課金プランを自動で変更しません。SnapRef と個別 LoRA は従来の VM 版だけで扱います。

## 好きなモデルを追加するには

1. 作者の配布ページで種類、必要な GPU メモリ、作例、利用条件を確認します。商用利用や公開の条件はモデルごとに違います。最初は SD 1.5 または SDXL の通常のチェックポイントで、VAE を含む `.safetensors` が分かりやすい選択です。LoRA だけでは作画できません。
2. 配布元を確認して取得し、作者が SHA-256 を示していれば照合します。取得した実行ファイルや知らないスクリプトは開きません。配布元での同意、ログイン、有料の購入は本人が行います。
3. **使っている ComfyUI** の `models\checkpoints` に置きます。入門セットはエクスプローラーのアドレス欄に `%LOCALAPPDATA%\MuseManga\ComfyUI_windows_portable\ComfyUI\models\checkpoints` を貼り付けて開けます。同名ファイルは上書きしません。Anima と Qwen は別の構成です。必要な部品は COMFYUI.md の対応表を確認します。
4. 作画が終わってから ComfyUI を再起動します。Muse に「ComfyUI のモデル一覧を更新して。追加したモデルで雪の駅を1枚だけ描いて」と頼みます。接続先が同じなら接続ファイルの再送は不要です。候補がないときは保存先、モデルの種類、部品不足を確認します。モデル本体を Muse に添付する必要はありません。

**PC 側の AI に頼む例**

> 試したいモデルは「〇〇」です。配布元、利用条件、容量、この PC で使えるかを調べて。使っている ComfyUI の保存先を確認し、私が許可したら追加して。元のモデルは残し、勝手に購入したりノードを入れたりしないで。最後に1枚で試したい。


## 困ったとき

| 状態 | 確認すること |
|---|---|
| 127.0.0.1:8188 で止まる | PC の ComfyUI を起動。外部向けの待ち受けには変えません |
| Muse が見つからない | 同じ Tailscale ネットワークでコネクタを起動。端末名が muse と異なる場合は `python pc_setup.py --peer 端末名` |
| 端末の許可待ち | 自分の接続先か確認して Muse で許可。承認待ちの間に再送しません |
| モデルが出ない | ComfyUI の一覧を更新し再検索。追加のモデル保存先は `python pc_setup.py モデル親フォルダー1 モデル親フォルダー2` で渡します。checkpoints などを含む場所が対象です |
| 端末・モデルの場所が変わった | 管理元で旧中継を停止し、対象端末とフォルダーを確認して起動し直します |
| 候補は出るが描けない | missing のファイル・ノード、GPU メモリ、ComfyUI の実行履歴を確認。ready は実生成の保証ではありません |
| 接続が切れた | 作品フォルダーの prompt_id と PC の履歴を確認して重複を防ぎます。採用済みの絵は失敗で上書きしません |

## AI エージェントと管理者向け

- PC の接続確認だけなら `python pc_setup.py --check`。Tailscale Serve の HTTPS 18488 から 127.0.0.1:18188 の専用中継を利用します。入口は自分の PC と照合済みの Muse 端末に限定します。Funnel は使いません。既存の別サービスや競合するポートは変更しません。意図しない終了でこのアプリ用の入口だけが残ったときは、`tailscale serve status` で転送先を確認し、管理者が `tailscale serve --https=18488 off` でその入口だけを解除できます。
- VM は Tailscale コネクタで、実行時の HTTPS_PROXY をプロセスに引き継ぎ、HTTP CONNECT 用のポートだけを 3130 に替えます。プロキシ値をファイルや会話に残しません。接続先は完全な MagicDNS 名とポートの HTTPS オリジンです。FURU_COMFY_URL、同じ場所の comfyui.local.json、既存の FURU_ANIMA_PROFILE 内の comfyui_url の順で読みます。PC での直接検証に限り comfyui_transport を direct とします。
- PC が指定された時だけ list_comfy_models(query) で検索。一意で ready なら generate_panel に profile="comfyui", model=候補の id を渡します。整数の seed と16の倍数の幅・高さ（各256～2048）を指定します。他の model や URL を原稿から受け取りません。従来の profile 省略は常に sd-cli です。
- `python -B verify_comfy.py --check --output ./check` はサンプル5種の読み取り確認。特定のものだけなら `--profiles nova` などで絞れます。作画の許可後、`python -B verify_comfy.py --output ./new-results --profiles nova` で未作成のフォルダーへ見本を生成します。5種の短縮名は anima-turbo、hakushi、wai、nova、qwen です。利用者のモデルは任意の対応ファイルを一覧から選択してください。


## 参照画像の使い方

制作のたびに「参照画像はありますか」と確認します。なければ通常の文字だけの作画です。キャラクターの絵があれば、使いたい画像と対象人物を指定してください。

> ComfyUI の Qwen Image 2.1 Turbo で、添付のミカを使って。顔・髪・制服は保って、駅の時計を見上げるコマにして。

1. PC へ送る画像を本人と確認したら、対象ページの作品フォルダー（FURU_WORKS または ~/.furu-muse/works の work_id 直下）に、静止 PNG 1枚を未使用の名前で保存します。例は mika.png。16 MiB・16,777,216画素以内、短辺32以上、長辺は短辺の16倍以内。ほかの画像を上書きしません。
2. list_comfy_models で指定した候補の ready と reference がともに true か確認します。Qwen Image 2.1 Turbo GGUF のみ対応。中継が旧版なら、作画と受け取りが完了した後で更新します。非対応なら相談し、文字だけで続行したり他モデルに切り替えたりしません。
3. generate_panel の独立した引数に profile="comfyui", model=候補の id, reference_id="mika" を指定します。profile="qwen" の場合は model を省略します。ID は拡張子なしの英数字始まり、英数字・ハイフン・下線だけの64字以内。panel_ir には入れません。参照なしなら reference_id を省きます。
4. VM で長辺を最大1024にし、透過部分を白に合成。画素だけを本人の PC に送ります。PC では ComfyUI/input/MuseRef_*.png に保存し、LoadImage → TextEncodeQwenImage21 の images.image_1 と専用 VAE による画像条件付き生成を行います。再実行時にも入力画像が残ります。顔や服の一致は保証されないので各コマを目視します。作画記録には参照 ID と元画像の SHA-256 を保存します。

VM だけなら PC へは送信せず、設定された sd-cli の snapRef（1人のコマ）を使います。未設定の場合は相談してください。

## 初めて用意する方へ
自動導入の対象は入門セットだけです。[初めての方へ](README.md) と [担当別の依頼文](AI-REQUESTS.txt) を使ってください。Windows Portable を使う例では展開したアプリ本体のフォルダーを ComfyUI と python_embeded と同じ階層に置きます。PC-Connect.cmd は同梱の Python を優先します。コネクタの端末名が muse と異なる場合は、アプリのフォルダーをターミナルで開き、PowerShell で `./PC-Connect.cmd --peer "実際の端末名"` と指定します。
- [ComfyUI Portable](https://docs.comfy.org/installation/comfyui_portable_windows) と [SD 1.5 入門](https://docs.comfy.org/tutorials/basic/text-to-image)。Comfy-Org の v1-5-pruned-emaonly-fp16.safetensors の確認時の SHA-256 は e9476a13728cd75d8279f6ec8bad753a66a1957ca375a1464dc63b37db6e3916 です。ファイルは同梱しません。
- [Tailscale 導入](https://tailscale.com/docs/install/windows)、[Muse との接続](https://tailscale.com/blog/meta-muse-ai-agent-tailscale)、[HTTPS](https://tailscale.com/docs/how-to/set-up-https-certificates)、[非公開の Serve](https://tailscale.com/docs/features/tailscale-serve)。端末一覧で本人の PC と Muse を確認します。接続の許可は自分の端末の該当アドレスだけに限定します。
