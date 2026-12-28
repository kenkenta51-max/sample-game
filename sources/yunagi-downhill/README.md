# 夕凪ダウンヒル：人物と素材の作り方

`games/yunagi-downhill/assets/` の人物データ（`rider.bin` / `rider.json`）を作るスクリプトです。
Python 3、numpy、scipy、gcc が必要です（全体で約2分）。

```bash
git clone --depth 1 https://github.com/makehumancommunity/makehuman
export MAKEHUMAN_DATA=$PWD/makehuman/makehuman/data/
gcc -O3 -march=native -ffast-math -fopenmp cloth.c -o cloth -lm
python3 parts.py     # ヘルメット、サングラス、靴、グローブ、ボード → parts.npz
python3 dress.py     # 型紙、動き、布の計算 → dress.npz, seq2.pkl
python3 export.py    # 圧縮して assets へ書き出し
```

- 姿勢と動きの調整は `keys.py`（しゃがみ、手つきドリフト、つなぎのタイミング）
- 服の形とゆとり、しわの出方は `dress.py`（`fshirt`、`offs`、`reach`、`cfg`）
- `cloth.c` は、体に沿う範囲を決めて布を動かす専用ソルバー。深く曲げた関節で布がつぶれない
- `metric.py` は布の折れ重なりを数える確認用
- `cliff.py`（崖の軽量化）、`sky.py`（空の太陽の測定）、`dl.py`（Poly Haven からの取得）は素材準備の記録です。書き出しの最終工程は含みません
