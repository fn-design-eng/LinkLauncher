# LinkLauncher v0.1.0 検証記録

日付: 2026-10-07。Windows x64 / .NET SDK 10.0.204。

## 正式版の変更

- 承認済みdev.4の機能を維持し、Versionを0.1.0、FileVersionを0.1.0.0に更新。
- README、配布用の導入HTML、リリースノートに正式版の導入・更新・スタートアップ登録先の更新方法を記載。
- SDKをglobal.jsonで固定し、配布apphostが10.0.8で既存のMITライセンス表示と一致することを確認。
- GitHub Actionsの成果物をZIPとSHA-256ファイルだけに絞り、保存期間を14日間に設定。
- ユーザーlibrary.jsonとバックアップをGitの除外対象に追加。dev.1〜dev.4の成果物・タグは保持。

## 実施した確認

- 既存チェックをそれぞれ1回実行。CoreChecks 7/7、MouseChecks 7/7、StartupChecks 4/4、ThemeChecks 3項目、計21項目PASS。
- StartupChecksは専用の `HKCU\Software\LinkLauncher.Tests\<guid>` キーだけを使用し、終了時にそのキーを削除。実際のWindows Runキーは変更していない。
- 追加NuGetパッケージ、実行時の診断ログ、常時のファイル走査・ネットワーク通信、trackedファイルへのユーザーデータ混入がないことをソースと配布設定で点検。
- `scripts/Publish.ps1` でRelease / win-x64 / framework-dependent publish成功。警告・エラーなし。
- 配布EXEを隔離データで起動し、Computer Useで主画面の `v0.1.0`、暗色表示、検索欄の入力カーソル、設定画面の版表示と保存ボタンを確認。スタートアップのチェック・保存操作はしていない。
- 検証時は隔離データのみ「他の画面をクリックしたら閉じる」を無効化。通常データは変更していない。検証プロセス終了後、正式版EXEを通常データの `--background` で起動。
- dev.1〜dev.4のZIPハッシュが各チェックサムファイルと従来の値に一致することを確認。

実際のサインアウト・再サインイン、他アプリに対する実マウス操作、複数の表示倍率での確認は今回行っていない。マウス操作の確認は状態遷移の自動チェックであり、すべてのアプリとの無干渉を保証するものではない。

## 配布物

- ソース: タグ `v0.1.0`、コミット `v0.1.0`。
- Release / win-x64 / framework-dependent publish成功。FileVersion `0.1.0.0`、ProductVersion `0.1.0`。
- ZIP: `LinkLauncher-v0.1.0-win-x64.zip`、154,547 bytes。展開後339,846 bytes。
- SHA-256: `6e282144730521b67ffd721cfb75953dbb2860a15cb75eb4e8f3497c68c3b73e`。`.zip.sha256`と一致。
- 全9ファイルをZIP直下に収録。ZIPのCRC、配布フォルダーとの全ファイル一致、ライセンス文書を確認。
- .NET 10 Core/Desktopの共有フレームワークを使用。ランタイム、PDB、ログ、ユーザーデータを含めない。
- 配布内容と実行基盤の構成を検査した。この配布確認ではEXEの起動・実マウス入力試験は行っていない。

## 公開ファイル

[リリースページ](https://github.com/fn-design-eng/LinkLauncher/releases/tag/v0.1.0)でZIPとSHA-256ファイルを配布する。
