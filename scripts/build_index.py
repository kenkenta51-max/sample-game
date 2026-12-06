"""Generate the game list page (index.html) from games.json.

Usage: python3 scripts/build_index.py
Each game lives in games/<slug>/index.html. Add an entry to games.json and rerun.
"""
from pathlib import Path
from html import escape
import json

ROOT = Path(__file__).resolve().parent.parent
games = json.loads((ROOT / 'games.json').read_text())
for g in games:
    if not (ROOT / 'games' / g['slug'] / 'index.html').is_file():
        raise SystemExit('Missing games/' + g['slug'] + '/index.html')

cards = '\n'.join(f'''<li class="card" style="--c:{escape(g['color'])}">
  <a href="games/{escape(g['slug'])}/" aria-label="{escape(g['title'])}をあそぶ">
    <span class="icon" aria-hidden="true">{g['icon']}</span>
    <span class="no">{i:02}</span>
    <h2>{escape(g['title'])}</h2>
    <p class="sub">{escape(g['sub'])}</p>
    <p class="desc">{escape(g['desc'])}</p>
    <span class="tags">{''.join('<span>' + escape(t) + '</span>' for t in g['tags'])}</span>
    <span class="play">あそぶ ▶</span>
  </a>
</li>''' for i, g in enumerate(games, 1))

html = '''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sample Game — ブラウザゲーム一覧</title>
<meta name="description" content="これまでに制作したオリジナルのブラウザゲームをまとめました。">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Ctext y='.9em' font-size='90'%3E%F0%9F%8E%AE%3C/text%3E%3C/svg%3E">
<style>
:root{color-scheme:dark;--bg:#14112e;--bg2:#221b4a;--ink:#fff;--mute:#c9c3ee;font-family:system-ui,-apple-system,"Hiragino Maru Gothic ProN","Noto Sans JP",sans-serif}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;color:var(--ink);background:radial-gradient(1200px 600px at 20% -10%,#3b2a7a 0,transparent 60%),radial-gradient(900px 500px at 100% 0,#1d5a6e 0,transparent 55%),var(--bg)}
main{max-width:1120px;margin:auto;padding:64px 16px 80px}
header{text-align:center;margin-bottom:44px}
.eyebrow{font-size:12px;letter-spacing:.2em;font-weight:700;color:#8fe3d0}
h1{font-size:clamp(44px,9vw,84px);line-height:1;margin:16px 0;letter-spacing:-.03em;text-shadow:0 6px 0 #0006}
h1 span{color:#ffd54a}
header p{color:var(--mute);line-height:1.9;margin:0 auto;max-width:560px}
ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:20px}
.card a{position:relative;display:flex;flex-direction:column;height:100%;padding:22px 22px 20px;border-radius:24px;color:inherit;text-decoration:none;
  background:linear-gradient(160deg,color-mix(in srgb,var(--c) 34%,var(--bg2)) 0,var(--bg2) 62%);border:2px solid color-mix(in srgb,var(--c) 55%,transparent);
  box-shadow:0 10px 0 #0005;transition:transform .2s,box-shadow .2s}
.card a:hover,.card a:focus-visible{transform:translateY(-4px);box-shadow:0 14px 0 #0005;outline:none}
.card a:focus-visible{border-color:#fff}
.icon{font-size:46px;line-height:1;filter:drop-shadow(0 4px 0 #0005)}
.no{position:absolute;top:20px;right:22px;font-weight:800;color:#fff8;font-size:14px}
h2{margin:14px 0 2px;font-size:24px;line-height:1.25}
.sub{margin:0;color:#ffd54a;font-weight:700;font-size:13px}
.desc{margin:12px 0 16px;color:var(--mute);font-size:14px;line-height:1.8;flex:1}
.tags{display:flex;flex-wrap:wrap;gap:6px}
.tags span{font-size:11px;font-weight:700;padding:4px 10px;border-radius:999px;background:#fff1;border:1px solid #fff3}
.play{margin-top:16px;align-self:flex-start;font-weight:800;padding:10px 18px;border-radius:999px;background:var(--c);color:#fff;box-shadow:0 4px 0 #0006}
footer{margin-top:48px;text-align:center;color:var(--mute);font-size:13px;line-height:2}
footer a{color:#8fe3d0}
@media (prefers-reduced-motion:reduce){.card a{transition:none}}
</style>
</head>
<body><main>
<header>
  <div class="eyebrow">ORIGINAL BROWSER GAMES / {count} GAMES</div>
  <h1>Sample <span>Game</span></h1>
  <p>これまでに制作したオリジナルのブラウザゲームをまとめました。<br>インストール不要で、PCやスマホのブラウザからそのまま遊べます。</p>
</header>
<ul aria-label="ゲーム一覧">
{cards}
</ul>
<footer>ゲーム以外のWebサイトは <a href="https://kenkenta51-max.github.io/SAMPLE-site/">Sample Site</a> にまとめています。</footer>
</main></body>
</html>
'''.replace('{count}', str(len(games))).replace('{cards}', cards)
(ROOT / 'index.html').write_text(html)
print(f'Wrote index.html with {len(games)} games')
