"""neko/ui/pages/gif_page.py"""

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import QGroupBox
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QLineEdit
from PySide6.QtWidgets import QMessageBox
from PySide6.QtWidgets import QProgressBar
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QSpinBox
from PySide6.QtWidgets import QTextEdit
from PySide6.QtWidgets import QVBoxLayout

from neko.ui.widgets.dropzone import DropZone
from PySide6.QtWidgets import QWidget

from neko.common.format import human_size
from neko.jobs.gif_job import GifWorker
from neko.media.ffmpeg.probe import probe_media
from neko.ui.paths import default_output_dir


class GifPageMixin:
    """压缩/转换页。

    不负责：不构造 ffmpeg 参数
    """

    def _build_gif_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 8, 0, 0)

        row = QHBoxLayout()
        left = QGroupBox("GIF 压缩 / 转换")
        ll = QVBoxLayout(left)

        self.gif_drop = DropZone(
            "把 GIF 或视频拖进来，或点下方按钮选择\n\n"
            "GIF → 压缩体积    ·    MP4 / WEBM / MKV / MOV → 转成 GIF\n"
            "输出尺寸与输入完全一致，不缩放")
        self.gif_drop.setAlignment(Qt.AlignCenter)
        self.gif_drop.setWordWrap(True)
        self.gif_drop.setMinimumHeight(180)
        # 边框由 DropZone 自己画（Qt 的虚线不跟随圆角），这里只留字号和内边距
        self.gif_drop.setStyleSheet(
            "QLabel { background:transparent; color:#a9c4dc; "
            "font-size:11pt; padding:22px; }")
        ll.addWidget(self.gif_drop)

        self.btn_gif_open = QPushButton("选择 GIF / 视频文件...")
        self.btn_gif_open.clicked.connect(self.choose_gif_file)
        ll.addWidget(self.btn_gif_open)

        self.gif_info = QLabel("未选择文件")
        self.gif_info.setWordWrap(True)
        self.gif_info.setStyleSheet("color:#666;")
        ll.addWidget(self.gif_info)

        self.gif_progress = QProgressBar()
        self.gif_progress.setValue(0)
        ll.addWidget(self.gif_progress)
        self.gif_progress_label = QLabel("等待开始")
        self.gif_progress_label.setStyleSheet("color:#666; font-size:9pt;")
        ll.addWidget(self.gif_progress_label)

        btn_row = QHBoxLayout()
        self.btn_gif_start = QPushButton("开始压缩 / 转换")
        self.btn_gif_start.setEnabled(False)
        self.btn_gif_start.setStyleSheet("padding:8px; font-weight:bold;")
        self.btn_gif_start.clicked.connect(self.do_gif)
        btn_row.addWidget(self.btn_gif_start)
        self.btn_gif_cancel = QPushButton("取消")
        self.btn_gif_cancel.setEnabled(False)
        self.btn_gif_cancel.clicked.connect(self.cancel_worker)
        btn_row.addWidget(self.btn_gif_cancel)
        ll.addLayout(btn_row)
        row.addWidget(left, 1)

        right = QGroupBox("参数")
        right.setFixedWidth(290)
        rl = QVBoxLayout(right)

        rl.addWidget(QLabel("目标帧率"))
        self.fps_combo = QComboBox()
        self.fps_combo.addItems(["保持原帧率", "30 fps", "24 fps", "20 fps", "15 fps", "12 fps", "10 fps"])
        self.fps_combo.setCurrentText("15 fps")
        rl.addWidget(self.fps_combo)
        rl.addWidget(QLabel("帧率越低体积越小，15fps 通常够用。"))

        rl.addWidget(QLabel("调色板颜色数"))
        self.colors_spin = QSpinBox()
        self.colors_spin.setRange(2, 256)
        self.colors_spin.setValue(128)
        self.colors_spin.setSuffix(" 色")
        rl.addWidget(self.colors_spin)
        rl.addWidget(QLabel("GIF 最多 256 色；降到 128 肉眼差别不大。"))

        rl.addWidget(QLabel("输出目录"))
        od_row = QHBoxLayout()
        self.gif_out = QLineEdit()
        self.gif_out.setPlaceholderText("默认：桌面/艺术作品（留空也用它）")
        od_row.addWidget(self.gif_out)
        btn_gif_od = QPushButton("...")
        btn_gif_od.setMaximumWidth(32)
        btn_gif_od.setToolTip("选择输出目录")
        btn_gif_od.clicked.connect(self.choose_gif_outdir)
        od_row.addWidget(btn_gif_od)
        rl.addLayout(od_row)
        #self.gif_name_hint = QLabel("文件名自动生成，加 _compressed / _converted 后缀")
        #self.gif_name_hint.setWordWrap(True)
        #self.gif_name_hint.setStyleSheet("color:#888; font-size:9pt;")
        #rl.addWidget(self.gif_name_hint)

        tip = QLabel("提示：长视频按原帧率转 GIF 会非常大，\n始终建议用动态立绘+静态背景,\n双动态会很难压缩到5MB以内")
        tip.setWordWrap(True)
        tip.setStyleSheet("color:#888; font-size:9pt;")
        rl.addWidget(tip)
        rl.addStretch()
        row.addWidget(right, 0)
        lay.addLayout(row, 1)

        self.gif_log = QTextEdit()
        self.gif_log.setReadOnly(True)
        self.gif_log.setStyleSheet(
            "QTextEdit { background:#0d1117; color:#c9d1d9; "
            "font-family:Consolas; font-size:9pt; }")
        log_g = QGroupBox("运行日志")
        log_l = QVBoxLayout(log_g)
        log_l.addWidget(self.gif_log)
        lay.addWidget(log_g)
        return page

    def gif_log_append(self, msg):
        self.gif_log.append(str(msg))

    def choose_gif_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择 GIF 或视频", "",
            "媒体文件 (*.gif *.mp4 *.webm *.mkv *.mov);;"
            "所有文件 (*.*)")
        if path:
            self.load_gif_source(path)

    def choose_gif_outdir(self):
        d = QFileDialog.getExistingDirectory(self, "选择 GIF 输出目录")
        if d:
            self.gif_out.setText(d)

    # ------------------------------------------------------------ GIF 页 ------
    def load_gif_source(self, path):
        try:
            w, h, duration = probe_media(path)
        except Exception as e:
            QMessageBox.critical(self, "打不开文件", str(e))
            return
        self.gif_src = path
        self.gif_duration = duration
        src_kb = os.path.getsize(path)
        # 载入后立刻把拖放区换成「已载入」状态，用户一眼能看出文件进来了
        self.gif_drop.setText(
            f"✓ 已载入：{os.path.basename(path)}\n\n"
            f"{w}×{h}  ·  {duration:.1f}s  ·  {human_size(src_kb)}\n\n"
            f"点下方「开始压缩 / 转换」处理，或重新拖入替换")
        self.gif_drop.setStyleSheet(
            "QLabel { background:#162a20; color:#9fe0b0; border:2px solid #3d9960; "
            "border-radius:6px; font-size:11pt; padding:20px; }")
        self.gif_info.setText(
            f"{os.path.basename(path)}\n{w}×{h}  ·  {duration:.1f}s  ·  原体积 {human_size(src_kb)}")
        ext = os.path.splitext(path)[1].lower()
        suffix = "_converted.gif" if ext != ".gif" else "_compressed.gif"
        self.gif_out_name = os.path.splitext(os.path.basename(path))[0] + suffix
        # 输出目录不再跟随素材所在目录，保持统一的「桌面/艺术作品」。
        self.gif_progress.setValue(0)
        self.gif_progress_label.setText("等待开始")
        self.gif_log.append("=" * 58)
        self.gif_log.append(f"已加载：{path}  ({w}×{h}, {duration:.1f}s, {human_size(src_kb)})")
        self.gif_log.append("输出尺寸保持原样，不做任何缩放。")
        self.btn_gif_start.setEnabled(True)

    def do_gif(self):
        if not getattr(self, "gif_src", None):
            QMessageBox.warning(self, "还没选文件", "请先拖入 GIF 或视频。")
            return
        if self.worker is not None and self.worker.isRunning():
            QMessageBox.warning(self, "正在处理", "上一任务还没完成，请稍候。")
            return

        fps_text = self.fps_combo.currentText()
        fps = 0 if fps_text == "保持原帧率" else int(fps_text.split()[0])
        colors = self.colors_spin.value()
        outdir = self.gif_out.text().strip() or default_output_dir()
        self.gif_out.setText(outdir)
        output = os.path.join(outdir, self.gif_out_name)
        if not os.path.isdir(outdir):
            QMessageBox.warning(self, "输出目录不存在", "请选择有效的输出目录。")
            return

        self.gif_progress.setValue(0)
        self.gif_progress_label.setText("准备中...")
        self.btn_gif_start.setEnabled(False)
        self.btn_gif_cancel.setEnabled(True)

        self.worker = GifWorker(self.gif_src, output, fps, colors, self.gif_duration)
        self.worker.log_sig.connect(self.gif_log_append)
        self.worker.progress_sig.connect(self.on_gif_progress)
        self.worker.done_sig.connect(self.on_gif_done)
        self.worker.start()

    def on_gif_progress(self, pct, text):
        self.gif_progress.setValue(pct)
        self.gif_progress_label.setText(text)

    def on_gif_done(self, output, err):
        self.btn_gif_start.setEnabled(True)
        self.btn_gif_cancel.setEnabled(False)
        if err:
            self.gif_log.append("处理失败：" + err)
            QMessageBox.critical(self, "处理失败", err)
            return
        src_kb = os.path.getsize(self.gif_src)
        out_kb = os.path.getsize(output)
        ratio = (1 - out_kb / src_kb) * 100 if src_kb else 0
        if ratio >= 0:
            change = f"缩小 {ratio:.0f}%"
        else:
            change = f"增大 {abs(ratio):.0f}%（视频转 GIF 且尺寸不缩时常见）"
        self.gif_progress.setValue(100)
        self.gif_progress_label.setText("完成")
        self.gif_log.append(f"完成：{human_size(src_kb)} → {human_size(out_kb)}（{change}）")
        self.gif_log.append("输出：" + output)
        QMessageBox.information(
            self, "转换完成",
            f"{human_size(src_kb)} → {human_size(out_kb)}（{change}）\n\n{output}")
