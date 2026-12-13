# Three.js-HTMLCode

Three.jsでマニュアル動画（3Dアニメーション）を作るためのリポジトリです。

## 構成

- `index.html`：最新のマニュアル動画（ブラウザで開いて再生）
- `input/`：入力（求人文章・台本テキストなど）
- `output/`：完成したThree.js HTML動画
- `docs/`：作り方・ワークフロー

## 使い方

1. `input/` に台本や求人文章を置く
2. 台本をもとにThree.jsのHTML動画を作成する
3. 完成品を `output/` に保存し、`index.html` にも反映する

Three.jsはCDNから読み込むため、再生にはインターネット接続が必要です。

## 収録作品

- `output/osaka-castle-hall-manual.html`：大阪城ホール ライブ搬入作業マニュアル（全19シーン、ナレーション字幕・音声読み上げ付き）
- `output/furniture-carry-manual.html`：什器搬入出スタッフ 仕事の流れ（全7シーン）

## フォルダー単位の処理

- `input/<作品>/scene01.md`〜`scene19.md`：シーンごとに分けた台本（1ファイル1シーン）
- `output/<作品>/scene01.html`〜：シーンごとに処理したHTML（1ファイル1シーン）
- `output/<作品>/index.html`：全シーンを順に繋ぐ一覧ページ
- 処理は `python tools/build_scenes.py <作品名>` で、1ファイルずつ出力します

## 方針

各シーンHTMLは共通化せず1ファイル完結で作ります。まとめて生成すると
AIの出力コード量に制限がかかりクオリティが下がるため、シーンごとに
分割して、そのシーン専用の演出をたっぷり書く方針です。
詳細は `docs/workflow.md` を参照してください。
