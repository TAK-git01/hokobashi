# 豊公橋 ⇄ 名古屋駅 市バス案内（GitHub Pages＋自動更新版）

このフォルダを GitHub リポジトリにそのまま置くと、**スマホから1タップで開けるバス案内アプリ**と、**毎朝4:30（日本時間）に名古屋市交通局の公式時刻表を取得する自動更新**が動きます。

## 同梱ファイル
- `index.html`：スマホ向けバス案内アプリ本体（公式接近情報ページへのワンタップ導線付き）
- `scripts/update_timetable.py`：名古屋市交通局の公式時刻表を取得して `data/timetable.json` を作るスクリプト
- `.github/workflows/update-timetable.yml`：毎朝4:30 JSTに自動実行するGitHub Actions設定

## セットアップ手順
1. GitHubで新しい **Public** リポジトリを作成します。
2. このフォルダの中身（`index.html`, `scripts/`, `.github/`）をそのままアップロードします。
   - ※ `.github` フォルダは隠しフォルダ扱いになる場合があるため、GitHub Desktop や通常のファイルアップロード時に含まれているか確認してください。
3. リポジトリの **Settings → Pages** で、`main` / `/ (root)` を選んで **Save** します。
4. リポジトリの **Actions** タブを開き、「Update Nagoya City Bus Timetable」を有効にして **Run workflow** を1回押すと、初回の `data/timetable.json` が生成されます。
5. 発行された GitHub Pages のURLをスマホで開き、「**ホーム画面に追加**」します。

## 接近情報（リアルタイム位置）について
名古屋市交通局公式サイトのセキュリティ制限（CORS）により、GitHub Pages上のアプリ画面内へ直接リアルタイム位置データを埋め込むことはできません。そのため、アプリ内の「**市バス接近情報（公式）**」ボタンから現在の方向（豊公橋／名古屋駅）に合わせた公式ページをワンタップで開く設計にしています。
