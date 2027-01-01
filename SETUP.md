# Muse の仮想環境へのセットアップ ｜ v0.0.9

## 使い方を選ぶ

- **① Muse だけ**　下記の手順で VM 内の Anima を設定します。PC 側の操作はありません。
- **② PC の GPU も使う**　基本設定後に [PC 接続ガイド](COMFYUI.md) の初回準備へ進みます。PC モデルを指定したときだけ接続します。

ZIP を Muse に添付し「設定して。AGENTS.md を読んで、見本の１ページまで確認して」と頼めます。以下は AI エージェントが **Muse の Linux 仮想環境内で** 実行する手順です。①では PC 側へのインストールはありません。作画は Anima を直接実行するので、画像生成 API の契約・キー入力・API 設定画面は不要です。Muse の利用条件、VM の空き容量や通信の制限は適用されます。

展開直後、仮想環境や設定ファイルを作る前に `python3.12 -B verify_package.py` を実行し、一覧との一致を確認してください。

## 1. Anima を確認する

ZIP を新しい作業フォルダーに展開し、`server.py` がある階層で作業します。Linux x86_64、Python 3.12、Node.js 22、Pillow、日本語フォント、stdio 形式の MCP を追加できる環境が必要です。配布版 sd-cli には glibc 2.38 以降と libgomp が必要です。`python3.12 -V`、`node -v`、`df -h .`、`fc-list :lang=ja` で確認します。

既に動く Anima があれば再利用。未導入なら [anima-cpu v1.5](https://github.com/sepiablue-ai/anima-cpu/tree/v1.5) の README、モデルごとの利用条件とインストーラーの内容を確認します。モデルとフォントは ZIP の外です。初回は GitHub、Hugging Face などから約 2.2 GB の取得があり、展開と出力用の空きも必要です。所要時間は回線と共有 CPU で変わります。

```bash
# 未導入の場合のみ
(
  set -eu
  mkdir -p "$HOME/anima-cpu-v1.5"
  cd "$HOME/anima-cpu-v1.5"
  test ! -e install.sh
  curl -fsSL https://raw.githubusercontent.com/sepiablue-ai/anima-cpu/0d9cb8a0f1424cd9bdb07fcfad6b87336a552bba/install.sh -o install.sh
  echo '75b4c279e0e18ed9e9b553f6b763f16a2a24600a036b6adb5ea24c0d581068c5  install.sh' | sha256sum -c -
  bash install.sh
)
```

`~/anima/bin-lowmem/sd-cli --version` と `~/anima` のモデルを確認。VM の Anima で参照画像を使うときだけ、同じ検証済みスクリプトに `--snapref` を付けて追加します。別の場所なら `ANIMA_HOME` にその絶対パスを設定します。

## 2. Python と日本語フォント

```bash
# 展開した本体のルートで実行
python3.12 -m venv .venv
.venv/bin/python -m pip install "mcp==1.30.0"
```

ensurepip がなく uv がある場合は、新しい展開先で最初の行を `uv venv --python /usr/bin/python3.12 --seed .venv` に置き換えます。MCP SDK は 1.30.0 固定です。2.x は対象外です。

画像処理には Pillow も必要です。VM で利用を許可された版を同じ仮想環境に用意し、`.venv/bin/python -c "import PIL; print(PIL.__version__)"` で確認してください。導入前に [Pillow の告知](https://github.com/python-pillow/Pillow/security/advisories) を確認し、導入制限がある場合は停止してください。本システムは ImageMath を使用しません。日本語フォントが標準位置にない場合は `export FURU_FONT="/実際の日本語フォントの絶対パス"` を指定します。

## 3. 仮想環境のパスに合わせる

`.venv/bin/python configure.py` を実行。ファイルの有無を確認し、本体の横に `anima.local.json` と `mcp.local.json` を作ります。既存ファイルがあれば停止します。上書きせず下の例と比較し、不足分だけを調整します。２ファイルには環境固有のパスが入ります。第三者に渡したり公開したりしないでください。

`<user>` と `/path/to` は記入例です。実行ファイルと固定引数は管理者が決め、原稿からは変更できません。参照機能がなければ `snapRefArgs` は省略します。

```json
{
  "executable": "/home/<user>/anima/bin-lowmem/sd-cli",
  "args": ["--diffusion-model", "/home/<user>/anima/anima-q4.gguf",
           "--llm", "/home/<user>/anima/qwen3-q4.gguf",
           "--vae", "/home/<user>/anima/vae.safetensors",
           "--taesd", "/home/<user>/anima/taew.safetensors",
           "--lora-model-dir", "/home/<user>/anima/loras",
           "--mmap", "--attn-type", "flash",
           "--steps", "4", "--cfg-scale", "1",
           "--sampling-method", "euler", "--scheduler", "beta", "-t", "2",
           "--negative-prompt", "text, letters, alphabet, speech balloon, word balloon, caption box, watermark, signature, logo"],
  "snapRefArgs": ["-r", "{ref}", "--snapref", "/home/<user>/anima/snapref_v3.safetensors"],
  "loras": {}
}
```

## 4. MCP サーバーの登録

Muse の MCP 設定に stdio サーバーとして登録する。

```json
{
  "mcpServers": {
    "furu-4koma": {
      "command": "/path/to/.venv/bin/python",
      "args": ["-B", "/path/to/server.py"],
      "env": {
        "FURU_WORKS": "/path/to/works",
        "FURU_ANIMA_PROFILE": "/path/to/anima.local.json",
        "SD_SNAPREF_CACHE": "/home/<user>/anima/refs/cache"
      }
    }
  }
}
```


生成した `mcp.local.json` の `mcpServers` 内の `furu-4koma` だけを、Muse が使用する VM 内の MCP 設定へ追加します。他のサーバーは保持します。上の例に加え、生成ファイルの `FURU_FONT` と `PATH` も引き継ぎます。MCP を再接続し、初期化結果が 0.0.9 で、`generate_panel`、`assemble_page`、`list_comfy_models` が見えるか調べます。同じ版番号の先行検証版と区別するため、tools/list の generate_panel.inputSchema.properties に reference_id があることも確認します。登録機能を使えないセッションでは、接続済みと報告せず、VM の MCP 設定を確認してください。

## 5. ２段階で検査する

```bash
node ir.mjs < examples/page.json
TEST_ROOT="$(mktemp -d)" .venv/bin/python -B tests/check.py
TEST_ROOT="$(mktemp -d)" .venv/bin/python -B tests/choices.py
.venv/bin/python -B tests/comfy_check.py
```

1. `MCP stdio + assembly passed` と `PASS watermark` を確認。後者は制作前の質問・右下の表記・ロゴと警告の検査です。前者は接続と組版の確認。検査用の絵を使う接続・組版試験です。
2. 下の制作前の選択を聞き、見本「始発を待つ」の `examples/station.json` のコピーに回答を反映します。`node ir.mjs < コピーのファイル名` の出力の `ir.panels` を順に `generate_panel` へ渡します。１ページ共通の未使用 `work_id`、`panel_ir`、`size` と整数の `seed` を指定。PC 作画なら [PC の設定と参照手順](COMFYUI.md) に沿って profile、必要なら model と reference_id を追加します。VM の１〜４コマ目の検証例は順に `[512,400]`、`[384,512]`、`[768,288]`、`[704,360]`、seed は 1351〜1354。PC では各辺を16の倍数（４コマ目なら [704,368] など）にします。まず１枚を開き、成功後に残りを１コマずつ作画。各 `revision` を該当コマに記録し、同じ `work_id` と原稿 `ir` で `assemble_page` を実行します。`warnings` を読み、縮小画像と `page` の A4 原寸を開き、日本語、読み順、顔、文字切れを確認します。チャットには両方を添えます。

## 6. 制作を始める

[制作スキル](skills/4koma-production/SKILL.md) を references ごと Muse のスキル置き場に登録します。自動検出がなければ ZIP 内のファイルを直接読ませます。[操作例](README.md) と [組版仕様](docs/layout.md) を参照してください。

## 初回の見本と制作前の選択

見本の実作画にも [制作前の質問](skills/4koma-production/SKILL.md) を適用します。句点の有無と「参照画像はありますか」、ウォーターマークの有無、付ける場合の既定文または任意文、タイトルをフォントで組むかロゴをデザインするかを確認し、回答を反映してから作画します。未回答なら接続とオフライン検査まで進めて、実作画は回答を待ちます。実作画用は構図の指示を加えた `examples/station.json`、オフライン試験用は `examples/page.json` です。

## 旧版から組版だけ更新する場合
新しいフォルダーで展開検査後、既存の furu-4koma の設定を控え、同じ Python、FURU_WORKS、フォント、モデルと接続先を保持。旧版を残したまま登録の server.py を新版に向け、接続し直して初期化結果 0.0.9 を確認します。制作スキルも新しいものを使います。既存の採用 revision を指定した原稿のコピーで assemble_page だけを実行。設定や作品は上書きせず、うまくいかなければ控えた登録に戻します。
