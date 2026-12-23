# いつまで降るん

「今日で何日連続雨？それは歴代何位？」がひと目でわかる非公式サイト。

- `public/` … サイト本体（Cloudflare Pages の Build output directory は `public`）
- `update.py` … 気象庁のデータから `public/data.json` を作る。おかしな値なら書き込まずに失敗する
- `template.html` と `pages.py` … トップページと街ごとの57ページのひな型と、それを作るプログラム。見た目を変えたら `python3 pages.py`
- `site.json` … 公開先のURL（canonical、共有画像、sitemap に使う）。`index` が false の間は検索結果に出さない
- `public/og/` … SNSで共有されたときの画像（0〜160日とトップ用）
- `state.json` … 観測開始からの確定済み集計
- `.github/workflows/update.yml` … 3時間ごとの自動更新。失敗するとGitHubからメールが届く

「降った日」は、0.5mm未満でも雨や雪が観測された日すべて。欠測の日は連続が切れたものとして数える。

出典：気象庁「過去の気象データ・ダウンロード」「最新の気象データ」を加工して作成
