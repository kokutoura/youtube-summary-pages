"""Build GitHub Pages index and one HTML page per video from summaries.json."""
import html
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'summaries.json'
VIDEOS = ROOT / 'videos'

CSS = '''body{font-family:system-ui,-apple-system,sans-serif;background:#f5f7fb;color:#202936;margin:0;line-height:1.75}main{max-width:760px;margin:auto;padding:22px 16px 64px}h1{font-size:1.6rem;line-height:1.4}h2{font-size:1.15rem}.card,.article{background:white;border:1px solid #e4e8ee;border-radius:14px;padding:20px;margin:16px 0;box-shadow:0 2px 10px #17283b09}.meta{color:#566477;font-size:.9rem}.title{font-weight:700;font-size:1.1rem}.summary{white-space:pre-wrap;overflow-wrap:anywhere}.button{display:inline-block;padding:9px 16px;background:#1769aa;color:white;border-radius:9px;text-decoration:none}.button:focus-visible,a:focus-visible{outline:3px solid #f9b44a;outline-offset:3px}a{color:#155a98}footer{color:#64748b;font-size:.8rem;margin-top:30px}'''


def esc(value):
    return html.escape(str(value or ''), quote=True)


def page(title, content):
    return f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)}</title><style>{CSS}</style></head><body><main>{content}<footer>AIによる要約です。正確な情報は元動画をご確認ください。</footer></main></body></html>'''


def video_id(record):
    value = str(record.get('video_id') or record.get('id') or '')
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', value):
        raise ValueError('動画IDはYouTubeの11文字のIDを指定してください')
    return value


def main():
    data = json.loads(DATA.read_text(encoding='utf-8'))
    records = data.get('summaries', [])
    if not isinstance(records, list):
        raise ValueError('summaries は配列にしてください')
    VIDEOS.mkdir(exist_ok=True)
    cards = []
    used = set()
    records = sorted(records, key=lambda x: str(x.get('published_at') or x.get('publishedAt') or x.get('summarized_at') or ''), reverse=True)
    for record in records:
        vid = video_id(record)
        if vid in used:
            continue
        used.add(vid)
        title = record.get('title', '無題の動画')
        channel = record.get('channel', '')
        published = record.get('published_at') or record.get('publishedAt') or ''
        summary = record.get('summary') or record.get('full_summary') or ''
        excerpt = record.get('excerpt') or record.get('overview') or (summary[:200] + ('…' if len(summary) > 200 else ''))
        original = 'https://www.youtube.com/watch?v=' + quote(vid)
        body = f'<p><a href="../index.html">← 一覧へ戻る</a></p><article class="article"><p class="meta">{esc(channel)} · {esc(published)}</p><h1>{esc(title)}</h1><h2>要約全文</h2><div class="summary">{esc(summary)}</div><p><a class="button" href="{esc(original)}" rel="noopener noreferrer">元動画を見る</a></p></article>'
        (VIDEOS / f'{vid}.html').write_text(page(title, body), encoding='utf-8')
        cards.append(f'<article class="card"><p class="meta">{esc(channel)} · {esc(published)}</p><div class="title">{esc(title)}</div><p>{esc(excerpt)}</p><a class="button" href="videos/{vid}.html">全文を読む</a></article>')
    if not cards:
        cards = ['<div class="card">まだ公開された要約はありません。</div>']
    content = '<h1>📺 YouTube AI要約</h1><p class="meta">日経CNBC・1UP投資部屋の要約一覧</p>' + '\n'.join(cards)
    (ROOT / 'index.html').write_text(page('YouTube AI要約一覧', content), encoding='utf-8')
    print(f'ページ生成完了: {len(used)}件')


if __name__ == '__main__':
    main()
