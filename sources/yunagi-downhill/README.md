# 夕凪ダウンヒル：人物と素材の作り方

`games/yunagi-downhill/assets/` の人物データ（`rider.bin` / `rider.json`）を作るスクリプトです。
Blender 4.0、Python 3、numpy、scipy が必要です。

```bash
git clone --depth 1 https://github.com/makehumancommunity/makehuman
export MAKEHUMAN_DATA=$PWD/makehuman/makehuman/data/
python3 build.py                      # 姿勢と動き、服の型 → anim.npz
python3 parts.py                      # ヘルメット、靴、グローブ、ボード → parts.npz
blender -b -P sim.py -- shirt         # 布の計算（約5分）
blender -b -P sim.py -- jeans         # 布の計算（約5分）
python3 export.py                     # 圧縮して assets へ書き出し
```

- 姿勢と動きの調整は `keys.py`（しゃがみ、手つきドリフト、つなぎのタイミング）
- `cliff.py`（崖の軽量化）、`sky.py`（空の太陽の測定）、`dl.py`（Poly Haven からの取得）は素材準備の記録です。書き出しの最終工程は含みません
