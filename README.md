# blog

技術備忘録ブログの原本（Markdown）置き場。Qiita / Zenn / note への投稿の元データ。

## 投稿フロー

- `articles/<slug>.md`（Zenn形式の front matter 付き）が原本。`published: true` で公開。
- 画像は `images/` 直下に置き、本文では `/images/<ファイル名>` で参照する。
- Zenn: GitHub連携で push と同時に自動で新規投稿・更新される。
- Qiita: GitHub Actions（Sync articles to Qiita）が push 時に自動で新規投稿・更新する。記事と Qiita item の対応は `sync/qiita.json` に記録される。Qiita のタグは qiita.json の `tags` が優先、無ければ topics から変換。
- note: 公式の自動投稿手段がないため、手動（ブラウザ）で転載する。
