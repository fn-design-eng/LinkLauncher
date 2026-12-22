# LinkLauncher v0.1.1 検証記録

日付: 2026-10-08。Windows x64 / .NET SDK 10.0.204。

## 正式版の変更

- ユーザーが確定したdev.6の機能を維持し、Versionを0.1.1、FileVersionを0.1.1.0へ更新。
- `scripts/Publish.ps1` のステージ内に `LinkLauncher/` を作成してpublish・説明・ライセンスをまとめ、ステージ全体を圧縮する。ZIP名は従来のバージョン付き形式を維持する。
- READMEと導入HTMLの解凍・起動・更新案内を `LinkLauncher/LinkLauncher.exe` に合わせる。同名成果物の上書き禁止と固有ステージの安全な後始末を維持する。
- 完成済みdev.1〜dev.6と正式版v0.1.0を保持する。

## 確認範囲

本作業は配布構成・版表示・説明だけの変更のため、機能チェックやComputer Useを繰り返さず、最終publishとZIPの展開・内容・ハッシュを確認する。

機能面ではdev.5のCoreChecks 7、MouseChecks 7、OrderChecks 5、dev.6のMouseChecks 7、ActivationCompletionChecks 4、EditorDropChecks 4が通過している。dev.6のユーザー確認を本正式版の受入として扱う。

実マウス入力・全アプリ・複数DPI環境の網羅確認は行っていない。dev.6のフォーム内ドロップ確認は画面を表示しないWPFイベントの検証で、実際のエクスプローラーからのドラッグ操作とは区別する。詳細は[dev.6検証記録](VERIFICATION-dev.6.md)を参照。

## 配布物

- ソース: タグ `v0.1.1`、コミット `v0.1.1`。
- Release / win-x64 / framework-dependent publish成功。FileVersion `0.1.1.0`、ProductVersion `0.1.1`。
- ZIP: `LinkLauncher-v0.1.1-win-x64.zip`、165,946 bytes。展開後369,118 bytes。
- SHA-256: `8cc40bde02b06af8de8557ca0dcc5945a071aa544cdccef51482af2949b5494a`。`.zip.sha256`と一致。
- 全9ファイルを`LinkLauncher/` 配下に収録。ZIPのCRC、配布フォルダーとの全ファイル一致、ライセンス文書を確認。
- .NET 10 Core/Desktopの共有フレームワークを使用。ランタイム、PDB、ログ、ユーザーデータを含めない。
- 配布内容と実行基盤の構成を検査した。この配布確認ではEXEの起動・実マウス入力試験は行っていない。

## 公開ファイル

[リリースページ](https://github.com/fn-design-eng/LinkLauncher/releases/tag/v0.1.1)でZIPとSHA-256ファイルを配布する。
