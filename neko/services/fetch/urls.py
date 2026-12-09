"""背景素材链接归一化。

不负责：不下载。
调用方：ui.pages.fetch_page"""





# ------------------------------------------------------------ 获取 Steam 背景 ----
def normalize_bg_url(raw):
    """把 steam.design 预览链接还原成可直接下载的图片/视频链接。

    steam.design 用 hash 路由：https://steam.design/#<真实CDN地址>
    它的 JS 里 `Nn = () => window.location.hash.slice(1)`，取 # 后面整段当图片 URL。
    所以只要把 # 后面那段取出来即可；普通 CDN 链接原样返回。
    兼容：整个 steam.design 链接 / 只粘 # 后面那段 / 带 URL 编码的情况。
    """
    import urllib.parse
    s = (raw or "").strip()
    if not s:
        return ""
    # 去掉首尾空白后，若含 #，取 # 之后的部分（steam.design 的 hash 路由）
    if "#" in s:
        tail = s.split("#", 1)[1].strip()
        # 可能被浏览器 URL 编码过，解码一次
        tail = urllib.parse.unquote(tail).strip()
        if tail.lower().startswith(("http://", "https://")):
            return tail
    return s
