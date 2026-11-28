# v3を元にした棒立ち画像

組み込みimagegenで左右の待機v3画像を個別に編集しました。生成した透過PNGを原寸で保存しています。2026年10月10日に歩行の基準フレームとしてゲームへ組み込み済みです。

- `protagonist-standing-right-v3-source.png`: 右向き
- `protagonist-standing-left-v3-source.png`: 左向き

生成指示（左右それぞれの向きを指定）:

Use case: precise-object-edit. Edit the existing right/left-facing pixel art knight v3. Create one neutral stationary standing-straight sprite facing the same direction, for the planted-feet neutral frame of a walking animation. Change lower-body pose only: pelvis level, both legs straight and vertical beneath hips, both boots planted side by side at the same baseline, feet only slightly apart, toes facing the same direction as the character. No stride, bent knees, raised foot, or running lunge. Preserve head, hair, face, upper body, arms, silver armor, blue scarf, sword, shield, palette, pixel art style, proportions, scale relative to the square canvas, center alignment, and foot baseline. Do not mirror character. One full-body sprite, genuine transparent alpha background, no ground, shadow, text, border or extra figures. 64x64 target pixel grid if possible.
