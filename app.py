"""
WKK YouTube Downloader - Self-Hosted API Server
Deploy FREE on: Railway.app / Render.com / Fly.io
"""
from flask import Flask, request, jsonify, redirect
import yt_dlp
import os

app = Flask(__name__)

# Simple API key protection (set in environment variable)
API_SECRET = os.environ.get('API_SECRET', 'wkk_secret_key_change_this')

def check_key():
    key = request.headers.get('X-API-Key') or request.args.get('key')
    return key == API_SECRET

@app.route('/')
def home():
    return jsonify({'status': 'online', 'service': 'WKK YouTube Downloader API'})

@app.route('/info')
def info():
    if not check_key():
        return jsonify({'error': 'Invalid API key'}), 401
    
    url = request.args.get('url')
    if not url:
        return jsonify({'error': 'URL required'}), 400

    try:
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
        
        qualities = []
        seen = set()
        sup = [144, 240, 360, 480, 720, 1080, 1440, 2160, 4320]
        labels = {144:'Very Low',240:'Low',360:'Standard',480:'SD',720:'HD',
                  1080:'Full HD',1440:'2K Quad HD',2160:'4K Ultra HD',4320:'8K Ultra HD'}
        
        for f in info.get('formats', []):
            h = f.get('height', 0)
            if not h or f.get('vcodec') == 'none':
                continue
            for sh in sup:
                if abs(h - sh) <= 15 and sh not in seen:
                    seen.add(sh)
                    qualities.append({
                        'height': sh,
                        'label': labels.get(sh, f'{sh}p'),
                        'filesize': f.get('filesize') or f.get('filesize_approx') or 0
                    })
                    break
        
        qualities.sort(key=lambda x: x['height'])
        
        # Duration formatting
        dur = info.get('duration', 0)
        if dur:
            h_dur = dur // 3600
            m_dur = (dur % 3600) // 60
            s_dur = dur % 60
            duration = f'{h_dur}:{m_dur:02d}:{s_dur:02d}' if h_dur else f'{m_dur}:{s_dur:02d}'
        else:
            duration = '-'
        
        views = info.get('view_count', 0)
        if views >= 1000000:
            view_str = f'{round(views/1000000,1)}M views'
        elif views >= 1000:
            view_str = f'{round(views/1000,1)}K views'
        else:
            view_str = f'{views} views'
        
        return jsonify({
            'success': True,
            'id': info.get('id'),
            'title': info.get('title', 'YouTube Video'),
            'thumbnail': info.get('thumbnail'),
            'duration': duration,
            'view_count': view_str,
            'channel': info.get('uploader') or info.get('channel', 'Unknown'),
            'qualities': qualities,
            'source': 'self_hosted_yt_dlp'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 422

@app.route('/download')
def download():
    if not check_key():
        return jsonify({'error': 'Invalid API key'}), 401
    
    url   = request.args.get('url')
    height = int(request.args.get('height', 720))
    
    if not url:
        return jsonify({'error': 'URL required'}), 400

    try:
        fmt = f'best[ext=mp4][height<={height}]/best[height<={height}][ext=mp4]/best[height<={height}]'
        ydl_opts = {
            'quiet': True,
            'format': fmt,
            'no_warnings': True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            stream_url = info.get('url') or info.get('webpage_url')
        
        if stream_url:
            return redirect(stream_url, 302)
        return jsonify({'error': 'Stream not found'}), 422
    
    except Exception as e:
        return jsonify({'error': str(e)}), 422

@app.route('/audio')
def audio():
    if not check_key():
        return jsonify({'error': 'Invalid API key'}), 401
    
    url = request.args.get('url')
    if not url:
        return jsonify({'error': 'URL required'}), 400

    try:
        ydl_opts = {
            'quiet': True,
            'format': 'bestaudio',
            'no_warnings': True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            stream_url = info.get('url')
        
        if stream_url:
            return redirect(stream_url, 302)
        return jsonify({'error': 'Audio not found'}), 422
    
    except Exception as e:
        return jsonify({'error': str(e)}), 422

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)
