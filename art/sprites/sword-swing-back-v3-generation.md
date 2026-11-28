# 奥向き剣振り v3（2026-10-24）

組み込み image_gen で背面・奥向きの剣振り画像を1枚生成。手前と右向きの剣振り画像を攻撃表現の参照、奥向き歩行01を背面のキャラクター参照に使用しました。

- 原寸: `protagonist-sword-swing-back-v3-source.png`
- 64x64透過PNG: `protagonist-sword-swing-back-64x64-v3.png`（最近傍補間で縮小）

ゲームへの組み込みは未実施。

## 生成指示

Use case: precise-object-edit. Asset: ONE back-facing sword-swing finishing animation sprite for existing v3 RPG knight, matching front and side sword swings. Input image 1: front sword swing, reference for attack pose language and cyan-white wind-cut crescent. Input image 2: back walking, reference for exact BACK-VIEW character identity and equipment arrangement. Input image 3: side sword swing, reference for finished downward slash action and crisp pixel art. Create SAME brown-haired silver-armored blue-scarf knight seen directly FROM BEHIND, facing UP-screen, attacking toward TOP of screen / away from viewer in slight top-down RPG perspective. Show ONLY back of head and back armor, NO face/eyes, not facing toward viewer. Wide braced stance, slight forward attack lean, sword in anatomical RIGHT hand (viewer RIGHT), shield on anatomical LEFT arm (viewer LEFT). Right arm finishes forceful sword slash outward in front of knight toward upper-right/upper-center screen, blade clear at knight's right side reaching into space ahead; NOT an idle lowered sword pointing toward bottom of screen. One curved pale cyan-white semi-transparent pixel wind slash crescent sweeps from beside right shoulder across upper-right and upper-center attack space, clearly indicating a strike AWAY from camera. Match existing attack frame effect thickness and palette. Preserve tousled brown hair, blue scarf trailing to left, silver segmented armor back plates, brown straps/boots, blue cloth/tabard, same shield, same sword, same proportions. Entire character and sword and arc inside square small clear margins, knight large enough for 64x64 display, no oversized effect shrinking body. Crisp 16-bit pixel clusters. Exactly one full-body sprite on genuinely transparent background. No floor, no shadow, no scenery, no text, no border, no checkerboard, no extra frame. Generate exact 64x64 if supported. Intended filename protagonist-sword-swing-back-64x64-v3.png.

