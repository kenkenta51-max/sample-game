# 夕凪ダウンヒル：作り方

制作の方針は `BRIEF.md`。この文書は、同じデータを作り直すための手順と仕組みの説明です。

## 人物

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

最後に `python3 shrink.py <書き出した先> <assets>` で、見て分からない精度を落とし、影用の粗い形を加えます。

- 姿勢と動きの調整は `keys.py`（0〜8秒がしゃがみと右手をつくドリフト、8〜12秒が左手をつくカーブ）
- 服の形とゆとり、しわの出方は `dress.py`（`fshirt`、`offs`、`reach`、`cfg`）
- `cloth.c` は、体に沿う範囲を決めて布を動かす専用ソルバー。深く曲げた関節で布がつぶれない
- `metric.py` は布の折れ重なりを数える確認用
- `sky.py`（空の太陽の測定）、`dl.py`（Poly Haven からの取得）は素材準備の記録です。書き出しの最終工程は含みません
- 走りの調整値は `game.js` の `TUNE`、コースの形は `world.js` にまとめてある

## 街と光（`blender/`）

Blender 5（`pip install bpy`）、numpy、scipy、Pillow が必要です。素材は Poly Haven から取得して1つのフォルダに置きます（一覧は `CREDITS.txt`）。
4コアのパソコンでの計算時間は、光の焼き込みが約10分、映り込み用の全天球画像が約7分でした。

| 順 | スクリプト | 役割 |
|---|---|---|
| 1 | `textures.py`, `leaves.py`, `interiors.py` | 壁・路面・看板・葉の画像と、店や部屋の中の全天球画像 |
| 2 | `props.py`, `trees.py`, `cars.py` | 小物、街路樹3種、車6種 |
| 3 | `town.py out props.npz` | 街全体の形と配置（`facade.py` が建物、`course.py` が道の形） |
| 4 | `cull.py out` | 道から決して見えない面と、1画素に満たない部品を除く |
| 5 | `points.py out` | 光を調べる点（細かい部品の角、道に沿った格子） |
| 6 | `bake.py … <種類> <標本数>` | Cyclesで光を計算。`sun_at 8` `sun_pt 8` `sun_hi 8` `sky_pt 40` `sky_at 64` `sun_lat 8` `sky_lat 96` |
| 7 | `probes.py … 40 0 32` | 映り込み用に、25mおきの全天球画像を32枚 |
| 8 | `pack.py` | ゲームが読む形に圧縮（`geo,light,tex,probe`） |
| 9 | `view.py` | 完成静止画と `.blend` の書き出し |
| 10 | `stages.py` | 同じ構図で、形だけ→材質と光→木と車→水と店内の4段階を描く |

出来上がりは `renders/` にあります（`junction_4k.jpg` は3840×2160、40標本。`stills.jpg` は48標本、`stages.jpg` は24標本、いずれもノイズ除去あり）。
`.blend` は約110MBでGitHubの上限を超えるため、入れていません。`view.py` で作り直せます。

### 仕組み

- **光:** 太陽と、それ以外（空、照り返し）を分けて焼く。壁と路面は画像、部品は頂点、動く物は格子点が持つ。太陽を分けるので、滑る人の影を正しく重ねられる
- **水:** `pack.py` が路肩・わだち・大きなむらから水のたまり方を決め、`town.js` が湿り→薄い水→水たまりの順に粗さと色を変える
- **汚れ:** 窓台の下の雨だれ、壁の足元の泥はね、軒下の黒ずみを、部品の位置から計算する
- **窓の奥:** 部屋の全天球画像を、箱型の部屋に当てはめて視線から読む。通り過ぎると奥行きが動く
- **遠近の作り分け:** 面を大きさ順に並べ、近くは全部、中ほどは細かい部品なし、遠くは10cm未満の部品なしで描く
- **軽さ:** 実行時の影は1枚、滑る人の周り13mだけ。画質は `main.js` の `LOOKS` にまとめてある
