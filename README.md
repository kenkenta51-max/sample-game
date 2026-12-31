# Sample Game

これまでに制作したオリジナルのブラウザゲームをまとめたリポジトリです。インストール不要で、PCやスマホのブラウザから遊べます。

**▶ 一覧ページ：https://kenkenta51-max.github.io/sample-game/**

## ゲーム一覧

| ゲーム | 公開URL |
|---|---|
| 夕凪ダウンヒル（夕暮れの街を滑り降りる3Dロングボード） | https://kenkenta51-max.github.io/sample-game/games/yunagi-downhill/ |
| CAKE RUN!（冬の町のケーキ配達便・3D配達ゲーム） | https://kenkenta51-max.github.io/sample-game/games/cake-run/ |
| JINGLE ROUTE（サンタのよるみち配達便・3Dランゲーム） | https://kenkenta51-max.github.io/sample-game/games/jingle-route/ |
| AURORA SLEIGH（トナカイ滑空ゲーム） | https://kenkenta51-max.github.io/sample-game/games/aurora-sleigh/ |
| じゃが畑ファクトリー（3D箱庭ゲーム） | https://kenkenta51-max.github.io/sample-game/games/jaga-factory/ |
| MONSTER TRAIL（3Dモンスター収集RPG） | https://kenkenta51-max.github.io/sample-game/games/monster-trail/ |
| ファラオの墓荒らし（3Dランゲーム試作） | https://kenkenta51-max.github.io/sample-game/games/hakaarashi/ |
| ぷかぷか島のスターしずく（3Dアクション体験版） | https://kenkenta51-max.github.io/sample-game/games/pukapuka-island/ |
| ほりほりダイブ | https://kenkenta51-max.github.io/sample-game/games/horihori-dive/ |
| MOSTO はじめての接客 | https://kenkenta51-max.github.io/sample-game/games/mosto-first-shift/ |
| お星さまキャッチ | https://kenkenta51-max.github.io/sample-game/games/hoshi-catch-game/ |

夕凪ダウンヒルは、データが約39MBあるためWi-Fi推奨です。画質は右上のボタンで「軽い／標準／きれい」から選べます。作り方は `sources/yunagi-downhill/README.md` にあります。

JINGLE ROUTE は、URLの最後に `?gallery` を付けると町の家8タイプを1軒ずつ見られます。

CAKE RUN! は、タイトルの「DEMO 30s」か URL の `?demo` で約30秒のデモ（4エリア・配達・事故・アイテム・クリア演出）が自動再生されます。`?demo&loop` でくり返し再生します（リール動画の録画用）。

## フォルダ構成

- `index.html`：一覧ページ（`games.json` から `scripts/build_index.py` で生成）
- `games/<名前>/`：各ゲームの公開ファイル。ビルド不要でそのまま動きます
- `sources/<名前>/`：Viteでビルドするゲームのソース（ぷかぷか島、MONSTER TRAIL）と、データを作るスクリプト（夕凪ダウンヒル）
  - ぷかぷか島：`cd sources/pukapuka-island/app && npm install && npm run build` で作った `dist/` の中身を `games/pukapuka-island/` に置きます
  - MONSTER TRAIL：`cd sources/monster-trail/app && npm ci && npx vite build --outDir ../../../games/monster-trail --emptyOutDir`

## ゲームを追加する

1. `games/<名前>/index.html` にゲームを置きます（相対パスで読み込むようにします）
2. `games.json` に、名前・タイトル・説明・タグ・色を1件追加します
3. `python3 scripts/build_index.py` で一覧ページを作り直します

公開は GitHub Pages（main ブランチのルート）です。

## 移行について

じゃが畑ファクトリー以外の8作品は、以前は [SAMPLE-site](https://github.com/kenkenta51-max/SAMPLE-site) の `sites/` で公開していました。旧URLを開くと、こちらの新しいURLへ自動で移動します。

じゃが畑ファクトリーは、以前はこのリポジトリのトップ（`/sample-game/`）でした。トップは一覧ページになり、ゲームは `games/jaga-factory/` に移りました。
