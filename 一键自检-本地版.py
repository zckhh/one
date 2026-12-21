#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
影视源一键自检工具 - 本地版
================================================
解决浏览器 CORS 限制：贴配置网址后，由本机 Python 直连下载配置内容，
再交给网页做检测。下载走本地请求，不受浏览器跨域限制。

用法：
  1. 确保本机安装了 Python 3 和 requests（没有就先跑：pip install requests）
  2. 双击本文件（或命令行运行：python 一键自检-本地版.py）
  3. 浏览器会自动打开 http://127.0.0.1:8765
  4. 把配置网址或源码粘进去，点「一键自检」
  5. 用完在黑色命令行窗口按 Ctrl+C 关闭即可

注意：本脚本要和「一键自检工具.html」放在同一个文件夹。
"""
import http.server
import urllib.parse
import webbrowser
import threading
import sys
import os
import re
import warnings

try:
    import requests
    requests.packages.urllib3.disable_warnings()
except ImportError:
    print("缺少 requests 库，正在尝试安装…")
    os.system(f"{sys.executable} -m pip install requests")
    try:
        import requests
        requests.packages.urllib3.disable_warnings()
    except ImportError:
        input("requests 安装失败，请手动运行：pip install requests\n按回车退出...")
        sys.exit(1)

PORT = 8765
BASE = os.path.dirname(os.path.abspath(__file__))
HTML_PATH = os.path.join(BASE, "一键自检工具.html")
UA = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 12) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120 Mobile Safari/537.36"
}

def fetch_config(url):
    """本机直连下载配置内容，返回纯文本。requests 自动处理 gzip / 跳转 / 编码。"""
    if not re.match(r"^https?://", url, re.I):
        raise ValueError("不是有效的 http(s) 地址")
    resp = requests.get(url, headers=UA, timeout=20, allow_redirects=True, verify=False)
    resp.raise_for_status()
    raw = resp.content
    # 尝试常见编码，优先 utf-8
    for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass  # 静默，不刷屏

    def _send(self, code, body, ctype):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)

        # 直连下载接口：?url=xxx -> 返回配置纯文本
        if parsed.path == "/api/fetch":
            qs = urllib.parse.parse_qs(parsed.query)
            url = qs.get("url", [""])[0]
            try:
                text = fetch_config(url)
                self._send(200, text, "text/plain; charset=utf-8")
            except Exception as e:
                self._send(502, "FETCH_ERROR: " + str(e), "text/plain; charset=utf-8")
            return

        # 主页：读取 HTML，把「本地直连」注入到代理列表第一位
        if not os.path.exists(HTML_PATH):
            self._send(500,
                       "<h3>找不到 一键自检工具.html</h3>"
                       "<p>请把本脚本和 一键自检工具.html 放在同一个文件夹。</p>",
                       "text/html; charset=utf-8")
            return
        with open(HTML_PATH, encoding="utf-8") as f:
            html = f.read()

        # 把原来的「直连」代理替换为走本地 /api/fetch（同源，无 CORS 问题）
        old = "{name:'直连', build:u=>u},"
        new = "{name:'本地直连', build:u=>'/api/fetch?url='+encodeURIComponent(u)},"
        if old in html:
            html = html.replace(old, new, 1)
        # 顶部加一条提示
        html = html.replace(
            "<h1>影视源一键自检工具</h1>",
            "<h1>影视源一键自检工具 <span style=\"font-size:13px;color:var(--ok)\">· 本地版（贴网址可自动下载）</span></h1>",
            1)

        self._send(200, html, "text/html; charset=utf-8")

def main():
    # 端口被占用时提示
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError as e:
        print(f"端口 {PORT} 被占用：{e}")
        print("可能工具已经在运行，直接打开 http://127.0.0.1:%d 即可。" % PORT)
        input("按回车退出...")
        return

    url = f"http://127.0.0.1:{PORT}"
    print("=" * 56)
    print("  影视源一键自检工具 - 本地版已启动")
    print("=" * 56)
    print(f"  请在浏览器打开： {url}")
    print("  贴配置网址 → 自动下载 → 检测；贴源码也照常支持")
    print("  关闭：在此窗口按 Ctrl+C")
    print("=" * 56)

    # 自动打开浏览器（失败不影响使用）
    try:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    except Exception:
        pass

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已关闭。")
        server.shutdown()

if __name__ == "__main__":
    main()
