# Super FURU AI 4-koma System for Muse v0.0.9

<a href="https://youtu.be/WFNAaQ4hsQ0"><img width="315" src="docs/links/youtube.png" alt="YouTube で使い方を見る"></a> <a href="https://github.com/FURUYAN1234/super-furu-4koma-muse/archive/refs/heads/main.zip"><img width="315" src="docs/links/zip.png" alt="アプリの ZIP をダウンロード"></a>

<a href="https://note.com/happy_duck780/n/nd371b77de721"><img width="315" src="docs/links/note.png" alt="note で作例と手順を見る"></a> <a href="docs/guide.pdf"><img width="315" src="docs/links/guide.png" alt="説明書 PDF を読む"></a>

<a href="https://github.com/FURUYAN1234/super-furu-4koma-muse"><img width="315" src="docs/links/repo.png" alt="GitHub で配布ページを開く"></a> <a href="https://github.com/FURUYAN1234/super-furu-4koma-muse/releases/tag/v0.0.9"><img width="315" src="docs/links/release.png" alt="日英の技術資料と配布ファイル"></a>

**For the AI agent in Muse. No image API key. / Muse 専用。AI エージェントに頼んで使います。作画用 API キーの入力は不要です。**

まず、この下の「初めての方へ」をお読みください。Muse に「使い方を一つずつチャットで教えて」と頼む方法もあります。[![AI に貼る依頼文](docs/links/link-01.svg)](AI-REQUESTS.txt) も利用できます。絵を描き直さない [![コマ割りと会話の調整](docs/links/link-02.svg)](docs/layout.md) に対応しています。

**① Muse だけで使う**　通常は以下の3ステップで VM 内の Anima が動きます。PC の設定は不要です。

**② 自分の PC の GPU も使う**　[![初回の接続とモデルの選び方](docs/links/link-03.svg)](COMFYUI.md) に従って PC-Start.cmd を開き、接続ファイルを Muse に渡します。「ComfyUI の Nova Anime XL で描いて」と指定したときだけ自分の PC に作画文を送ります。PC 側の対応モデルや部品が必要です。 / Optional PC mode uses your private Tailscale connection and compatible local ComfyUI models. [![Setup guide](docs/links/link-04.svg)](COMFYUI.md)

「顔や目に吹き出しがかからないように、見切れも確認して組み直して」と Muse に頼めます。Muse が画像を見て保護する範囲を指定し、アプリが重なりを調べて配置を調整します。[![切り抜きの確認方法](docs/links/link-05.svg)](docs/layout.md)

**この ZIP を受け取った方へ**　手元の v0.0.9 をそのまま使えます。[![同梱の説明書 PDF](docs/links/link-06.svg)](docs/guide.pdf) は印刷したい方向けです。ダウンロードし直す必要はありません。 / Use the supplied archive and its bundled manual.

1. GitHub の「Code」→「Download ZIP」で入手。 / Choose Code → Download ZIP.
2. Attach it to your Muse chat. / ZIP を自分の Muse に渡す。
3. Say “Set it up.” / **「設定して」と言う。**

[![説明書 PDF](docs/links/link-07.svg)](docs/guide.pdf)　／　[![PC 接続](docs/links/link-08.svg)](COMFYUI.md)　／　[![AI への依頼文](docs/links/link-09.svg)](AI-REQUESTS.txt)

Muse runs Anima directly in its Linux VM. There is no separate app window. / Muse の Linux 仮想環境で Anima を直接動かします。台本から作画・組版・検査までチャットで進め、完成ページもそこで受け取ります。専用のブラウザー画面はありません。

The ZIP includes the code, both skills, tests and guides. Initial model downloads require network access. Muse plan limits apply. / ZIP に本体・導入と制作の両スキル・テスト・説明書を同梱。初回はモデルや依存ソフトの取得に通信が必要です。フォントとモデルは別途用意します。既定の作画は VM 内で完結します。PC モードでは自分の ComfyUI が画像を生成します。Muse 自体の利用条件と仮想環境の制限は適用されます。

## 初めての方へ　まず、どこで描きますか？

**Muse だけで試す**　ZIP を自分の Muse に添付して、次の一文を送ります。PC の設定はありません。

> この ZIP を読み、仮想環境の Anima で描けるようにして。今の作品は残して、モデル取得の前に容量と利用条件を教えて。まず雪の駅を舞台に、右読みの4コマを1ページ。台本で一度止めてください。

**自分の PC で描く**　別のモデルを選びたい方の手順です。まず Muse に上の ZIP を渡しておきます。PC に ComfyUI があれば入れ直す必要はありません。初めての場合は、次の順で準備します。PC 側で作業できる AI に頼む場合は下の文例を使えます。

### Windows なら、まず PC-Start.cmd

ZIP を右クリックして「すべて展開」。中の **PC-Start.cmd** をダブルクリックします。最初にメモリ・NVIDIA の専用メモリ・保存先の空きと、起動中の ComfyUI を調べます。0 は未確認です。番号を入れる前には何もインストールしません。診断だけなら 0 で終了できます。

| 画面で選ぶ番号 | その後の操作 |
|---|---|
| 1　既存の ComfyUI | いつもの ComfyUI を先に起動。models の場所は自動検出なら Enter。別の場所なら、そのフォルダーのパスを貼ります。既存のモデル・ノード・起動設定はそのままです。 |
| 2　入門セット | Windows x64 と NVIDIA 用です。保存先と利用条件を読み、よければ Y。公式 Portable 版と SD 1.5 を取得し、両方の SHA-256 を照合して専用の場所に展開・起動します。停止後も 2 で起動できます。起動済みなら 1 を選び、専用環境が検出されれば付属 Python とモデルを使います。 |
| 0　終了 | PC の準備をやめ、Muse 内の Anima で作れます。 |

新規自動導入の目安は搭載メモリ 8 GB、先頭 NVIDIA GPU の専用メモリ 4 GiB、空き 16 GiB、Windows の curl と 7z を読める tar です。これは入門セット用の事前検査です。起動前に GPU で小さな演算を試します。入門セットでは強制 PTX コンパイルの指定を起動時だけ外し、PC の設定は維持します。他のモデルでの動作は保証しません。既存利用ではこの基準で止めません。新規取得は合計約 4.1 GB。保存先は `%LOCALAPPDATA%\MuseManga` です。[![ComfyUI 本体](docs/links/link-10.svg)](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.50.0) と [![SD 1.5 の利用条件](docs/links/link-11.svg)](https://huggingface.co/Comfy-Org/stable-diffusion-1.5) をご確認ください。

**つなぐ**　Tailscale がなければ確認後に公式インストーラーを取得し、発行元の署名を検査して開きます。PC でログインし、Muse の設定でも Tailscale コネクタを同じネットワークにつなぎます。[![端末一覧](docs/links/link-12.svg)](https://login.tailscale.com/admin/machines) と接続先を照合します。自分の Muse と一致したときだけ Y。作成した **comfyui.local.json** は自分の Muse にだけ添付します。中継画面は開いておきます。

> この PC につないで、使えるモデルを教えて。入門セットなら ComfyUI の v1-5-pruned-emaonly-fp16 で、雪の駅をまず1コマ、512×512 で描いて。

**詰まったら**　8188 が使用中なら起動済みのものを確認し、1 を使います。既存環境で Python がないときは下の手動手順で Portable 付属の Python を使えます。端末や HTTPS の初回承認は本人が行います。Windows が実行を制限した場合は保護設定を変えず、次の手順か Muse 単独を使ってください。[![接続とトラブル対処](docs/links/link-13.svg)](COMFYUI.md)


制作中は原則コマごと、最低でもページの組版ごとに、完了コマ数・ページと問題点を短くお伝えします。接続や作画で詰まった場合はその時点でお知らせします。

## Muse への頼み方　表紙とページ数をまとめて伝える

表紙は「扉絵」と同じ意味で使います。総ページ数には表紙も含めます。表紙なしなら、本文の枚数がそのまま合計です。

**表紙なし・全1ページ**

> 『始発を待つ』。表紙なし、本文1ページに右読みの4コマ。雪の駅で駅員が始発を待つ話。台本を先に見せて。

**表紙あり・全2ページ**

> 表紙1枚と本文1ページで全2ページ。表紙には駅の時計と題字を入れて、作者名はなし。本文は4コマでお願いします。

**複数ページ・全5ページ**

> 表紙1枚と本文4ページで全5ページ。駅員の服と髪形をそろえて。まずページごとのあらすじを見せて。承認後は1ページずつ描いて、最後に通して確認したい。

**参照画像と描き直し**

> 自分の ComfyUI で、参照画像を使えるモデルだけ教えて。使える場合は添付の駅員の服と髪形を保って、時計を指す場面を1枚。使えない場合は、作画の前に教えて。

PC ごとにモデル、ノード、エンコーダー、VAE が違うため、一覧も変わります。現行版の ComfyUI 経由で参照作画に対応するのは、必要な部品がそろった **Qwen Image 2.1 Turbo の対応構成** です。入門セットの SD 1.5 は文章からの作画用です。候補が0件のこともあります。Muse 内の Anima は対応する SnapRef が設定済みのときに限り、1人の参照を使えます。

> 絵は変えずに、会話の吹き出しを話す人の近くへ。目や顔に重ねず、モノローグは枠の端に。左上の空白を詰め、コマの間隔をそろえて。


## 好きなモデルを追加するには

1. 作者の配布ページで種類、必要な GPU メモリ、作例、利用条件を確認します。商用利用や公開の条件はモデルごとに違います。最初は SD 1.5 または SDXL の通常のチェックポイントで、VAE を含む `.safetensors` が分かりやすい選択です。LoRA だけでは作画できません。
2. 配布元を確認して取得し、作者が SHA-256 を示していれば照合します。取得した実行ファイルや知らないスクリプトは開きません。配布元での同意、ログイン、有料の購入は本人が行います。
3. **使っている ComfyUI** の `models\checkpoints` に置きます。入門セットはエクスプローラーのアドレス欄に `%LOCALAPPDATA%\MuseManga\ComfyUI_windows_portable\ComfyUI\models\checkpoints` を貼り付けて開けます。同名ファイルは上書きしません。Anima と Qwen は別の構成です。必要な部品は COMFYUI.md の対応表を確認します。
4. 作画が終わってから ComfyUI を再起動します。Muse に「ComfyUI のモデル一覧を更新して。追加したモデルで雪の駅を1枚だけ描いて」と頼みます。接続先が同じなら接続ファイルの再送は不要です。候補がないときは保存先、モデルの種類、部品不足を確認します。モデル本体を Muse に添付する必要はありません。

**PC 側の AI に頼む例**

> 試したいモデルは「〇〇」です。配布元、利用条件、容量、この PC で使えるかを調べて。使っている ComfyUI の保存先を確認し、私が許可したら追加して。元のモデルは残し、勝手に購入したりノードを入れたりしないで。最後に1枚で試したい。


### 1　手動で準備する場合　PC で絵を1枚出す

ここでは Windows 64ビットと NVIDIA GPU を例にします。タスク マネージャーの「パフォーマンス」→「GPU」で機種を、エクスプローラーの「PC」で空き容量を確認。本体を展開する場所とモデルの保存場所が必要です。

1. [![ComfyUI の公式 Windows Portable 版](docs/links/link-14.svg)](https://docs.comfy.org/installation/comfyui_portable_windows)で機種に合うものを取得します。.7z を展開し、ComfyUI と python_embeded が並ぶフォルダーを開きます。ここでは同梱の Python を使えます。
2. 最初の例は SD 1.5 です。[![モデルの利用条件](docs/links/link-15.svg)](https://huggingface.co/Comfy-Org/stable-diffusion-1.5)を確認し、同意できたら [![v1-5-pruned-emaonly-fp16.safetensors（約2.13 GB）](docs/links/link-16.svg)](https://huggingface.co/Comfy-Org/stable-diffusion-1.5/blob/main/v1-5-pruned-emaonly-fp16.safetensors) の Download から取得。展開先の ComfyUI → models → checkpoints に保存します。既存ファイルは上書きしません。
3. run_nvidia_gpu.bat を開き、黒い画面を残します。ブラウザーで `http://127.0.0.1:8188` を開き、[![公式の入門例](docs/links/link-17.svg)](https://docs.comfy.org/tutorials/basic/text-to-image)に沿って Load Checkpoint で先ほどのファイルを選びます。512×512で「a red apple on a table」を Run。絵が出れば次へ。出なければ先にモデルの置き場所と黒い画面のエラーを確認します。

### 2　PC と Muse をつなぐ

1. [![Tailscale の Windows 版](docs/links/link-18.svg)](https://tailscale.com/download/windows)の .exe を実行し、右下の通知領域からログインします。次に Muse の設定で Tailscale コネクタを選び、同じネットワークにログイン。[![端末一覧](docs/links/link-19.svg)](https://login.tailscale.com/admin/machines)で PC と Muse が両方オンラインか確かめます。コネクタが使えなければ、Muse 単独で進められます。
2. 管理画面の DNS で MagicDNS と [![HTTPS 証明書の設定](docs/links/link-20.svg)](https://tailscale.com/docs/how-to/set-up-https-certificates)を確認します。証明書の端末名が公開ログに載り得ます。組織のネットワークなら管理者に相談し、許可の範囲を広げないでください。インターネットへ公開する Funnel は使いません。
3. 漫画アプリの ZIP を PC でも展開します。PC-Connect.cmd が入ったフォルダーごと python_embeded の隣に置き、PC-Connect.cmd を開きます。モデルの場所を聞かれたら models フォルダーを PC-Connect.cmd にドロップ。自分の Muse の端末名と IP が一致したら Y を入力。端末名が muse と異なる場合は PC の AI に実際の端末名を伝え、--peer で指定してもらいます。
4. 3/3 と表示されたら画面を開いたまま、できた comfyui.local.json を自分の Muse にだけ添付します。次からは PC と ComfyUI と中継を起動し、「ComfyUI の〇〇で描いて」と頼めます。パスワードはチャットに貼りません。

### 3　AI に頼む場合の文例

**PC で作業できる AI へ**　アプリの ZIP の場所を伝えます。

> GPU と空き容量、ComfyUI、モデル、Tailscale を確認して。今の環境を優先し、不足分だけ公式の入手先・容量・利用条件を見せ、私の同意後に導入して。PC で1枚試し、Muse との非公開接続を準備して、接続ファイルの場所を教えて。ログインと承認は私が行うので、一つずつ案内して。既存の作品や設定は消さず、課金や公開はしないで。

**Muse の AI へ**　コネクタの接続時は「PC と同じ Tailscale に接続したいのでログイン手順を案内して」と伝えます。接続ファイルができたら次の文を送ります。

> ZIP を新しい場所で検査し、今の作品と設定を残して使えるようにして。添付した接続ファイルの PC にだけつなぎ、モデル一覧を見せて。私が選んだモデルで1コマ試して。作画前に参照画像・句点・題字・透かしを確認し、接続結果と完成画像を見せて。公開・課金はしないで。

### 4　絵は気に入ったけれど配置が気になるとき

> 今の絵と台詞で組み直して。左上の空きをなくし、段の上下と枠の間隔をそろえて。会話は話者の顔に近づけ、モノローグは元の位置のままで。A4と縮小版を見せて。

顔と口元はエージェントが絵を見て指定します。原画を描き直さずに組み直せます。枠の比率を変えたときは帽子や小物が隠れていないか確認してください。

## Inside Muse / どこで何をするのか

![Roles in the VM / 仮想環境の構成図](docs/inside.png)

| Component / 担当 | Task / 役割 | Output / 結果 |
| --- | --- | --- |
| Muse AI agent / AI エージェント | Plan dialogue, framing and reading order / 台詞・構図・コマ割りを決める | Page data / ページ原稿 |
| Anima | Draw one panel at a time / １コマずつ描く | Original PNG and revision / 原画と版番号 |
| Layout engine / 組版処理 | Draw borders, balloons and vertical text / 枠・吹き出し・縦書きを配置 | A4 PNG 2480×3508 + preview / 縮小版 1080×1528 |

## First page / 最初の１ページ

![Example conversation / 会話イメージ](docs/chat.png)

**Setup / 初回の依頼**

> Read AGENTS.md, set up the VM and show me the sample page. / AGENTS.md を読み、仮想環境に設定して。見本の「始発を待つ」を１ページ作って、縮小版と A4 原寸の PNG を見せて。

![Waiting for the first train / 始発を待つ](docs/station.png)

Read the top row from right to left. The middle panel has a caption. The final balloon is on the left, clear of the face. / 見本「始発を待つ」。上段は右から左へ。中央の横長のコマでは、台詞の代わりに「午前六時。」と地の文を入れました。最後のコマは、駅員の表情を隠さないように吹き出しを左へ。フォントの題字、ウォーターマークなしの例です。

### Before drawing / 作画前にエージェントが聞くこと

- **参照画像はありますか？　句点を付けますか？** 絵の見た目の参考になる画像があれば指定します。参照画像を使えるモデルと必要な設定を確認してから進めます。
- **Watermark? / ウォーターマークを付けますか？** Only if yes, choose the default below or supply one line. / 「付ける」と答えたときだけ、次の既定文か、お好きな１行かを選びます。「なし」なら本編最終ページ右下は空欄。作者名や扉絵のクレジットは別に選べます。
  > Generated by Meta AI / Super FURU AI 4-koma System for Muse
- **Typeset title or custom logo? / タイトルはフォントで組みますか？　作品専用のロゴをデザインしますか？** The agent shows a design for approval before placing it. / ロゴならエージェントが案を見せ、採用したものを先頭ページに配置します。

**Start a new story / 新作を頼む**

> A station attendant, 42, and a traveler, 35, are waiting for the first train. Show me the script first. Four panels, one monochrome page, right to left, no cover, author or footer credits. Use full stops. / 雪の駅で始発を待つ42歳の駅員と35歳の旅人。最後に、二人が待っていたのは列車ではなく駅前のパン屋の開店だと分かる話にして。白黒１ページ、右読み４コマ。扉絵・作者名・左右の表記なし、句点あり。まず台本だけ見せて。

**Approve and revise / 作画と修正**

> Draw the approved script and check the page. / この台本で描いて。顔に吹き出しが重なっていないか、右から台詞が読めるか確認して。

> Keep the art and change only the last line. / 絵はそのままで、最後の台詞だけ「焼けたよ。」に変更。吹き出しを左上に移して、もう一度組んで。

![Production steps / 制作フロー](docs/flow.png)

**Script → artwork → layout → review / 台本 → 作画 → 組版 → 検査**  
A page holds 4–8 panels or one full-page cover. / 本編は１ページ４〜８コマ。扉絵は全面に絵を敷いて題字を重ねられます。文字だけの修正では、採用した絵を再利用します。絵を直すときはコマ番号と変更点を伝えます。

## Why Muse? / なぜ、わざわざ for Muse？

You can draw in the Muse VM, then edit dialogue with the same artwork. / Muse の仮想環境で作画から組版まで進められます。絵が決まったら、台詞の修正だけを何度でも頼めます。利用規約と権利を守ってお使いください。

### Cover and story / 扉絵と本編の作例

| Cover / 扉絵 | Story 1 / 本編１ | Story 2 / 本編２ |
| --- | --- | --- |
| ![Cover / 扉絵](docs/cover.png) | ![Page 1 / 本編１](docs/page1.png) | ![Page 2 / 本編２](docs/page2.png) |

Only the three pages above are pixelated to 12×17 blocks. / 上の扉絵と本編の３枚だけ、公開用に各ページ全体を12×17ブロックに加工しています。実際の出力にはこの加工は入りません。

## Setup and troubleshooting / 導入と困ったとき

Linux x86_64 in Muse, Python 3.12, Node.js 22, MCP SDK 1.30.0, Pillow, a Japanese font and anima-cpu. / Muse の Linux 仮想環境で左記の構成と日本語フォントを使います。MCP はエージェントとプログラムをつなぐ仕組みです。SDK 2.x は対象外です。

[![Start / 最初の案内](docs/links/link-21.svg)](AGENTS.md) · [![Setup / 導入と API 設定](docs/links/link-22.svg)](SETUP.md) · [![Guide / 説明書 PDF](docs/links/link-23.svg)](docs/guide.pdf) · [![Setup skill / 導入スキル](docs/links/link-24.svg)](skills/super-furu-4koma-setup/SKILL.md) · [![Production skill / 制作スキル](docs/links/link-25.svg)](skills/4koma-production/SKILL.md) · [![Layout / 組版仕様](docs/links/link-26.svg)](docs/layout.md) · [![Example / 原稿例](docs/links/link-27.svg)](examples/station.json)

| Symptom / 症状 | Ask Muse to check / Muse に確認を頼む点 |
| --- | --- |
| Tools missing / ツールがない | Check the Python path and reconnect MCP. / Python の場所と SDK の版を照合し MCP を再接続。 |
| No artwork / 絵が出ない | Check sd-cli, models and available space. / 実行権限・モデル・空き容量を確認。 |
| Missing glyphs / 文字化け | Set FURU_FONT to a Japanese font and reassemble. / 日本語フォントを指定し、同じ原画で再組版。 |
| Reversed dialogue / 読み順が逆 | Review warnings and reposition the balloons. / 警告のコマと台詞を照合して位置を修正。 |

## No warranty or individual support / ノークレーム・ノーサポート

Provided as is. If you find a bug, ask your AI agent to diagnose and fix your copy. / 無保証・自己責任でご利用ください。作者は個別の問い合わせや修正依頼には対応しません。不具合があれば、ご自身の AI エージェントにこの一式を読ませて修正してください。

> Back up my work, reproduce the issue on a copy, fix it and rerun the tests. / 原稿と設定を退避して。このリポジトリと tests を読み、複製で不具合を再現し、原因を直して。修正前に失敗したテストと既存テストをもう一度実行し、結果を教えて。原稿や設定は外部に送らないで。

## License / ライセンス

[![MIT](docs/links/link-28.svg)](LICENSE) © 2026 FURU. Includes prompt conversion logic from nano-banana-pro. Model licenses are separate. / 原版のプロンプト変換処理を含みます。モデルには各配布元の条件が適用されます。

作画前に句点の有無と「参照画像はありますか」を確認します。[![PC の Qwen Image 2.1 Turbo で画像1枚を使う方法](docs/links/link-29.svg)](COMFYUI.md)も参照してください。
