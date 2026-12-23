"""Generate a responsive GitHub Pages index and per-video pages from summaries.json."""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VIDEOS = ROOT / 'videos'
CSS = '''
:root{--mint:#C1EDD4;--bg:#F5F6F7;--ink:#24332d;--muted:#58665f}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,sans-serif;line-height:1.7}
header{background:var(--mint);padding:24px 16px}header .wrap,main{max-width:820px;margin:auto}h1{font-size:1.55rem;margin:0}h2{font-size:1.12rem}
main{padding:18px 14px 50px}.sub,.meta,footer{color:var(--muted);font-size:.88rem}.sub{margin:3px 0 0}
.controls{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin:0 0 16px}.controls input{grid-column:1/-1}
.controls input,.controls select{width:100%;min-width:0;padding:10px;border:1px solid #cbd5d0;border-radius:9px;background:white;color:var(--ink);font-size:16px}
.card,.article{background:white;border:1px solid #e2e8e4;border-radius:13px;padding:17px;margin-bottom:13px;box-shadow:0 2px 8px #17283b08}
.card h2{margin:6px 0;font-size:1rem;line-height:1.5}.card p{margin:9px 0}.actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}
.button{display:inline-block;padding:8px 13px;background:var(--mint);color:#163d2b;border-radius:8px;text-decoration:none;font-weight:650}
.secondary{background:#eef2f0}.summary{white-space:pre-wrap;overflow-wrap:anywhere}a{color:#235c48}a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #367b62;outline-offset:2px}
footer{margin-top:28px}@media(min-width:650px){.controls{grid-template-columns:2fr 1.2fr 1fr}.controls input{grid-column:auto}}
'''

def esc(v):
    return html.escape(str(v if v is not None else ''), quote=True)

def page(title, content):
    return (f'<!doctype html><html lang="ja"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{esc(title)}</title><style>{CSS}</style></head><body>'
            f'<header><div class="wrap"><h1>📺 YouTube AI要約</h1>'
            f'<p class="sub">日経CNBC・1UP投資部屋の動画要約</p></div></header>'
            f'<main>{content}<footer>AIによる要約です。正確な情報は元動画をご確認ください。</footer></main></body></html>')

def video_id(record):
    vid = str(record.get('video_id') or record.get('id') or '')
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', vid):
        raise ValueError('動画IDはYouTubeの11文字のIDを指定してください')
    return vid

def main():
    data = json.loads((ROOT / 'summaries.json').read_text(encoding='utf-8'))
    records = data.get('summaries', [])
    if not isinstance(records, list):
        raise ValueError('summaries は配列にしてください')
    records = sorted(records, key=lambda r: str(r.get('published_at') or r.get('publishedAt') or r.get('summarized_at') or ''), reverse=True)
    VIDEOS.mkdir(exist_ok=True)
    cards, channels, used = [], set(), set()
    for r in records:
        vid = video_id(r)
        if vid in used:
            continue
        used.add(vid)
        title = str(r.get('title') or '無題の動画')
        channel = str(r.get('channel') or 'チャンネル不明')
        channels.add(channel)
        date = str(r.get('published_at') or r.get('publishedAt') or '')
        summary = str(r.get('summary') or r.get('full_summary') or '')
        excerpt = str(r.get('excerpt') or r.get('overview') or (summary[:200] + ('…' if len(summary)>200 else '')))
        url = f'https://www.youtube.com/watch?v={vid}'
        detail = (f'<p><a href="../index.html">← 一覧に戻る</a></p><article class="article">'
                  f'<p class="meta">{esc(channel)} · {esc(date)}</p><h2>{esc(title)}</h2>'
                  f'<h2>要約全文</h2><div class="summary">{esc(summary)}</div>'
                  f'<p><a class="button" href="{url}" target="_blank" rel="noopener noreferrer">YouTubeで元動画を見る</a></p></article>')
        (VIDEOS / f'{vid}.html').write_text(page(title, detail), encoding='utf-8')
        cards.append((f'<article class="card" data-channel="{esc(channel)}" data-date="{esc(date)}">'
                      f'<p class="meta">{esc(channel)} · {esc(date)}</p><h2>{esc(title)}</h2>'
                      f'<div class="actions">'
                      f'<a class="button" href="videos/{vid}.html">要約全文を読む</a>'
                      f'<a class="button secondary" href="{url}" target="_blank" rel="noopener noreferrer">元動画を見る</a></div></article>'))
    options = ''.join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in sorted(channels))
    controls = (f'<div class="controls" aria-label="一覧の絞り込み">'
                f'<input id="q" type="search" placeholder="キーワード検索" aria-label="キーワード検索">'
                f'<select id="channel" aria-label="チャンネル"><option value="">すべてのチャンネル</option>{options}</select>'
                f'<select id="order" aria-label="並び順"><option value="new">新しい順</option><option value="old">古い順</option></select></div>')
    script = '''<script>
const q=document.getElementById('q'),channel=document.getElementById('channel'),order=document.getElementById('order');
const list=document.getElementById('list'),items=Array.from(list.querySelectorAll('.card'));
function update(){const term=q.value.trim().toLocaleLowerCase();let visible=0;
items.sort((a,b)=>{const x=a.dataset.date,y=b.dataset.date;return order.value==='new'?y.localeCompare(x):x.localeCompare(y)});
items.forEach(el=>{const show=(!channel.value||el.dataset.channel===channel.value)&&(!term||el.dataset.search.includes(term));el.hidden=!show;if(show)visible++;list.appendChild(el)});
document.getElementById('empty').hidden=visible!==0;}
[q,channel,order].forEach(el=>el.addEventListener(el===q?'input':'change',update));update();
</script>'''
    # Search full summary as well as the visible card without exposing hidden HTML.
    search_data = {video_id(r): str(r.get('summary') or r.get('full_summary') or '') for r in records}
    # JSON-encoded data is safe in a script after escaping HTML-significant characters.
    mapping = {vid: (search_data.get(vid, '')).lower() for vid in used}
    for i, card in enumerate(cards):
        vid = re.search(r'videos/([A-Za-z0-9_-]{11})\.html', card).group(1)
        title_text = next((str(r.get('title') or '') for r in records if video_id(r)==vid), '')
        channel_text = next((str(r.get('channel') or '') for r in records if video_id(r)==vid), '')
        text = (title_text + ' ' + channel_text + ' ' + mapping[vid]).lower()
        cards[i] = card.replace('<article class="card"', f'<article data-search="{esc(text)}" class="card"', 1)
    content = (controls + '<div id="list">' + ''.join(cards) + '</div>'
               + '<p id="empty" hidden>該当する要約はありません。</p>' + script)
    (ROOT / 'index.html').write_text(page('YouTube AI要約一覧', content), encoding='utf-8')
    print(f'ページ生成完了: {len(used)}件')

if __name__ == '__main__':
    main()
