"""neko/ui/pages/upload_page.py"""

import os

from PySide6.QtCore import QTimer
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup
from PySide6.QtWidgets import QCheckBox
from PySide6.QtWidgets import QComboBox
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import QGroupBox
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QLineEdit
from PySide6.QtWidgets import QListWidget
from PySide6.QtWidgets import QListWidgetItem
from PySide6.QtWidgets import QMessageBox
from PySide6.QtWidgets import QPlainTextEdit
from PySide6.QtWidgets import QProgressBar
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QRadioButton
from PySide6.QtWidgets import QSlider
from PySide6.QtWidgets import QStackedWidget
from PySide6.QtWidgets import QTextEdit
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from neko.services.workshop.constants import UPLOAD_EXTS
from neko.services.workshop.uploaders import UploadWorker
from neko.ui.widgets.guide_preview import GuidePreview


class UploadPageMixin:
    """上传文件列表页。

    不负责：不实现指南动画与 selenium 流程
    """

    def _build_upload_page(self):
        """模块五：上传页 —— 先选「上传艺术作品 / 上传创意工坊」，再进对应界面。"""
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 8, 0, 0)

        # 子级页面栈：0=类型选择，1=上传工作区
        self.upload_substack = QStackedWidget()
        lay.addWidget(self.upload_substack)

        # ---- 第 1 页：上传类型选择 ----
        choice = QWidget()
        cl = QVBoxLayout(choice)
        cl.setContentsMargins(60, 40, 60, 40)
        cl.setSpacing(10)
        cl.addStretch()

        choice_title = QLabel("选择要上传到的位置")
        choice_title.setAlignment(Qt.AlignCenter)
        choice_title.setStyleSheet("font-size:17pt; font-weight:bold; color:#c9d1d9;")
        cl.addWidget(choice_title)
        choice_sub = QLabel("两种上传方式对应 Steam 上不同的展柜，请选择一种：")
        choice_sub.setAlignment(Qt.AlignCenter)
        choice_sub.setStyleSheet("color:#8fa8bd; font-size:10pt;")
        cl.addWidget(choice_sub)
        cl.addSpacing(18)

        # 艺术作品按钮 + 描述
        self.btn_upload_art = QPushButton("上传艺术作品")
        self.btn_upload_art.setFixedHeight(46)
        self.btn_upload_art.setStyleSheet(
            "QPushButton { font-size:12pt; font-weight:bold; padding:8px; "
            "background:#1b2838; color:#fff; border:1px solid #3d6c8c; border-radius:6px; }"
            "QPushButton:hover { background:#2a475e; border-color:#66a3d2; }")
        self.btn_upload_art.clicked.connect(lambda: self.enter_upload_mode("art"))
        cl.addWidget(self.btn_upload_art)
        art_desc = QLabel("常见于 steam 主页大背景图，用于「艺术展柜」、「精选艺术展柜」")
        art_desc.setAlignment(Qt.AlignCenter)
        art_desc.setWordWrap(True)
        art_desc.setStyleSheet("color:#8fa8bd; font-size:9pt; margin-bottom:12px;")
        cl.addWidget(art_desc)
        cl.addSpacing(14)

        # 创意工坊按钮 + 描述
        self.btn_upload_workshop = QPushButton("上传创意工坊")
        self.btn_upload_workshop.setFixedHeight(46)
        self.btn_upload_workshop.setStyleSheet(
            "QPushButton { font-size:12pt; font-weight:bold; padding:8px; "
            "background:#1b2838; color:#fff; border:1px solid #3d6c8c; border-radius:6px; }"
            "QPushButton:hover { background:#2a475e; border-color:#66a3d2; }")
        self.btn_upload_workshop.clicked.connect(lambda: self.enter_upload_mode("workshop"))
        cl.addWidget(self.btn_upload_workshop)
        ws_desc = QLabel("常见于切割为五份的 gif 动图，用于「我的创意工坊展柜」")
        ws_desc.setAlignment(Qt.AlignCenter)
        ws_desc.setWordWrap(True)
        ws_desc.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        cl.addWidget(ws_desc)
        cl.addSpacing(14)

        # 上传指南按钮 + 描述
        self.btn_upload_guide = QPushButton("上传指南")
        self.btn_upload_guide.setFixedHeight(46)
        self.btn_upload_guide.setStyleSheet(
            "QPushButton { font-size:12pt; font-weight:bold; padding:8px; "
            "background:#1b2838; color:#fff; border:1px solid #3d6c8c; border-radius:6px; }"
            "QPushButton:hover { background:#2a475e; border-color:#66a3d2; }")
        self.btn_upload_guide.clicked.connect(self.enter_guide_page)
        cl.addWidget(self.btn_upload_guide)
        guide_desc = QLabel("常见于一些音乐专辑的美化，用于「收藏的指南展柜」、「我的指南展柜」")
        guide_desc.setAlignment(Qt.AlignCenter)
        guide_desc.setWordWrap(True)
        guide_desc.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        cl.addWidget(guide_desc)

        cl.addStretch()
        self.upload_substack.addWidget(choice)

        # ---- 第 2 页：上传工作区（两种模式共用控件，按 upload_kind 切换行为） ----
        work = QWidget()
        wl = QVBoxLayout(work)
        wl.setContentsMargins(0, 0, 0, 0)

        topbar = QHBoxLayout()
        self.btn_upload_back = QPushButton("← 返回重选")
        self.btn_upload_back.setFixedWidth(100)
        self.btn_upload_back.clicked.connect(self.back_to_upload_choice)
        topbar.addWidget(self.btn_upload_back)
        self.upload_mode_label = QLabel("")
        self.upload_mode_label.setStyleSheet("font-weight:bold; color:#66a3d2; font-size:10pt;")
        topbar.addWidget(self.upload_mode_label)
        topbar.addStretch()
        wl.addLayout(topbar)

        main_row = QHBoxLayout()
        left_g = QGroupBox("待上传文件")
        lv = QVBoxLayout(left_g)
        lv.setContentsMargins(6, 6, 6, 6)

        # 拖放提示（窗口本身 acceptDrops，这里只是视觉说明）
        drop_hint = QLabel("把已切好的 GIF / 图片拖进窗口，或点下方按钮选择（可多选）")
        drop_hint.setStyleSheet("color:#8fa8bd; font-size:9pt; padding:4px;")
        lv.addWidget(drop_hint)

        self.upload_list = QListWidget()
        self.upload_list.setStyleSheet(
            "QListWidget { background:#0d1117; color:#c9d1d9; "
            "font-family:Consolas; font-size:9pt; border:1px solid #365264; border-radius:4px; }")
        lv.addWidget(self.upload_list, 1)

        list_btn_row = QHBoxLayout()
        self.btn_upload_add = QPushButton("选择文件...")
        self.btn_upload_add.clicked.connect(self.choose_upload_files)
        self.btn_upload_remove = QPushButton("移除选中")
        self.btn_upload_remove.clicked.connect(self.remove_upload_file)
        self.btn_upload_clear = QPushButton("清空")
        self.btn_upload_clear.clicked.connect(self.clear_upload_files)
        for b in (self.btn_upload_add, self.btn_upload_remove, self.btn_upload_clear):
            list_btn_row.addWidget(b)
        lv.addLayout(list_btn_row)
        self.upload_count = QLabel("共 0 个文件")
        self.upload_count.setStyleSheet("color:#666; font-size:9pt;")
        lv.addWidget(self.upload_count)
        main_row.addWidget(left_g, 1)

        right_g = QGroupBox("上传设置")
        right_g.setFixedWidth(300)
        rv = QVBoxLayout(right_g)

        rv.addWidget(QLabel("浏览器"))
        self.upload_browser = QComboBox()
        self.upload_browser.addItems(["Edge", "Chrome"])
        rv.addWidget(self.upload_browser)

        self.upload_prefix_label = QLabel("标题前缀")
        rv.addWidget(self.upload_prefix_label)
        self.upload_prefix = QLineEdit()
        self.upload_prefix.setText("output_gif")
        self.upload_prefix.setPlaceholderText("每个文件标题 = 前缀_1、前缀_2 …")
        rv.addWidget(self.upload_prefix)

        self.upload_hint = QLabel("")
        self.upload_hint.setWordWrap(True)
        self.upload_hint.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        rv.addWidget(self.upload_hint)

        rv.addStretch()
        self.upload_progress = QProgressBar()
        self.upload_progress.setValue(0)
        rv.addWidget(self.upload_progress)
        self.upload_progress_label = QLabel("等待开始")
        self.upload_progress_label.setStyleSheet("color:#666; font-size:9pt;")
        rv.addWidget(self.upload_progress_label)

        self.btn_upload_start = QPushButton("登录并上传")
        self.btn_upload_start.setEnabled(False)
        self.btn_upload_start.setStyleSheet(
            "QPushButton { padding:8px; font-weight:bold; background:#0f766e; color:white; "
            "border:1px solid #0c5f58; }"
            "QPushButton:disabled { background:#e2e8f0; color:#94a3b8; border-color:#cbd5e1; }")
        self.btn_upload_start.clicked.connect(self.do_upload)
        rv.addWidget(self.btn_upload_start)
        self.btn_upload_cancel = QPushButton("取消")
        self.btn_upload_cancel.setEnabled(False)
        self.btn_upload_cancel.clicked.connect(self.cancel_upload)
        rv.addWidget(self.btn_upload_cancel)
        main_row.addWidget(right_g, 0)
        wl.addLayout(main_row, 1)

        self.upload_log = QTextEdit()
        self.upload_log.setReadOnly(True)
        self.upload_log.setStyleSheet(
            "QTextEdit { background:#0d1117; color:#c9d1d9; "
            "font-family:Consolas; font-size:9pt; }")
        log_g = QGroupBox("运行日志")
        log_l = QVBoxLayout(log_g)
        log_l.addWidget(self.upload_log)
        wl.addWidget(log_g)

        self.upload_substack.addWidget(work)

        # ---- 第 3 页：上传指南（生成旋转 GIF + 预留上传入口） ----
        guide = QWidget()
        gl = QVBoxLayout(guide)
        gl.setContentsMargins(0, 0, 0, 0)

        gtop = QHBoxLayout()
        btn_guide_back = QPushButton("← 返回重选")
        btn_guide_back.setFixedWidth(100)
        btn_guide_back.clicked.connect(self.back_to_upload_choice)
        gtop.addWidget(btn_guide_back)
        gtop.addWidget(QLabel("当前：上传指南（用于「我的指南展柜」、「收藏的展柜」）"))
        gtop.addStretch()
        gl.addLayout(gtop)

        grow = QHBoxLayout()
        left_g = QGroupBox("预览与模板")
        left_g.setFixedWidth(400)          # 预览区只占固定窄列，剩余空间全给右侧信息区
        lv = QVBoxLayout(left_g)
        lv.setContentsMargins(8, 8, 8, 8)
        self.guide_preview = GuidePreview()
        self.guide_preview.panRequested.connect(self.on_guide_pan)
        self.guide_preview.zoomRequested.connect(self.on_guide_wheel_zoom)
        self.guide_preview.dragFinished.connect(self.on_guide_drag_finished)
        lv.addWidget(self.guide_preview, 0, Qt.AlignCenter)

        # 取景操作提示 + 实时状态（拖动定位 / 滚轮缩放后的构图）—— 两个模板都用
        hint = QLabel("拖动定位 · 滚轮缩放 · 滑块微调")
        hint.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        lv.addWidget(hint)
        self.guide_view_label = QLabel("水平 0% · 垂直 0% · 放大 1.0×")
        self.guide_view_label.setStyleSheet("color:#c7d6e5; font-size:9pt;")
        lv.addWidget(self.guide_view_label)
        self.guide_common_view = [hint, self.guide_view_label]   # 两个模板都显示

        src_row = QHBoxLayout()
        self.btn_guide_pick = QPushButton("上传图片...")
        self.btn_guide_pick.clicked.connect(self.choose_guide_source)
        src_row.addWidget(self.btn_guide_pick)
        self.guide_source_label = QLabel("未选择图片")
        self.guide_source_label.setWordWrap(True)
        self.guide_source_label.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        src_row.addWidget(self.guide_source_label, 1)
        lv.addLayout(src_row)

        tpl_row = QHBoxLayout()
        tpl_row.addWidget(QLabel("模板"))
        self.guide_template = QComboBox()
        self.guide_template.addItems([
            "唱片旋转（圆形黑胶，匀速旋转）",
            "CD播放（封面静止 + 唱片旋转）",
        ])
        self.guide_template.currentIndexChanged.connect(self.on_guide_template_changed)
        tpl_row.addWidget(self.guide_template, 1)
        lv.addLayout(tpl_row)

        # 背景色：花盘选色（默认黑）+ 透明底开关，两个模板共用
        bg_row = QHBoxLayout()
        bg_row.addWidget(QLabel("背景色"))
        self.btn_guide_bg_color = QPushButton()
        self.btn_guide_bg_color.setFixedWidth(46)
        self.btn_guide_bg_color.setToolTip("点击打开颜色花盘选择模板背景色")
        self.btn_guide_bg_color.clicked.connect(self.choose_guide_bg_color)
        self._sync_bg_color_button()
        bg_row.addWidget(self.btn_guide_bg_color)
        self.guide_bg_transparent_cb = QCheckBox("透明底")
        self.guide_bg_transparent_cb.setToolTip("背景真正透明，导出 GIF 末字节写 0x21")
        self.guide_bg_transparent_cb.stateChanged.connect(self.on_guide_bg_changed)
        bg_row.addWidget(self.guide_bg_transparent_cb)
        bg_row.addStretch()
        lv.addLayout(bg_row)

        # CD播放专用：上传唱片中心标签贴图（不传则默认用专辑封面图）
        cd_label_row = QHBoxLayout()
        self.btn_cd_label = QPushButton("上传唱片贴图...")
        self.btn_cd_label.setFixedWidth(118)
        self.btn_cd_label.clicked.connect(self.choose_cd_label)
        cd_label_row.addWidget(self.btn_cd_label)
        self.cd_label_status = QLabel("默认用专辑封面图")
        self.cd_label_status.setWordWrap(True)
        self.cd_label_status.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        cd_label_row.addWidget(self.cd_label_status, 1)
        lv.addLayout(cd_label_row)
        # CD播放专用：选择当前要调整取景的对象（封面 / 唱片）
        target_row = QHBoxLayout()
        target_label = QLabel("调整对象")
        target_row.addWidget(target_label)
        self.guide_target_group = QButtonGroup(self)
        self.guide_target_cover = QRadioButton("封面")
        self.guide_target_disc = QRadioButton("唱片")
        self.guide_target_disc.setChecked(True)
        self.guide_target_group.addButton(self.guide_target_cover, 0)
        self.guide_target_group.addButton(self.guide_target_disc, 1)
        self.guide_target_group.idClicked.connect(self.on_guide_target_changed)
        target_row.addWidget(self.guide_target_cover)
        target_row.addWidget(self.guide_target_disc)
        target_row.addStretch()
        lv.addLayout(target_row)
        self.guide_target_row_widgets = [
            self.guide_target_cover, self.guide_target_disc]

        self.guide_cd_only = [self.btn_cd_label, self.cd_label_status,
                              target_label] + self.guide_target_row_widgets  # 仅「CD播放」显示
        for w in self.guide_cd_only:
            w.hide()
        # target_row 是布局不是控件，单独记下来控制显隐
        self.guide_target_row = target_row

        hole_row = QHBoxLayout()
        self.guide_hole = QCheckBox("中心轴孔")
        self.guide_hole.setChecked(False)     # 默认关：纯圆形图片旋转
        self.guide_hole.stateChanged.connect(
            lambda *_: (self.refresh_guide_disc(), self.rebuild_guide_preview()))
        self.guide_spin_only = [self.guide_hole]   # 只有「中心轴孔」仅旋转模板显示
        hole_row.addWidget(self.guide_hole)
        # 预览旋转开关：默认不勾，唱片静止；勾上才开始转
        self.guide_spin = QCheckBox("预览旋转")
        self.guide_spin.setChecked(False)
        self.guide_spin.setToolTip("勾选后唱片才会在预览窗里旋转，导出不受影响")
        self.guide_spin.stateChanged.connect(
            lambda *_: self.guide_preview.set_auto_play(self.guide_spin.isChecked()))
        hole_row.addWidget(self.guide_spin)
        hole_row.addStretch()
        lv.addLayout(hole_row)

        speed_row = QHBoxLayout()
        speed_row.addWidget(QLabel("旋转速度"))
        self.guide_speed = QSlider(Qt.Horizontal)
        self.guide_speed.setRange(20, 200)      # 2.0 ~ 20.0 秒/圈
        self.guide_speed.setValue(50)           # 默认 5 秒/圈，与参考样图一致
        self.guide_speed_label = QLabel("5.0 秒/圈")
        self.guide_speed_label.setFixedWidth(88)
        speed_row.addWidget(self.guide_speed, 1)
        speed_row.addWidget(self.guide_speed_label)
        lv.addLayout(speed_row)

        self.guide_speed_debounce = QTimer(self)
        self.guide_speed_debounce.setSingleShot(True)
        self.guide_speed_debounce.timeout.connect(self.apply_guide_speed)
        self.guide_speed.valueChanged.connect(self.on_guide_speed_changed)

        zoom_row = QHBoxLayout()
        zoom_label = QLabel("画面缩放")
        zoom_row.addWidget(zoom_label)
        self.guide_zoom_slider = QSlider(Qt.Horizontal)
        self.guide_zoom_slider.setRange(100, 400)     # 1.0× ~ 4.0×
        self.guide_zoom_slider.setValue(100)
        self.guide_zoom_slider.valueChanged.connect(self.on_guide_zoom_slider)
        self.guide_hd_debounce = QTimer(self)
        self.guide_hd_debounce.setSingleShot(True)
        self.guide_hd_debounce.timeout.connect(self._rebuild_guide_hd)
        zoom_row.addWidget(self.guide_zoom_slider, 1)
        self.guide_zoom_label = QLabel("1.0×")
        self.guide_zoom_label.setFixedWidth(42)
        zoom_row.addWidget(self.guide_zoom_label)
        lv.addLayout(zoom_row)

        self.btn_guide_reset_view = QPushButton("重置构图")
        self.btn_guide_reset_view.clicked.connect(self.reset_guide_view)
        lv.addWidget(self.btn_guide_reset_view)
        # 缩放/重置两个模板都用（CD播放下作用于当前选中的封面/唱片）
        self.guide_common_view += [zoom_label, self.guide_zoom_slider,
                                   self.guide_zoom_label, self.btn_guide_reset_view]

        # 导出目录：默认桌面/艺术作品，用户可改
        gdir_row = QHBoxLayout()
        gdir_row.addWidget(QLabel("导出目录"))
        self.guide_out = QLineEdit()
        self.guide_out.setPlaceholderText("默认：桌面/艺术作品（留空也用它）")
        gdir_row.addWidget(self.guide_out, 1)
        btn_gdir = QPushButton("选择...")
        btn_gdir.clicked.connect(self.choose_guide_outdir)
        gdir_row.addWidget(btn_gdir)
        lv.addLayout(gdir_row)

        self.btn_guide_export = QPushButton("导出 160×160 GIF")
        self.btn_guide_export.clicked.connect(self.export_guide_gif)
        lv.addWidget(self.btn_guide_export)
        self.guide_status = QLabel("")
        self.guide_status.setWordWrap(True)
        self.guide_status.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        lv.addWidget(self.guide_status)
        # 比例对调：左侧只按 328px 预览窗的内容宽度占位，右侧吃掉剩余空间
        grow.addWidget(left_g, 0)

        right_g = QGroupBox("指南信息")
        rv = QVBoxLayout(right_g)
        rv.addWidget(QLabel("输入你的指南标题"))
        self.guide_title = QLineEdit()
        self.guide_title.setPlaceholderText("指南展柜里显示的标题")
        rv.addWidget(self.guide_title)
        rv.addSpacing(8)

        rv.addWidget(QLabel("选择图片"))
        pick_row = QHBoxLayout()
        # 三组统一「标签 + 按钮」结构：选择图片用空标签占位，三颗按钮才能落在同一水平线

        def _caption(text):
            lab = QLabel(text)
            lab.setAlignment(Qt.AlignCenter)
            lab.setStyleSheet("color:#8fa8bd; font-size:9pt;")
            return lab

        pick_box = QVBoxLayout()
        pick_box.setSpacing(2)
        pick_box.addWidget(_caption(""))
        self.btn_guide_pick_gif = QPushButton("选择图片...")
        self.btn_guide_pick_gif.setFixedWidth(110)
        self.btn_guide_pick_gif.clicked.connect(self.choose_guide_gif)
        pick_box.addWidget(self.btn_guide_pick_gif)
        pick_row.addLayout(pick_box)
        pick_row.addStretch()   # 选择图片靠左，花体字库与预设模板被推到右边
        # 花体字库：默认浏览器打开 yaytext.com
        fancy_box = QVBoxLayout()
        fancy_box.setSpacing(2)
        fancy_box.addWidget(_caption("花体字"))
        self.btn_fancy_fonts = QPushButton("花体字库")
        self.btn_fancy_fonts.setToolTip("用默认浏览器打开 yaytext.com 生成花体字")
        self.btn_fancy_fonts.clicked.connect(self.open_fancy_fonts)
        fancy_box.addWidget(self.btn_fancy_fonts)
        pick_row.addLayout(fancy_box)
        # 预设模板：弹出管理窗口
        tpl_box = QVBoxLayout()
        tpl_box.setSpacing(2)
        tpl_box.addWidget(_caption("预设模板"))
        self.btn_text_templates = QPushButton("预设模板")
        self.btn_text_templates.setToolTip("打开预设文字模板，可复制/删除/添加")
        self.btn_text_templates.clicked.connect(self.open_text_templates)
        tpl_box.addWidget(self.btn_text_templates)
        pick_row.addLayout(tpl_box)
        rv.addLayout(pick_row)
        self.guide_gif_label = QLabel("未选择 GIF（需 160×160）")
        self.guide_gif_label.setWordWrap(True)
        self.guide_gif_label.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        rv.addWidget(self.guide_gif_label)
        rv.addSpacing(8)

        rv.addWidget(QLabel("描述你的指南"))
        self.guide_desc = QPlainTextEdit()
        self.guide_desc.setMinimumHeight(120)
        self.guide_desc.setPlaceholderText("简单描述这张指南……")
        rv.addWidget(self.guide_desc, 2)      # 弹性占大块空间，输入框更高

        rv.addWidget(QLabel("运行日志"))
        self.guide_log = QTextEdit()
        self.guide_log.setReadOnly(True)
        self.guide_log.setMinimumHeight(70)
        self.guide_log.setStyleSheet(
            "QTextEdit { background:#0d1117; color:#c9d1d9; "
            "font-family:Consolas; font-size:9pt; }")
        rv.addWidget(self.guide_log, 1)       # 填掉上传按钮上方的空白，但比描述框矮

        browser_row = QHBoxLayout()
        browser_row.addWidget(QLabel("浏览器"))
        self.guide_browser = QComboBox()
        self.guide_browser.addItems(["Edge", "Chrome"])
        browser_row.addWidget(self.guide_browser)
        self.guide_upload_alpha_cb = QCheckBox("上传透明背景")
        self.guide_upload_alpha_cb.setToolTip(
            "上传前把 GIF 末字节强制写成 0x21，让 Steam 识别为透明背景（不动原文件）")
        self.guide_upload_alpha_cb.stateChanged.connect(self.on_guide_upload_alpha_changed)
        browser_row.addWidget(self.guide_upload_alpha_cb)
        browser_row.addStretch()
        rv.addLayout(browser_row)

        guide_btn_row = QHBoxLayout()
        self.btn_guide_upload = QPushButton("上传指南")
        self.btn_guide_upload.setStyleSheet(
            "QPushButton { padding:9px; font-weight:bold; background:#0f766e; color:white; "
            "border:1px solid #0c5f58; }")
        self.btn_guide_upload.clicked.connect(self.do_guide_upload)
        self.btn_guide_cancel = QPushButton("取消上传")
        self.btn_guide_cancel.setEnabled(False)
        self.btn_guide_cancel.clicked.connect(self.cancel_guide_upload)
        guide_btn_row.addWidget(self.btn_guide_upload, 1)
        guide_btn_row.addWidget(self.btn_guide_cancel)
        rv.addLayout(guide_btn_row)
        grow.addWidget(right_g, 1)
        gl.addLayout(grow, 1)

        self.upload_substack.addWidget(guide)
        return page

    # ------------------------------------------------------------ 上传类型 ----
    def enter_upload_mode(self, kind):
        """从类型选择页进入某种上传模式：kind = 'art' / 'workshop'。"""
        self.upload_kind = kind
        self.upload_substack.setCurrentIndex(1)   # 工作区
        if kind == "art":
            self.upload_mode_label.setText("当前：上传艺术作品")
            self.upload_prefix_label.setText("标题（艺术作品一般为空白，可留默认）")
            self.upload_prefix.setPlaceholderText("艺术作品用固定空白标题，通常无需填")
            self.upload_hint.setText(
                "需要自己登录steam，使用浏览器模拟点击。程序不会保存账号密码\n\n"
                "艺术作品用于艺术展柜 / 艺术展柜。\n")
            self.btn_upload_start.setText("登录并上传艺术作品")
        else:
            self.upload_mode_label.setText("当前：上传创意工坊")
            self.upload_prefix_label.setText("标题（工坊已固定，可忽略）")
            self.upload_prefix.setPlaceholderText("工坊标题用固定空白符，此项无需填写")
            self.upload_hint.setText(
                "需要自己登录steam，使用浏览器模拟点击。程序不会保存账号密码\n\n"
                "创意工坊走 Steam 聊天上传器：\n"
                "自动加载插件上传\n"
                "一次最多 5 个文件、每个小于 5MB。\n")
            self.btn_upload_start.setText("登录并上传创意工坊")
        # 切换模式时清空上一次的列表/日志，避免混传
        self.clear_upload_files()
        self.upload_log_append(f"已选择：{self.upload_mode_label.text()}")

    def back_to_upload_choice(self):
        """返回类型选择页重选；若正在上传则先取消。"""
        up = getattr(self, "upload_worker", None)
        if up is not None and up.isRunning():
            up.cancel()
            self.upload_log_append("已取消当前上传。")
        self.upload_substack.setCurrentIndex(0)
        if hasattr(self, "guide_preview"):
            self.guide_preview.pause()

    # ------------------------------------------------------------ 上传指南 ----
    def enter_guide_page(self):
        self.upload_substack.setCurrentIndex(2)
        if hasattr(self, "guide_preview"):
            self.guide_preview.resume()

    def upload_log_append(self, msg):
        self.upload_log.append(str(msg))

    # ------------------------------------------------------------ 上传页 ------
    def _refresh_upload_list(self):
        """刷新待上传列表显示和开始按钮状态。"""
        self.upload_count.setText(f"共 {self.upload_list.count()} 个文件")
        self.btn_upload_start.setEnabled(
            self.upload_list.count() > 0 and self.upload_worker is None)

    def add_upload_files(self, paths):
        """把文件路径加入待上传列表（自动去重）。单文件须 ≤5MB。返回新增数量。"""
        added = 0
        oversized = []
        for p in paths:
            if not p.lower().endswith(UPLOAD_EXTS) or not os.path.isfile(p):
                continue
            # Steam 上传单文件硬限制 5MB：超限的直接拒绝加入列表
            if os.path.getsize(p) > 5 * 1024 * 1024:
                oversized.append(os.path.basename(p))
                continue
            exists = any(self.upload_list.item(i).data(Qt.UserRole) == p
                         for i in range(self.upload_list.count()))
            if exists:
                continue
            it = QListWidgetItem(os.path.basename(p))
            it.setData(Qt.UserRole, p)
            it.setToolTip(p)
            self.upload_list.addItem(it)
            added += 1
        if oversized:
            QMessageBox.warning(
                self, "文件过大",
                "大于5MB无法上传，可以先去压缩/转换GIF将GIF进行压缩！\n\n"
                "被拒绝的文件：\n" + "\n".join(oversized[:10]) +
                ("\n..." if len(oversized) > 10 else ""))
        if added:
            self.upload_log_append(f"已加入 {added} 个文件。")
        self._refresh_upload_list()
        return added

    def choose_upload_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "选择要上传的 GIF / 图片", "",
            "图片 / GIF (*.png *.jpg *.jpeg *.webp *.bmp *.gif);;所有文件 (*.*)")
        if paths:
            self.add_upload_files(paths)

    def remove_upload_file(self):
        for it in self.upload_list.selectedItems():
            self.upload_list.takeItem(self.upload_list.row(it))
        self._refresh_upload_list()

    def clear_upload_files(self):
        self.upload_list.clear()
        self._refresh_upload_list()

    def do_upload(self):
        """开始上传：收集列表里的路径，启动 UploadWorker。"""
        if self.upload_worker is not None and self.upload_worker.isRunning():
            return
        paths = [self.upload_list.item(i).data(Qt.UserRole)
                 for i in range(self.upload_list.count())]
        if not paths:
            QMessageBox.warning(self, "提示", "请先拖入或选择要上传的文件。")
            return
        # 兜底：列表里万一残留超过 5MB 的文件（旧版本加入的），这里再拦一次
        big = [os.path.basename(p) for p in paths
               if os.path.isfile(p) and os.path.getsize(p) > 5 * 1024 * 1024]
        if big:
            QMessageBox.warning(
                self, "文件过大",
                "大于5MB无法上传，可以先去压缩/转换GIF将GIF进行压缩！\n\n"
                "请从列表移除：\n" + "\n".join(big[:10]))
            return
        prefix = self.upload_prefix.text().strip()
        # 两种模式的标题现在都由程序按规则固定：
        # 艺术 = 空白占位 + 1000×1 尺寸；工坊 = 插件同款蒙古文空白符。
        # 前缀输入框已不再决定实际标题，所以两种模式都允许留空。

        self.upload_worker = UploadWorker(
            paths, self.upload_browser.currentText(), prefix,
            mode=self.upload_kind)
        self.upload_worker.log_sig.connect(self.upload_log_append)
        self.upload_worker.progress_sig.connect(self._on_upload_progress)
        self.upload_worker.done_sig.connect(self._on_upload_done)
        self.upload_worker.finished.connect(self._on_upload_finished)
        self.upload_progress.setValue(0)
        self.btn_upload_start.setEnabled(False)
        self.btn_upload_cancel.setEnabled(True)
        self.upload_worker.start()

    def cancel_upload(self):
        w = self.upload_worker
        if w is not None and w.isRunning():
            w.cancel()
            self.upload_log_append("正在取消...")
            self.btn_upload_cancel.setEnabled(False)

    def _on_upload_progress(self, pct, msg):
        self.upload_progress.setValue(max(0, min(100, pct)))
        self.upload_progress_label.setText(msg)

    def _on_upload_done(self, err):
        if err:
            # 用户主动取消：不弹错误框，日志写清楚即可
            if err == "已取消":
                self.upload_log_append("已取消上传。")
                self.upload_progress_label.setText("已取消")
            else:
                self.upload_log_append(f"失败：{err}")
                self.upload_progress_label.setText("失败")
                QMessageBox.warning(self, "上传失败", err)
        else:
            self.upload_log_append("完成。")
            kind = "艺术作品" if getattr(self, "upload_kind", "workshop") == "art" else "创意工坊"
            QMessageBox.information(self, "上传完成",
                                    f"全部文件已上传到 Steam {kind}。")

    def _on_upload_finished(self):
        # 顺序很关键：必须先把 worker 置 None，再刷新列表。
        # 否则 _refresh_upload_list 看到 worker 还在，会把开始按钮继续禁用，
        # 导致线程结束后「登录并上传」和「取消」两个按钮同时失效。
        self.btn_upload_cancel.setEnabled(False)
        self.upload_worker = None
        self._refresh_upload_list()   # 列表有文件且 worker=None → 开始按钮恢复可用
