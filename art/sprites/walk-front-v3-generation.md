# 手前向き歩行 v3（2026-10-24）

組み込み image_gen で2枚を個別生成。キャラクター参照は既存の左右 `protagonist-idle-*-64x64-v3.png`、ポーズ参照はユーザー添付の正面歩行2画像。茶髪、青いスカーフ、銀鎧、剣と盾を維持し、手前向きで左右の足を交互に踏み出す。

生成原寸は `protagonist-walk-front-01-v3-source.png` / `protagonist-walk-front-02-v3-source.png`。透過を維持し最近傍で64x64に縮小した完成画像は `protagonist-walk-front-01-64x64-v3.png` / `protagonist-walk-front-02-64x64-v3.png`。ゲームへの組み込みは未実施。


## 最終的な組み込み状態

ゲームに組み込み済みです。手前への実移動中に2枚を0.3秒ごとに表示します。サイズ調整後は64x64版を直接読み込まず、原寸2枚のアルファ16以上の共通描画範囲を切り出し、右向き歩行の人物高57px・足元Y=60に合わせて64x64キャンバスへ配置しています。原寸と64x64版はそのまま保存しています。上記の「未実施」は生成直後の記録です。

## Frame 1 prompt

Use case: stylized-concept. Create ONE game sprite, front-facing walking toward the viewer, animation FRAME 1 of 2, on a truly transparent background. Input roles: the user's first two attached blue-haired pixel figures are POSE REFERENCES ONLY: copy the FIRST pose for this frame (one leg advanced, opposite arm swinging). The two most recently viewed tiny knight sprites are the CHARACTER AND ART STYLE references, from protagonist idle v3: preserve their brown tousled hair, youthful face, vivid blue scarf/tabard, silver plate armor, brown straps/boots, short sword in character's right hand (viewer left), round blue shield on character's left (viewer right). Do not copy the reference pose character's blue hair or outfit. Turn this same v3 knight to face directly down-screen toward viewer in a slight top-down RPG view. Crisp 16-bit pixel art, designed for a final exact 64x64 canvas. Entire body and equipment fit inside square with small clear margins, centered body, feet baseline at 59/64 canvas height, consistent proportions for animation. First walking contact pose with character's left leg (viewer right) forward and right leg back, matching first attached pose. Neutral face, no scenery, no floor, no shadow, no text, no border, no checkerboard, no additional frames. Output intended as protagonist-walk-front-01-64x64-v3.png. Please generate at exactly 64x64 if supported.

## Frame 2 prompt

Use case: precise-object-edit. Create ONE second animation frame matching the immediately preceding generated front-facing brown-haired silver-armored blue-scarf knight EXACTLY in identity, proportions, pixel style, palette, face, sword, shield, framing and scale. The user's SECOND original attached tiny blue-haired figure supplies the walking POSE ONLY. Swap the stepping legs and arm swing from generated frame 1: character's right leg (viewer LEFT) now extends forward/down, character's left leg (viewer RIGHT) recedes/back/up. Keep sword in character's RIGHT hand (viewer left) and blue round shield in character's LEFT hand (viewer right); do NOT mirror whole character or swap equipment. Slight top-down front-facing movement toward viewer. Keep head position and body center registered to frame 1; only walking leg/arm pose changes. Original two v3 knight images are identity/style references, the blue-haired figures are pose references only. ONE full-body sprite alone on genuine transparent background, designed for exact final 64x64 pixel canvas with clear small margins; no floor/shadow/grid/text/border. Crisp 16-bit game pixel art. This is protagonist-walk-front-02-64x64-v3.png. Generate at exactly 64x64 if supported.

