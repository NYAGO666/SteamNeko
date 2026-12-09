"""素材抓取任务线程。

不负责：不含链接解析。
调用方：ui.pages.fetch_page"""

import os

from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from neko.common.net import UA_DESKTOP
from neko.common.net import describe
from neko.services.fetch.music import resolve_netease_cover
from neko.services.fetch.music import resolve_qqmusic_cover
from neko.services.fetch.urls import normalize_bg_url



class FetchWorker(QThread):
    """按 CDN 链接下载 Steam 背景素材（jpg / webm / mp4）。

    链接可以一次粘多个（每行一个），逐个下载到用户选的目录。
    支持 steam.design/#... 预览链接（自动取 # 后的真实地址）。
    用 .part 临时文件写完再改名，取消或失败绝不破坏已有文件。
    """
    log_sig = Signal(str)
    progress_sig = Signal(int, str)   # 百分比, 状态文字
    done_sig = Signal(int, int)       # 成功数, 失败数

    def __init__(self, urls, out_dir):
        super().__init__()
        self.urls = urls
        self.out_dir = out_dir
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        import urllib.parse
        import urllib.request
        ok = fail = 0
        total = len(self.urls)
        for i, url in enumerate(self.urls):
            if self._cancel:
                break
            url = url.strip()
            if not url:
                continue
            tmp = None
            try:
                # 音乐站链接先解析封面（QQ 链接带 #wechat_redirect，不能先走 hash 提取）
                if "music.163.com" in url:
                    self.log_sig.emit("  · 识别到网易云链接，正在提取专辑封面 data-src ...")
                    cover = resolve_netease_cover(url)
                    if not cover:
                        raise RuntimeError("网易云页面里没找到封面 data-src")
                    self.log_sig.emit(f"  · 封面原图：{cover}")
                    url = cover
                elif "y.qq.com" in url:
                    self.log_sig.emit("  · 识别到 QQ 音乐链接，正在提取专辑封面 src ...")
                    cover = resolve_qqmusic_cover(url)
                    if not cover:
                        raise RuntimeError("QQ 音乐页面里没找到封面 src")
                    self.log_sig.emit(f"  · 封面原图：{cover}")
                    url = cover
                else:
                    # steam.design/#<CDN地址> → <CDN地址>；普通链接原样返回
                    normalized = normalize_bg_url(url)
                    if normalized != url:
                        self.log_sig.emit("  · 已从 steam.design 链接提取真实地址")
                        url = normalized
                parsed = urllib.parse.urlparse(url)
                if parsed.scheme not in ("http", "https"):
                    raise RuntimeError("不是 http/https 链接")
                name = os.path.basename(parsed.path)
                ext = os.path.splitext(name)[1].lower()
                # Steam 背景/头像素材常见格式都放行：jpg/jpeg/png/gif/webp/bmp/webm/mp4
                allowed = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".webm", ".mp4")
                if ext not in allowed:
                    raise RuntimeError("不支持的格式：" + (ext or "无扩展名"))
                if not os.path.splitext(name)[0]:
                    name = (parsed.path.rstrip("/").split("/")[-1] or f"steam_bg_{i + 1}") + ext
                dest = os.path.join(self.out_dir, name)
                tmp = dest + ".part"
                self.log_sig.emit(f"[{i + 1}/{total}] 下载 {name} ...")
                req = urllib.request.Request(
                    url, headers={"User-Agent": UA_DESKTOP})
                with urllib.request.urlopen(req, timeout=30) as resp, open(tmp, "wb") as f:
                    length = int(resp.headers.get("Content-Length") or 0)
                    got = 0
                    while True:
                        if self._cancel:
                            raise RuntimeError("已取消")
                        chunk = resp.read(64 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                        got += len(chunk)
                        if length:
                            pct = min(99, int(got * 100 / length))
                            self.progress_sig.emit(
                                int((i + pct / 100.0) * 100 / total), f"{name} {pct}%")
                os.replace(tmp, dest)
                tmp = None
                self.log_sig.emit(f"  ✓ 已保存：{dest}")
                ok += 1
            except Exception as e:
                fail += 1
                if tmp:
                    try:
                        os.remove(tmp)
                    except Exception:
                        pass
                self.log_sig.emit(f"  ✗ 失败：{describe(e)}")
        state = "已取消" if self._cancel else "完成"
        self.progress_sig.emit(0 if self._cancel else 100, state)
        self.done_sig.emit(ok, fail)
