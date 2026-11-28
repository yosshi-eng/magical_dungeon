# 手前向き剣振り v3（2026-10-24）

組み込み image_gen で手前向きの剣振り画像を1枚生成。左右の剣振り原寸画像をポーズ・風切り表現の参照、手前歩行01の原寸画像を正面のキャラクター参照に使用しました。

- 原寸: `protagonist-sword-swing-front-v3-source.png`
- 64x64透過PNG: `protagonist-sword-swing-front-64x64-v3.png`（最近傍補間で縮小）

ゲームへの組み込みは未実施。

## 生成指示

Use case: precise-object-edit. Asset: ONE front-facing sword swing finishing animation sprite for the existing v3 RPG knight. Reference image 1 and image 2 (right/left sword-swing knights) define the exact downward swing pose, pale cyan-white curved wind slash trail, pixel art style and character design. Reference image 3 (front-facing walking knight) defines the front-facing orientation, face and frontal armor layout. Create the SAME knight facing directly toward viewer / DOWN-screen in slight top-down RPG perspective, swinging his sword DOWN in FRONT of his body toward viewer. Match the side-facing attack frames' low finishing pose, not a raised sword, idle pose or thrust. Anatomical right hand (viewer LEFT) holds sword, hand lowered at waist/hip after swing, blade directed diagonally toward bottom center in front of shins; left hand (viewer RIGHT) holds same blue shield with silver cross. Clear wide braced feet and slight forward attack lean. Add ONE readable curved pale cyan and white semi-transparent pixel wind-cut crescent sweeping from upper viewer-left down to lower center in front of knees, indicating a completed downward slash toward screen bottom. Preserve brown tousled hair, blue eyes, youthful face, vivid blue scarf/tabard, silver segmented armor, brown belts/boots, shield markings, crisp 16-bit pixel style and proportions. Entire character, blade and slash arc fit within square with small transparent margins. Keep head/body large and readable at final 64x64, same apparent character scale as existing side-facing attack frames; do not shrink knight to make enormous effects. Character centered, no additional figures, no scenery, no ground shadow, no text, no watermark, no border, no checkerboard. Genuinely transparent background. Generate exactly 64x64 if supported. Intended file protagonist-sword-swing-front-64x64-v3.png.

