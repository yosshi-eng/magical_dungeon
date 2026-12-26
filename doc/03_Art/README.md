# アートバイブル (Art / Visuals)
ここには、キャラクターのデザインガイドライン、UIの画面モックアップ、マップのカラーパレットなど、「ゲームの見た目」に関する資料や仕様を格納します。

## 2026年12月26日の作業記録

剣の回転斬りは元のリングの透明度を維持し、鋼色から白銀までの6色で描画します。外径・中央の穴・表示サイズ（280×280）・表示時間（0.3秒）は従来どおりです。30階ボスは紫色、バリアは半径36pxの水色の二重リング、反射弾は青緑色です。

## 2026年11月28日の作業記録

ボス撃破時に約0.9秒の点滅と約0.65秒の爆発を追加しました。演出中もダメージ数字やプレイヤーの攻撃モーションが進みます。20階の本体と分身は、共通の64×64ピクセルの仮表示を使います。

## 2026年11月21日の作業記録

| 素材 | 原寸 | ゲーム用 |
|---|---|---|
| 手前の剣振り | [原寸](../../art/sprites/protagonist-sword-swing-front-v3-alt-source.png) | [64×64](../../art/sprites/protagonist-sword-swing-front-64x64-v3-alt.png) |
| 奥の剣振り | [原寸](../../art/sprites/protagonist-sword-swing-back-v3-alt-source.png) | [64×64](../../art/sprites/protagonist-sword-swing-back-64x64-v3-alt.png) |
| 回転斬りの風切り v2 | [原寸](../../art/effects/sword-cleave-wind-ring-v2-source.png) | [300×300](../../art/effects/sword-cleave-wind-ring-300x300-v2.png) |

前後の剣振りはv3の立ち絵を基に制作しました。回転斬りは、帯を内側へ太くした水色と白の風切りを使い、中央を透過しています。

## 2026年10月24日の作業記録

既存v3の茶髪・銀鎧・青いスカーフ・剣と盾を基準に、組み込みimagegenで次の画像を制作しました。保存先は `art/sprites` です。

| 用途 | 原寸ファイル | 状態 |
| --- | --- | --- |
| 手前歩行2枚 | `protagonist-walk-front-01-v3-source.png` / `protagonist-walk-front-02-v3-source.png` | 組み込み済み |
| 奥歩行2枚 | `protagonist-walk-back-01-v3-source.png` / `protagonist-walk-back-02-v3-source.png` | 組み込み済み |
| 手前剣振り＋風切り | `protagonist-sword-swing-front-v3-source.png` | 生成済み・未組み込み |
| 奥剣振り＋風切り | `protagonist-sword-swing-back-v3-source.png` | 生成済み・未組み込み |

各原寸に対応する `*-64x64-v3.png` の透過PNGも保存しました。歩行は最終実装で原寸の余白を共通範囲で切り出し、人物高約56〜57px・足元Y約59〜60として64x64キャンバスに配置します。左右歩行との比較は `walk-size-comparison.png` を参照してください。

生成指示は `walk-front-v3-generation.md`、`walk-back-v3-generation.md`、`sword-swing-front-v3-generation.md`、`sword-swing-back-v3-generation.md` に保存しています。次回は前後の剣振り画像を組み込み、人物の大きさ・位置・風切りの向きを確認します。

## 2026年10月10日の作業

左右それぞれの待機v3画像を元に、組み込みimagegenで次の8枚の透過PNGを制作しました。保存先は `art/sprites` です。

| 用途 | 右向き | 左向き |
| --- | --- | --- |
| 歩行 | `protagonist-walk-right-alternate-v3-source.png` | `protagonist-walk-left-alternate-v3-source.png` |
| 棒立ち | `protagonist-standing-right-v3-source.png` | `protagonist-standing-left-v3-source.png` |
| 剣振り＋風切り | `protagonist-sword-swing-right-v3-source.png` | `protagonist-sword-swing-left-v3-source.png` |
| 前傾ダッシュ | `protagonist-dash-right-v3-source.png` | `protagonist-dash-left-v3-source.png` |

1254x1254の原寸で保存し、ゲームの読み込み時に64x64へ縮小します。8枚ともゲームへ組み込み済みです。同フォルダーの `walk-v3-generation.md`、`standing-v3-generation.md`、`sword-swing-v3-generation.md`、`dash-v3-generation.md` に生成指示を記録しています。

歩行は棒立ち＋歩行を0.3秒ごとに交互表示、通常攻撃は剣振り画像を0.15秒表示します。ダッシュ時の明るさは描画用画像にRGB各色+65を加える処理で、元PNGはそのままです。

## 2026年9月12日の作業

アートバイブルのダークファンタジー、16-bit風ピクセルアート、トップダウン視点という方針に沿って、主人公の仮デザインを作成しました。主人公は2.5頭身の若い地下迷宮騎士とし、鮮やかな青いスカーフとタバード、銀色の鎧、短剣、青い円形盾を特徴としています。

仮デザインをもとに、ゲーム内表示を想定した透過PNGの待機スプライトを作成しました。最初に32x32ピクセル版を作成し、背景の灰色の市松模様を除去したうえで、余白を縮めてキャラクターの表示サイズを調整しました。さらに、顔、装備、姿勢を判別しやすくするため、情報量を調整した64x64ピクセル版を作成しました。

作成したファイル:

- `art/concepts/protagonist-concept-v1.png`: 主人公の仮デザインとポーズ案
- `art/sprites/protagonist-idle-32x32.png`: 最初の32x32待機スプライト
- `art/sprites/protagonist-idle-32x32-v2.png`: 背景透過と表示サイズを改善した32x32版
- `art/sprites/protagonist-idle-64x64.png`: 視認性を高めた64x64版
