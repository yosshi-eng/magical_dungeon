# 奥向き歩行 v3（2026-10-24）

組み込み image_gen で2枚を個別生成。ユーザー添付の背面歩行2画像はポーズ参照、既存v3の右向き待機・手前歩行画像はキャラクターと画風の参照。原寸を保存し、透過を維持して最近傍補間で64x64へ縮小。

完成: `protagonist-walk-back-01-64x64-v3.png` / `protagonist-walk-back-02-64x64-v3.png`

原寸: `protagonist-walk-back-01-v3-source.png` / `protagonist-walk-back-02-v3-source.png`

ゲームに組み込み済み。W／上矢印で奥へ実際に移動している間（斜め奥を含む）、2枚を0.3秒ごとに交互表示します。攻撃・ダッシュ画像が優先されます。


## 最終的な組み込み状態

サイズ調整後は64x64版を直接読み込まず、原寸2枚のアルファ16以上の共通描画範囲を切り出し、右向き歩行の人物高57px・足元Y=60に合わせて64x64キャンバスへ配置しています。原寸と64x64版はそのまま保存しています。

## Frame 1 prompt

Use case: stylized-concept. Asset: ONE back-facing walking animation sprite frame 1 of 2 for existing RPG knight. Input roles: user's TWO attached tiny BLUE-HAIRED back-facing pixel figures are POSE references ONLY, use the FIRST of these two poses for this frame. Most recently viewed brown-haired knight sprites (original side-facing v3 and front walking v3) define the CHARACTER, palette, proportions and 16-bit pixel ART STYLE. Render that SAME brown-haired youthful silver armored knight from BEHIND walking away from viewer, facing UP-screen in a slight top-down RPG perspective. Show back of tousled brown hair, blue scarf trailing to viewer left, blue cloth/tabard and silver armor back plates, brown boots and straps. Sword remains in anatomical RIGHT hand (viewer RIGHT in back view), blue round shield in anatomical LEFT hand (viewer LEFT). Match first attached back-view pose with one leg advanced away, other leg back toward viewer; arms counter-swing. Rear-view only, NO face or eyes visible. Keep v3 outfit identity, do not copy blue hair or plain outfit of pose guide. Entire character and equipment centered inside square with clear small margins; match front v3 frame scale, head near upper 14 percent, feet near 88 percent, stable body center and head registration for 2-frame walk. Crisp pixel art suitable for final 64x64 canvas, no soft painterly shading. Genuinely transparent background, no floor, no shadow, no text, no checkerboard, no extra frame. Generate exact 64x64 if supported. Filename intended: protagonist-walk-back-01-64x64-v3.png.

## Frame 2 prompt

Use case: precise-object-edit. Make ONE second walking animation frame from the immediately preceding generated BACK-VIEW knight. Keep exactly the same character, back-facing head (NO face), brown tousled hair, silver back armor, blue scarf trailing left, blue tabard, brown belts and boots, colors, proportions, pixel art, framing, head position and body center. Match the SECOND of user's original two attached blue-haired BACK-VIEW pose guides in this turn (those are pose only). Swap walking contact legs from generated frame 1: now viewer LEFT leg extends backward toward camera/down-screen, viewer RIGHT leg is advanced away/up-screen. Counter-swing arms subtly. DO NOT mirror whole sprite: blue shield stays viewer LEFT/anatomical LEFT hand, sword stays viewer RIGHT/anatomical RIGHT hand. This is the same knight walking away from viewer toward top of screen in slight top-down RPG view. Keep equipment design and scarf placement identical, change only walking pose. Entire body including sword within square small transparent margins, head and feet registration matching prior back frame. ONE isolated sprite on genuine alpha transparency, no floor/shadow/text/grid/extra frames. Crisp 16-bit pixel art designed for exact final 64x64. Generate exact 64x64 if supported. Intended filename protagonist-walk-back-02-64x64-v3.png.

