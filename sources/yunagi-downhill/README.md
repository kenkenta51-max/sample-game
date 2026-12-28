# 夕凪ダウンヒル：人物と素材の作り方

`games/yunagi-downhill/assets/` の滑る人（`rider.bin` / `rider.json`）と街の通行人（`people.bin` / `people.json`）のデータを作るスクリプトです。
Python 3、numpy、scipy、gcc が必要です（通行人の作成には `pip install fast-simplification` も。全体で約3分）。

```bash
git clone --depth 1 https://github.com/makehumancommunity/makehuman
export MAKEHUMAN_DATA=$PWD/makehuman/makehuman/data/
gcc -O3 -march=native -ffast-math -fopenmp cloth.c -o cloth -lm
python3 parts.py     # ヘルメット、サングラス、靴、グローブ、ボード → parts.npz
python3 dress.py     # 型紙、動き、布の計算 → dress.npz, seq2.pkl
python3 export.py    # 圧縮して assets へ書き出し
python3 people.py    # 通行人6種と、歩く・立つ・電話・座る・話す動き → assets へ書き出し
```

- 姿勢と動きの調整は `keys.py`（0〜8秒がしゃがみと右手をつくドリフト、8〜12秒が左手をつくカーブ）
- 服の形とゆとり、しわの出方は `dress.py`（`fshirt`、`offs`、`reach`、`cfg`）
- `cloth.c` は、体に沿う範囲を決めて布を動かす専用ソルバー。深く曲げた関節で布がつぶれない
- `metric.py` は布の折れ重なりを数える確認用
- `sky.py`（空の太陽の測定）、`dl.py`（Poly Haven からの取得）は素材準備の記録です。書き出しの最終工程は含みません
- 街並み、車、街路樹、道路は画像やモデルを使わず、ゲーム側の `town.js`、`cars.js`、`furnish.js`、`shaders.js` が起動時に組み立てる
- 走りの調整値は `game.js` の `TUNE`、コースの形は `world.js` にまとめてある
