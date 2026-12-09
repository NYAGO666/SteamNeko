"""GIF 压缩任务线程。

不负责：不含编码参数构造。
调用方：ui.pages.gif_page"""

from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from neko.media.ffmpeg.args import build_gif_args
from neko.media.ffmpeg.run import parse_progress
from neko.media.ffmpeg.run import run_ffmpeg



class GifWorker(QThread):
    """GIF 工具：压缩 GIF 或视频转 GIF，尺寸原样，实时进度。"""
    log_sig = Signal(str)
    progress_sig = Signal(int, str)
    done_sig = Signal(str, str)

    def __init__(self, src_path, output, fps, colors, duration):
        super().__init__()
        self.src_path = src_path
        self.output = output
        self.fps = fps
        self.colors = colors
        self.duration = duration
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            args = build_gif_args(self.src_path, self.output, self.fps, self.colors)
            self.log_sig.emit("开始处理（保持原始尺寸，不缩放）...")

            def on_progress(line):
                us, frame = parse_progress(line)
                if self.duration > 0 and us is not None:
                    pct = min(100, int(us / 1_000_000 / self.duration * 100))
                    self.progress_sig.emit(pct, f"{pct}%")
                elif frame is not None:
                    self.progress_sig.emit(0, f"已处理 {frame} 帧")

            rc, err = run_ffmpeg(args, lambda: self._cancelled, on_progress)
            if self._cancelled:
                raise RuntimeError("已取消")
            if rc != 0:
                raise RuntimeError("转换失败：" + err)
            self.progress_sig.emit(100, "100%")
            self.done_sig.emit(self.output, "")
        except Exception as e:
            self.done_sig.emit("", str(e))
