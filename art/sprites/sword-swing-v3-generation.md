# v3を元にした剣の振り下ろし画像

組み込みimagegenで左右の待機v3画像をそれぞれ編集しました。剣を体の下のほうまで振り下ろしたポーズと、攻撃側の風切りの軌跡を一枚の透過PNGにしています。原寸で保存し、2026年10月10日に左クリック攻撃の画像としてゲームへ組み込み済みです。

- `protagonist-sword-swing-right-v3-source.png`
- `protagonist-sword-swing-left-v3-source.png`

最終生成指示（それぞれRIGHT/LEFT、lower-right/lower-leftを指定）:

Use case: precise-object-edit. Edit target: right/left-facing v3 pixel art knight. Create one sword-swing finishing animation frame facing the same direction. Sword has swung down to the lower part of the body: hand lowered near hip, blade points low in front of thighs/shins toward the attacking side, tip at knee/shin height. Show a completed active downward slash, not an idle sword across chest. Add a curved pale cyan and white semi-transparent pixel-art wind-cut trail on the attack side, curving from above down beside the knees, a tapered air-slash crescent. Preserve original head, hair, face, orientation, silver armor, blue scarf, shield and shield markings, legs, palette, proportions, and crisp pixel art as closely as possible. Change sword arm and blade as needed for the swing. Single full-body character on a square transparent canvas, original scale and center alignment, complete sword and wind arc inside the frame. No ground, shadow, text, border or extra figure. Intended for 64x64 game display, simple readable pixel clusters.
