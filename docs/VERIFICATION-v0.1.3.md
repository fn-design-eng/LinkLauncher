# v0.1.3 検証記録

日付: 2026-10-13。完成済みv0.1.3-dev.12の機能コードを維持し、Versionを0.1.3、FileVersionを0.1.3.0へ更新しました。README、起動案内、正式版リリースノートを整備し、旧版の成果物・ユーザーデータを保持します。

## 引き継ぐ検証と範囲

- [dev.10](VERIFICATION-dev.10.md)のアイコン取得・キャッシュ・UIの確認。
- [dev.11](VERIFICATION-dev.11.md)のReviewChecks 5/5、CoreChecks 7/7、日本語パスでのnative build。保存失敗・正常バックアップ保持・再起動復旧、カテゴリ参照、編集入力保持、リンク先正規化を確認しています。
- [dev.12](VERIFICATION-dev.12.md)のNativeHandshakeChecks 13/13、BridgeStateChecks 13/13、ActivationChecks 4/4、警告0・エラー0のbuild。前述のチェックは開発版での結果で、正式版の版番号変更後に再実行したものではありません。
- 指定されたgpt-6-astra / highによる全体レビューと修正差分の静的再確認。入力差分の追加指摘は修正し、最終再確認で新たな確定指摘なしとの結果です。未知の不具合がない保証ではありません。

今回の正式化で機能コードは変更していません。既存の試験を繰り返さず、正式版publishと配布内容・ライセンス・ハッシュ・公開ダウンロードを確認します。入力生成、カーソル移動、設定保存、スタートアップ先変更、Computer Useは行いません。

入力タイムアウトの試験は、自身の不可視HWND_MESSAGEへの独自WM_APP通知と処理カウンターを使います。実入力・実GUIの前面表示・元メニュー取消しの合格とは分けます。通常の右DOWNの通知遅延、右ドラッグの開始、解放時のメニュー表示について、新たな実機合格を主張しません。スタートボタンでまれに元メニューが残る既知の制約を引き継ぎます。詳細な旧版の手動確認は[正式版v0.1.2](VERIFICATION-v0.1.2.md)に保持します。

## 配布物

- ソース: タグ `v0.1.3`、コミット `v0.1.3`。
- Release / win-x64 / framework-dependent publish成功。FileVersion `0.1.3.0`、ProductVersion `0.1.3`。
- ZIP: `LinkLauncher-v0.1.3-win-x64.zip`、194,470 bytes。展開後418,109 bytes。
- SHA-256: `66c5d5a17ae3f8e7e58fc2ec2ebbeb64ae2fc8ed8cb2c41d94488c2146f3806c`。`.zip.sha256`と一致。
- 全10ファイルを`LinkLauncher/` 配下に収録。ZIPのCRC、配布フォルダーとの全ファイル一致、ライセンス文書を確認。
- .NET 10 Core/Desktopの共有フレームワークを使用。ランタイム、PDB、ログ、ユーザーデータを含めない。
- 配布内容と実行基盤の構成を検査した。この配布確認ではEXEの起動・実マウス入力試験は行っていない。

## 公開ファイル

[リリースページ](https://github.com/fn-design-eng/LinkLauncher/releases/tag/v0.1.3)でZIPとSHA-256ファイルを配布する。
