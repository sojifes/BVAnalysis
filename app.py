import re
import flask
import function

app = flask.Flask(__name__)

BV_RE = re.compile(r'BV[a-zA-Z0-9]{10}')


def extract_bv(text):
    if not text:
        return None
    m = BV_RE.search(text)
    if not m:
        return None
    bv = m.group(0)
    if len(bv) == 12 and bv.startswith('BV') and bv[2:].isalnum():
        return bv
    return None


def normalize_pic(url):
    if not url:
        return url
    if url.startswith('http://'):
        return 'https://' + url[len('http://'):]
    if url.startswith('//'):
        return 'https:' + url
    return url


@app.route('/', methods=['GET'])
def index():
    return flask.render_template('index.html')


@app.route('/api/parse', methods=['GET'])
def api_parse():
    raw = flask.request.args.get('input', '').strip()
    bvid = extract_bv(raw)
    if not bvid:
        return flask.jsonify({'error': '未识别到 BV 号'}), 400

    cookies = function.get_bilibili_cookies(function.getSessionData())
    view = function.getVideoView(bvid, cookies)
    if not view or view.get('code') != 0:
        msg = (view or {}).get('message') or '获取视频信息失败'
        return flask.jsonify({'error': msg}), 502

    data = view['data']
    pages = [
        {
            'cid': p['cid'],
            'page': p['page'],
            'title': p.get('part') or data.get('title'),
            'duration': p.get('duration'),
        }
        for p in data.get('pages', [])
    ]

    season = None
    ugc = data.get('ugc_season')
    if ugc:
        episodes = []
        for sec in ugc.get('sections', []):
            for ep in sec.get('episodes', []):
                episodes.append({
                    'bvid': ep.get('bvid'),
                    'title': ep.get('title'),
                    'cover': normalize_pic((ep.get('arc') or {}).get('pic') or ep.get('cover')),
                })
        season = {
            'title': ugc.get('title'),
            'cover': normalize_pic(ugc.get('cover')),
            'episodes': episodes,
        }

    return flask.jsonify({
        'bvid': data['bvid'],
        'title': data.get('title'),
        'cover': normalize_pic(data.get('pic')),
        'owner': (data.get('owner') or {}).get('name'),
        'pages': pages,
        'season': season,
        'is_multi_part': len(pages) > 1,
        'is_collection': season is not None and len(season['episodes']) > 0,
    })


@app.route('/api/url', methods=['GET'])
def api_url():
    bvid = extract_bv(flask.request.args.get('bvid', ''))
    if not bvid:
        return flask.jsonify({'error': '无效的 BV 号'}), 400
    p = flask.request.args.get('p', 1, type=int) or 1
    try:
        info = function.BiliAnalysis(bvid, p)
        url = function.ChangeBiliCDN(info['url'])
        return flask.jsonify({'url': url, 'bvid': bvid, 'page': info['page']})
    except Exception as e:
        return flask.jsonify({'error': f'解析失败: {e}'}), 502


@app.route('/<param>', methods=['GET'])
def redirect_to_video(param):
    bvid = extract_bv(param)
    if not bvid:
        return flask.jsonify({'error': 'No BV number found'})
    p = flask.request.args.get('p', 1, type=int) or 1
    videoUrl = function.BiliAnalysis(bvid, p)['url']
    videoUrl = function.ChangeBiliCDN(videoUrl)
    return flask.redirect(videoUrl)


@app.route('/submit', methods=['GET'])
def submit():
    bvid = flask.request.args.get('bvid')
    return flask.redirect(f'/{bvid}?p={flask.request.args.get("p", 1)}')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
