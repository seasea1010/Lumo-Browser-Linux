# Lumo Linux — Thorium式 Chromium フォーク（Linux 版）

Chromium 本体をソースからビルドする、Thorium 式のブラウザ「Lumo」の Linux 版です。
Windows 版（[Lumo-Browser](https://github.com/seasea1010/Lumo-Browser)）と土台・機能を共有し、
Linux 向けのビルドと配布（.deb）をこのリポジトリで担います。

ベースは Chromium 156.0.8078.80（Thorium のピン留めコミットに追従）です。

> このブラウザは AI によって作成されました。

## 状態

- Linux 版は開発の初期段階です（リポ骨格とパッチ取り込み基盤まで。初回ビルドはこれから）。
- 対象ディストリビューションは最新の Linux Mint です。ビルドは互換のため
  ubuntu-24.04（glibc 2.39 下限）で行います。
- 成果物は `.deb` パッケージ（`lumo_<version>_amd64.deb`）で、GitHub Actions の
  Artifact として受け取ります。
- Windows 版との違い：起動時パスワードロックは Linux 版には入れていません。
  それ以外の主要機能（Google Sync、Lumo Monitor、Lumo Labs、日本語化、
  lumo:// スキーム、標準搭載の拡張機能、chrome://tools、新規タブのカスタマイズ、
  サイドバー、Firefox アドオン対応など）は Windows 版と共通です。

## 特徴（Windows 版と共通）

- **Google Sync**：オーナー自身の Google API キーで、サインインと同期が使えます。
- **Lumo Monitor**：設定内の専用ページで、バージョン・プロファイル保存先・稼働時間・Sync 状態などを確認できます。
- **Lumo Labs（試験運用機能）**：Lumo 独自の実験機能をまとめたパネルです。
- **日本語化**：chrome://flags の項目説明を日本語化し、DevTools の既定言語も日本語にしています。
- **lumo:// スキーム**：内部ページは chrome:// に加えて lumo:// でも開けます。
- **標準搭載の拡張機能**：uBlock Origin、uBO Scope、Chrome Info Viewer を新規プロファイルに自動で入れます。
- **chrome://tools**：ブラウザ内で使えるツール集のページです。
- ウィンドウ右下に「このブラウザーは試験的な開発段階です」と常時表示されます。
- ユーザーデータは `~/.config/Lumo_Browser/User Data` を目標に保存し、Thorium や Chrome とは混ざりません（実効値は初回ビルドで確認します）。

## ビルドの仕組み

- x86-64（AVX2 版のみ）、対象は Linux Mint（最新版）。ビルドは GitHub Actions（ubuntu-24.04）で行います。
- Chromium のフルビルドは GitHub Actions の 1 ジョブ上限（6時間）とランナーの
  ディスク容量を超えるため、Windows 版と同じく連続ジョブに分け、各ジョブが
  ビルド途中の状態をチェックポイントとして Artifact に保存し、次のジョブが続きから再開します。
  全部終わったら最後に Package ジョブが `.deb` を生成します。
- チェックポイントには秘密情報を含めません（API キー等は zip から除外し、作成後に混入検査をします。再開時に Secrets から再注入します）。
- 詳しくは [.github/workflows/build-linux.yml](.github/workflows/build-linux.yml) と `scripts/ci/stage_linux.py` を見てください。

## パッチの管理（Windows 版との同期）

- パッチの正本は Windows 版リポジトリ（Lumo-Browser）にあります。
  このリポジトリの `scripts/ci/lumo_patches/` は取り込みコピーで、
  `SYNC.json` に出所コミットとハッシュを記録しています。
- 取り込みは `scripts/ci/sync_patches.py` で行います。Linux 側で独自に
  書き換えられたコピーを検出したら、取り込みは中止されます（drift ガード）。
- Linux 専用の移植パッチ（フォント列挙など4件）はこのリポジトリにだけ置きます。
  Windows 専用のパッチ（インストーラ周りなど）は取り込みません。

## Google Sync について

- Sync を使うには、**オーナー自身の Google API キー**が必要です。
- キーはリポジトリには絶対に入れません。GitHub の Secrets（`GOOGLE_API_KEY` /
  `GOOGLE_DEFAULT_CLIENT_ID` / `GOOGLE_DEFAULT_CLIENT_SECRET`）に入れ、
  ビルド時にだけ注入します。`args.gn.linux.example` の該当欄は空欄のままです。

## ライセンス

Lumo 自身はプロプライエタリ（All Rights Reserved）です。使用・複製・
再配布は禁止です。詳しくは `LICENSE.md` を見てください。

このリポジトリはビルドのためだけに一時的に公開しています。ビルドが
安定したら非公開に切り替える予定です。公開期間中も、Lumo を使う許可を
与えるものではありません。

ただし土台の Thorium・Chromium は BSD-3-Clause のままで、その部分の
ライセンスは変わりません。

## リポジトリの構成

| ファイル | 内容 |
|---|---|
| `README.md` | このファイル |
| `LICENSE.md` | ライセンス（Lumo 独自部分は All Rights Reserved） |
| `args.gn.linux.example` | Linux x64 Release 用 GN 引数のひな形（API キーは空欄） |
| `.github/workflows/` | ビルド用ワークフロー（呼び出し元とステージ実行） |
| `scripts/ci/stage_linux.py` | 1 ジョブ分のビルドを実行するスクリプト |
| `scripts/ci/sync_patches.py` | Windows 版からのパッチ・資産取り込みスクリプト |
| `scripts/ci/lumo_patches/` | Lumo 独自パッチ集（取り込みコピー＋Linux 専用移植＋SYNC.json） |
| `scripts/ci/lumo_branding/` | Lumo のブランド素材（アイコン等、取り込みコピー） |
| `scripts/ci/lumo_extensions/` | 標準搭載する拡張機能の同梱物（取り込みコピー） |
| `scripts/ci/lumo_flag_translations.json` | chrome://flags の日本語対応表（取り込みコピー） |
| `scripts/ci/packaging/` | .deb 用資産（control ひな形、lumo.desktop、postinst、prerm） |

Chromium のソースコード（35〜40GB）はリポジトリには含めません。
Actions の中で取得します。

## 参考にしたもの

- Thorium（Alex313031/thorium）— ビルド手順・GN 引数・パッチ構成。現行版は Thorium 156.0.8078.80（Chromium 156）。
- Helium-windows（imputnet/helium-windows）— 反復ビルドワークフローと Artifact による再開の仕組み。
