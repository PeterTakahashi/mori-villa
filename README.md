# MORI — A Villa in the Forest

北軽井沢の森に浮かぶ一棟の別荘を、着工前に売るための 3D プレゼンテーション。
NOT A HOTEL のビジネスモデル（建てる前に CG で売る）を成立させることを狙った実装です。

## 映像

https://github.com/PeterTakahashi/mori-villa/raw/main/shots/mori_compact.mp4

15秒 / 1920×1080 / 24fps。Cyclesパストレーシング360フレームに、レンズ処理（ブルーム・色収差・周辺減光・粒状感）と森のアンビエンスを乗せたもの。

| | |
|---|---|
| ![](shots/stills/road.jpg) | ![](shots/stills/arrival.jpg) |
| ![](shots/stills/float.jpg) | ![](shots/stills/pool.jpg) |
| ![](shots/stills/living.jpg) | ![](shots/stills/night.jpg) |

同じ建築を **2 つの経路**で出力します。

| | 用途 | 品質 | 実装 |
|---|---|---|---|
| **Web（three.js）** | ブラウザで触れる販売ページ | リアルタイム・ラスタライズ | `src/` |
| **Blender / Cycles** | 写実的な静止画とプロパティ動画 | オフライン・パストレーシング | `blender/` |

寸法は片方に集約されています（`src/world/dims.ts` ↔ `blender/mori/dims.py`）。
地形ノイズも同一アルゴリズムの移植なので、両者は完全に同じ土地に建っています。

```bash
# インタラクティブ版
npm install && npm run dev          # http://localhost:5173

# 写実版（静止画・動画）— blender/README.md に詳細
/Applications/Blender.app/Contents/MacOS/Blender -b -P blender/animate.py -- --out frames
scripts/make_video.sh frames shots/mori.mp4 24
```

## 技術スタック

| | 採用 | 理由 |
|---|---|---|
| レンダラ | **three.js r185**（vanilla） | 建築 1 棟の静的シーン。React の再レンダリング層は不要 |
| ビルド | **Vite 8 + TypeScript** | 寸法を型付きの定数で持てる＝設計変更が一瞬 |
| モデリング | **手続き生成（コード）** | Blender の手作業と違い、`dims.ts` の数値を変えるだけで棟全体が追従する |
| ライティング | Sky シェーダ + PMREM による IBL + 平行光 + 半球光 | 時間帯を 1 パラメータで切り替えるため |
| ポスト処理 | UnrealBloom → OutputPass → SMAA | 細い鉄骨だらけなのでエッジ処理が要る |

Blender を使わなかったのは、(1) この環境に未インストール、(2) GUI 操作は反復が遅い、
(3) 成果物がそのまま販売サイトに載る形（Web）である方が目的に合う、の 3 点です。

## 建築

実在の NOT A HOTEL の設計言語を参照しています。

- **KITAKARUIZAWA MASU**（Wonderwall / 片山正通）— 鉄板を溶接した極細柱、2 階の 360° デッキ、森の上に浮かぶ軽やかな箱
- **NASU CAVE**（SUPPOSE DESIGN OFFICE）— コールテン鋼、パノラマガラス、9m インフィニティプール、ガラスサウナ

寸法はすべて `src/world/dims.ts` にメートルで集約。原点はガラスボリュームの中心、+Z が谷側（プール側）。

```
床スラブ        23.2 × 14.8 m、地面から 3.6 m 浮上
ガラスボリューム 16.0 × 8.8 m（延床 147 m²）
屋根            24.8 × 16.4 m の片持ち、軒の出 3.2 m
支持柱          160 mm 角の溶接鉄骨 × 10 本 ＋ コンクリートコア 1
インフィニティプール 9.0 × 3.0 m、水面 3.63 m、basin はスラブ下に吊る
ガラスサウナ    2.6 × 2.6 m、西デッキに独立
```

## 構成

```
src/
  core/
    dims 以外の土台
    noise.ts       決定論的な value noise / fbm / seeded PRNG（Math.random は不使用）
    materials.ts   マテリアルライブラリ。テクスチャは canvas で手続き生成、外部アセット 0
    build.ts       box / span / cyl — 建築を min-max 座標で書くためのヘルパ
  world/
    dims.ts        全寸法
    environment.ts 時間帯システム（太陽・空・IBL・霧・星・地霧）
    terrain.ts     地形（fbm 変位）、岩・低木・倒木、飛石のアプローチ
    forest.ts      針葉樹 560 本 + 広葉樹 300 本、InstancedMesh ＋ 頂点シェーダで風
    villa.ts       建築本体
    pool.ts        Reflector ベースの水面（リップル＋ハイライト圧縮）
    interior.ts    家具・什器・照明
  ui/
    tour.ts        視点プリセットとカメラ演出、OrbitControls
    overlay.ts     物件カード / 時間帯切替 / 視点ナビ
```

外部アセットは **ゼロ**。テクスチャも地形も森も、すべてコードから決定論的に生成されます。

## ハマりどころ（実測したもの）

- **Sky シェーダの PMREM は「明るすぎる」** — 単位スケールの IBL の 10 倍以上。
  `envIntensity` は 0.07〜0.16 の範囲で使い、反射させたいマテリアル側で
  `envMapIntensity` を 3〜7 に上げて調整している。ここを 1.0 にすると全体がベージュに飛ぶ。
- **プール水面が太陽を鏡面反射すると bloom が爆発する** — 水面シェーダで 1.0 超を
  対数圧縮している（`pool.ts`）。
- **バックグラウンドタブでは `requestAnimationFrame` が完全に停止する** — 生成処理の
  yield は MessageChannel で行っている（rAF だとタブが裏にある間ビルドが永久に止まる）。
- ACES トーンマップは高輝度域で彩度を落とすので、露出ではなく **光源強度**で合わせる。

## スクリーンショット

```bash
node scripts/shot.mjs            # shots/ に 8 枚
```

ヘッドレス Chrome（SwiftShader）は float レンダーターゲットと IBL を正しく扱えないため、
このスクリプトは `?post=off` で起動し、絵は本番と一致しません。構図確認用です。
最終的な見た目の確認は実 GPU のブラウザで行ってください。


## アセットについて

このリポジトリに3Dアセット・HDRI・テクスチャ・音源は含まれていません。Envatoのモデルはサブスクリプション契約に基づくもので再配布できないためです。出典とライセンスは [`ATTRIBUTION.md`](ATTRIBUTION.md) に、取得手順は [`CLAUDE.md`](CLAUDE.md) にあります。CC0のHDRIとテクスチャは `python3 scripts/fetch_polyhaven.py` で自動取得できます。

## ライセンス

コードは MIT。生成物に使われている第三者アセットはそれぞれの条件に従います（Sketchfabの2モデルは CC-BY-4.0 でクレジット必須 — `ATTRIBUTION.md` 参照）。
