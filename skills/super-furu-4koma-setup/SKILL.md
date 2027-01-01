---
name: super-furu-4koma-setup
description: Super FURU AI 4-koma System for Muse を自分の仮想環境に導入し、Anima と接続して実生成まで検証する手順
---

# Super FURU AI 4-koma System for Muse セットアップ

このスキルは、Super FURU AI 4-koma System for Muse を Muse の仮想環境へ導入するための手順書である。
利用者から「4コマシステムをセットアップして」と頼まれたら、以下を順に実行する。


## 前提チェックと実行

1. [セットアップ指示書](../../SETUP.md) の第1節で Linux VM と導入済みの Anima を確認する。作画 API キーは不要。未導入時だけ、取得先とハッシュを照合して導入する。
2. 第2節で Python 3.12、Node.js 22、MCP SDK 1.30.0、Pillow、日本語フォントをそろえる。
3. 第3〜4節で `.venv/bin/python configure.py` を実行する。既存の設定を保持し、生成したサーバー定義だけを Muse へ登録する。個人のパスを含む設定を共有しない。
4. 第5節の原稿検証、隔離テスト、見本の実作画と組版を行う。失敗した場合はそこで止めて理由を伝え、直した後は同じ工程から再検証する。
5. [制作スキル](../4koma-production/SKILL.md) を参照資料ごと登録する。初回はチャットから利用できることと、返した PNG を確認する。

## 運用上の注意


- 生成は1プロセスずつ直列に実行する（メモリ制約）。システム側にも直列ロックがある
- 作画プロンプトに内部ラベル（rect=、P1、CAST COUNT など）を混ぜない。検証で弾かれる
- キャラクター LoRA は sd-scripts 形式のままでは使えない。変換してから `~/anima/loras/` に置き、anima.local.json の loras に登録名で載せる
- SnapRef は1コマに登場人物1人だけのときに使える

## 初回の見本と制作前の選択

先行版との区別には、generate_panel に reference_id 引数があるか確認してください。PC の画像参照にはモデル一覧の ready と reference がともに true の Qwen が必要です。

見本の実作画にも [制作前の質問](../../skills/4koma-production/SKILL.md) を適用します。句点の有無と「参照画像はありますか」、ウォーターマークの有無、付ける場合の既定文または任意文、タイトルをフォントで組むかロゴをデザインするかを確認し、回答を反映してから作画します。未回答なら接続とオフライン検査まで進めて、実作画は回答を待ちます。実作画用は構図の指示を加えた `examples/station.json`、オフライン試験用は `examples/page.json` です。

既定の Anima に PC 設定は不要。ComfyUI 指定時だけ [接続方法](../../COMFYUI.md) を使い、3つ目のツール list_comfy_models とモデルの準備状況を確認する。接続と実生成を分けて伝える。

## PC での準備を頼まれたとき

Muse だけならこの操作は不要です。PC にアクセスできない場合は、本人の PC 側の AI に [AI-REQUESTS.txt](../../AI-REQUESTS.txt) の Windows 用依頼文を渡します。PC ではまず PC-Start.cmd --check。既存環境は 1 で再利用し、未導入で入門セットの条件を満たす場合だけ 2 を案内します。取得とライセンス、ログイン、端末と接続先の確認は本人に委ねます。接続ファイルと端末情報は公開しません。接続と作画の成功は別々に報告します。
