# 惑星形成研究 in 三鷹

[系外惑星・惑星形成研究 in 三鷹](https://github.com/exoplanet-mitaka-tokyo/exoplanet-mitaka-tokyo.github.io) のコードを、管理者の了解を得て改変したものです。

## どこを編集するか

| 内容 | 編集する場所 |
|---|---|
| セミナー、ビジター | **Google スプレッドシート**（`seminars.js` と `visitors.js` は自動生成。直接編集しない）。`publish` が yes の回だけが出る |
| 2026年までのセミナー | `seminars-past.js`（固定） |
| 研究者 | `members.js`（去った人の英語名は `former-members.js` へ） |
| 論文 | `papers.js`（別人の論文は消し、IDを `tools/papers-exclude.txt` へ） |
| リンク、住所、最終更新日 | `data.js` |

## 公開時の設定

1. 公開CSVのURLを `.github/workflows/update-sheet.yml` に書く（このURLは公開されるので、公開してよいタブのものだけ）
   - `SEMINARS_CSV_URL`: **`public` タブ**のCSV（設定済み。`seminars` タブは Zoom 情報や内部メモを含むので公開しない）
   - `VISITORS_CSV_URL`: `visitors` タブのCSV（設定済み。このタブに書いたことはすべて公開される）
2. Actions の **Update seminars and visitors** を手動で実行して確認する。以後は6時間ごとに動く
3. **Update papers** は毎日14:43（日本時間）ごろに動く。出版後の雑誌名に書き換えるには、Secrets に `ADS_API_TOKEN` を登録する
4. 正式公開のとき: 3つのHTMLの `TEST-VERSION` の部分と `<title>` の `[テスト版]` を消し、`robots.txt` を消す

表に誤り（読めない日付、Zoom のURLなど）があると更新は止まり、直前の内容が残る。原因は Actions の実行記録に出る。

## ビジター欄（一時的に非表示）

いまはビジター欄を表示せず、`visitors` タブも読み込んでいない。戻すときは `VISITORS-HIDDEN` を検索し、
3つのHTMLのメニューのコメントを外し、`index.html` の `hidden` を消し、`update-sheet.yml` に `"$VISITORS_CSV_URL"` を足す。
