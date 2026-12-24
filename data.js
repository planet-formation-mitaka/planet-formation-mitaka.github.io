/* =====================================================================
   サイトの内容はすべてこのファイルで管理します（index.html は触らなくてOK）
   All site content lives in this file.

   ■ セミナーを追加・変更する：Googleスプレッドシートを編集（seminars.js と visitors.js は自動生成。直接編集しない）
   ■ メンバーを追加・変更する：members.js を編集（書き方はファイル冒頭）
   ■ 研究成果（論文）を追加・変更する：papers.js を編集（書き方はファイル冒頭）
   ■ 最後に updated の日付を書き換える
   ===================================================================== */

window.SITE = {
updated: "2026-12-22",

/* ---------------- セミナー / Seminars ----------------
   各回の情報は Google スプレッドシートに書きます。ここは種類の説明だけ */
/* セミナーの種類：タブを押すと desc が予定表の上に表示されます（when は任意） */
series: [
  { id:"planet", keys:["planet","Planet seminar","惑星セミナー"], name_ja:"惑星セミナー", name_en:"Planet seminar",
    desc_ja:"科学研究部惑星グループ主催のセミナー", desc_en:"Seminar series hosted by the planet group of the NAOJ Division of Science",
    when_ja:"月曜 13:00〜", when_en:"Mondays 13:00–" }
],

/* ---------------- メンバー / Members ----------------
   メンバー本人の情報は members.js に書きます。
   ここは所属の表示名だけ（members.js の「所属」はここの keys のどれかに一致させる） */
affiliations: [
  { id:"naoj", name_ja:"国立天文台科学研究部", name_en:"NAOJ Division of Science", keys:["科学研究部","NAOJ","国立天文台"] },
  { id:"abc",  name_ja:"アストロバイオロジーセンター", name_en:"Astrobiology Center", keys:["ABC","アストロバイオロジーセンター","Astrobiology Center"] }
],

/* ---------------- リンク・連絡先 / Links & contact ---------------- */
links: [
  { name_ja:"系外惑星・惑星形成研究 in 三鷹", name_en:"Exoplanet & Planet Formation Research in Mitaka", url:"https://exoplanet-mitaka-tokyo.github.io/" },
  { name_ja:"国立天文台 科学研究部", name_en:"NAOJ Division of Science", url:"https://sci.nao.ac.jp/main/" },
  { name_ja:"国立天文台 天文シミュレーションプロジェクト", name_en:"NAOJ Center for Computational Astrophysics", url:"https://www.cfca.nao.ac.jp/" },
  { name_ja:"総合研究大学院大学（総研大） 天文科学コース", name_en:"SOKENDAI Astronomical Science Program", url:"https://guas-astronomy.jp/", url_en:"https://guas-astronomy.jp/eng/" },
  { name_ja:"東京大学 天文学専攻", name_en:"Department of Astronomy, The University of Tokyo", url:"https://www.astron.s.u-tokyo.ac.jp/", url_en:"https://www.astron.s.u-tokyo.ac.jp/en/" },
  { name_ja:"東京大学 地球惑星科学専攻", name_en:"Department of Earth and Planetary Science, The University of Tokyo", url:"https://www.eps.s.u-tokyo.ac.jp/", url_en:"https://www.eps.s.u-tokyo.ac.jp/en/" },
  { name_ja:"国立天文台", name_en:"National Astronomical Observatory of Japan", url:"https://www.nao.ac.jp/" }
],
contact: {
  address_ja:"〒181-8588 東京都三鷹市大沢2-21-1 国立天文台 三鷹キャンパス",
  address_en:"National Astronomical Observatory of Japan, 2-21-1 Osawa, Mitaka, Tokyo 181-8588, Japan"
}
};
