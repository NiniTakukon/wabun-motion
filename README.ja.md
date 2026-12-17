# wabun-motion

[简体中文](README.md) · [English](README.en.md) · **日本語**

**文字の一画一画を、独立して動かす。** Wabun Motion は、日本語歌詞の MV や PV、タイトル映像を制作するための Agent Skill です。歌詞とビートの対応付け、絵コンテ、字形の画ごとの分解、ベクター輪郭の生成、接合部の確認を経て、デスクトップ版 Adobe After Effects で編集できるシェイプレイヤーを作成する JSX スクリプトを出力します。

[3.1.3 プレビュー版をダウンロード](https://github.com/NiniTakukon/wabun-motion/releases/download/v3.1.3-preview/wabun-motion-3.1.3-universal-licensed.zip) · [デモを見る](https://github.com/NiniTakukon/wabun-motion/releases/download/v3.1.2-preview/wabun-motion-demo.mp4) · [図解資料を見る（中国語 PDF）](https://github.com/NiniTakukon/wabun-motion/releases/download/v3.1.2-preview/wabun-motion-overview.pdf)

![独立した左右の払いが画面上で交差するデモ](docs/images/stroke-cross.jpg)

デモには AI で生成した効果音を使用しています。PDF では設計や作例を紹介していますが、バージョン表記とインストール先は旧版のものです。導入には 3.1.3 の ZIP に同梱された README を参照してください。対応するソースコード一式もこの ZIP に含まれています。GitHub が自動生成する「Source code」アーカイブはインストール用ではありません。

## できること

- **矩形に切り分けるのではなく、画単位で動かす。** 同梱の AnimCJK 日本語データには、空白 1 件を含む 7,555 件の字形が収録されています。各画が独立した輪郭を持つため、交差、分離、伸縮させたあと、一つの文字に組み直せます。
- **先に拍を決め、次に字形を整える。** 登場時のアクセント、読ませるための静止区間、退場にそれぞれ時間を割り当てます。KAGE による明朝体とゴシック体の生成に加え、丸みのある字形、斜めに切った形、ピクセル風、二重輪郭の中抜き表現にも対応します。
- **元のフォントの見た目をできるだけ保つ。** ローカルフォントは連結した塗り領域ごとに自動分割できます。交差部分を独立した画に戻すには、対象フォントと文字に対応したマッピングが必要です。一つの連結領域が一画とは限りません。
- **After Effects に入る前にプレビューで確認する。** Skia によるローカルプレビュー、形状チェックレポート、`Build.jsx` を生成します。レポートや塗りの比較は意図しない接触、範囲外へのはみ出し、塗りの欠けを見つける手掛かりになりますが、完成映像の目視確認に代わるものではありません。

**一曲の中での書体選び。** 歌詞の本文は筆致をそろえ、行ごとに字間や配置、動きの間合いを変えます。歌い手の区別やルビの読みやすさ、場面の転換に合わせて、別の書体も使えます。書体数に上限は設けていません。[使い分けの例](skills/wabun-motion/README.ja.md)も参照してください。

**エージェントへの依頼時に、書体と変形の度合いを先に伝えてください。** 書体を指定しない場合、内蔵の画データが最も充実している**楷書**（AnimCJK）が既定で選ばれやすくなります。制作を始める前に、使いたい**書体やフォント**（オフラインの明朝体・ゴシック体・楷書、または手元のローカルフォントなど）と、**変形の度合い・演出の方向性**（控えめな一画ずつの登場や部分的な横画伸長・偏旁分離か、大胆な分解・斜めカット・ピクセル・二重輪郭などの強い表現か）を明示するのがおすすめです。

## デモの作例 4 点

| 作例 | 見どころ |
| --- | --- |
| **画の交差と再構成** | 「文」の左右の払いを交差させたあと、各画をばらし、「和文」に組み直します。上の画像を参照してください。 |
| **極細明朝の横画を伸ばす** | ![極細明朝の長い横画が両側から中央に向かって伸びる](docs/images/stretch-mincho.jpg) 横画だけを伸ばし、うろこや縦画まで文字全体と一緒に引き伸ばさないようにしています。 |
| **同じ文字を四つのスタイルで** | ![同じ字形を四つのスタイルで見比べる](docs/images/four-faces.jpg) 斜めカット、丸み、ピクセル風、二重輪郭の中抜き。同じ文字とタイミングを使いながら、輪郭とリズムの印象を変えています。 |
| **ローカルフォントから画を復元** | ![「真実」の一部の画を赤色で示した例](docs/images/font-reconstruction.jpg) Kaisei Decol の「真実」では、ノードの対応関係を定義して、6 個の連結領域から 18 画を復元しています。この作例は文字ごとに検証したもので、任意のフォントの画を自動で抽出できるわけではありません。 |

## クイックスタート

skills CLI で対話形式のインストールを開始し、使用するエージェントを選択します。Python や Node.js の依存関係、および After Effects は別途用意してください。

```sh
npx skills add NiniTakukon/wabun-motion --skill wabun-motion
```

3.1.2 プレビュー版を固定して使う場合、オフラインで導入する場合、または下記のサンプルを試す場合は、上記の Release ZIP を使用してください。

1. プレビュー版の ZIP をダウンロードして展開します。同梱のインストーラーを実行するか、`wabun-motion/` を利用するエージェントの Skill ディレクトリにコピーします。Codex では `~/.agents/skills/` またはプロジェクト内の `.agents/skills/` を使用します。
2. 字形の検索には Python 3.10 以上が必要です。プレビュー機能を使うには NumPy、fontTools、skia-python、Shapely 2 以上など、KAGE を使うには Node.js 18 以上を用意してください。依存関係をインストールしたあとは、同梱の字形データとエンジンをオフラインで使用できます。
3. 展開先のルートディレクトリでデータを検証し、同梱のサンプルを実行します。

```sh
python -B wabun-motion/scripts/doctor.py --mode lookup
python -B wabun-motion/scripts/animcjk.py --verify
python -B wabun-motion/scripts/letter.py wabun-motion/references/moonlight.json ./moon-preview
```

Windows と Linux で動作確認済みです。macOS は未検証です。After Effects がなくてもプレビューやチェックレポートを生成できますが、`Build.jsx` の生成だけでは After Effects 上での読み込みやレンダリングを確認したことにはなりません。

## ライセンス

オリジナルのコード、Skill の指示文、テンプレート、ドキュメントには [GPL-3.0-only](LICENSE) が適用されます。外部の字形データ、エンジン、フォントには、それぞれのライセンスが適用されます。詳しくは [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) を参照してください。紹介 PDF、作例画像、デモ動画は本プロジェクトの GPL の対象外です。
