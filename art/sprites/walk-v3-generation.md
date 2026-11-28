# v3を元にした歩行画像

imagegenの組み込み画像生成ツールで、左右の待機v3画像をそれぞれ編集し、歩行の反対側の足が前に出るフレームを生成しました。2026年10月10日にゲームへ組み込み済みです。生成画像は1254×1254の透過PNGで、ゲームの読み込み時に64×64へ縮小します。

- `protagonist-walk-right-alternate-v3-source.png`
- `protagonist-walk-left-alternate-v3-source.png`

生成プロンプト（左右それぞれの入力画像に適用した指示）:

右: Edit the right-facing 64x64 pixel art knight sprite. Create one alternate walking frame facing right. Swap the legs' stride: the forward leg should trail backward and the trailing leg should step forward. Preserve head, face, hair, torso, armor, scarf, sword, shield, arms, palette, pixel style, scale, center alignment and baseline. Do not mirror the whole character. Change only legs and boots. Single sprite, same square canvas, 64x64 if possible, genuine transparent alpha background. No floor, shadow, text or extra sprites.

左: Edit the left-facing 64x64 pixel art knight sprite. Create one alternate walking frame facing left. Swap the legs' stride phase: the forward leg toward left should trail toward right, and the other leg should reach forward toward left. Preserve head, hair, face, torso, arms, sword, shield, scarf, armor, palette, pixel style, scale, center alignment and baseline. Change only legs and boots below the hips. Keep facing left. Single sprite, same square canvas, 64x64 if possible, genuine transparent alpha background. No ground, shadow, text or extra sprites.
