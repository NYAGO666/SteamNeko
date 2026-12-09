"""主题应用与 QSS 生成；CURRENT_THEME 的唯一持有者。

不负责：不定义配色数据。
调用方：全部界面"""

import json
import os
import re

from PySide6.QtWidgets import QWidget

from neko.common.paths import settings_path
from neko.ui.theme.palette import DEFAULT_THEME
from neko.ui.theme.palette import THEMES
from neko.ui.theme.palette import THEME_REMAP

CURRENT_THEME = DEFAULT_THEME




def current_theme():
    """当前主题键。

    必须通过函数取值，不能 `from ... import CURRENT_THEME`：那是导入那一刻的快照，
    apply_theme 改的是本模块的模块级变量，外部那份副本永远停在「经典 Steam」。
    v1.0 的「点完别的主题、再点一次设置又跳回经典 Steam」就是设置对话框拿着旧副本，
    在 showEvent 里重新 apply 了一遍默认主题造成的。
    """
    return CURRENT_THEME




def load_theme_pref():
    try:
        with open(settings_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        key = str(data.get("theme", DEFAULT_THEME))
        return key if key in THEMES else DEFAULT_THEME
    except Exception:
        return DEFAULT_THEME




def save_theme_pref(key):
    try:
        p = settings_path()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        data = {}
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not isinstance(data, dict):
                    data = {}
            except Exception:
                data = {}
        data["theme"] = key
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False




def theme_color(key, fallback):
    return THEMES.get(CURRENT_THEME, THEMES[DEFAULT_THEME]).get(key, fallback)




def build_global_qss(t):
    return f"""
QWidget {{ background:{t['panel']}; color:{t['text']}; }}
QMainWindow, QDialog {{ background:{t['panel']}; }}
QLabel {{ color:{t['text']}; }}
QGroupBox {{ border:1px solid {t['border']}; border-radius:5px; margin-top:8px; }}
QGroupBox::title {{ color:{t['accent']}; subcontrol-origin:margin; left:8px; padding:0 3px; }}
QPushButton {{ background:{t['button']}; color:{t['text']}; border:1px solid {t['border']}; border-radius:4px; padding:5px 10px; }}
QPushButton:hover {{ background:{t['button_hover']}; }}
QPushButton:checked {{ background:{t['button_active']}; color:{t['on_accent']}; border:1px solid {t['accent']}; }}
QPushButton:disabled {{ color:{t['muted']}; }}
QLineEdit, QComboBox, QSpinBox, QTextEdit, QPlainTextEdit, QListWidget {{
    background:{t['input']}; color:{t['text']}; border:1px solid {t['border']}; border-radius:3px; }}
QComboBox::drop-down {{ border:none; }}
QSlider::groove:horizontal {{ background:{t['input']}; height:4px; border-radius:2px; }}
QSlider::handle:horizontal {{ background:{t['accent']}; width:13px; margin:-5px 0; border-radius:6px; }}
QProgressBar {{ background:{t['input']}; border:1px solid {t['border']}; border-radius:3px; text-align:center; }}
QProgressBar::chunk {{ background:{t['accent']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height:0px; }}
QScrollBar::handle {{ background:{t['border']}; border-radius:3px; min-height:16px; }}
QMenu {{ background:{t['input']}; color:{t['text']}; border:1px solid {t['border']}; }}
QMenu::item {{ padding:5px 18px; }}
QMenu::item:selected {{ background:{t['button_active']}; color:{t['on_accent']}; }}
QToolTip {{ background:{t['input']}; color:{t['text']}; border:1px solid {t['border']}; }}
"""




def _recolor_style(style, t):
    out = style
    for old, key in THEME_REMAP.items():
        new = t.get(key)
        if not new:
            continue
        if old == "#fff":
            # 只匹配独立的 #fff，别把 #ffffff 里的前缀换掉
            out = re.sub(r"#fff(?![\da-fA-F])", new, out, flags=re.I)
        else:
            out = re.sub(re.escape(old), new, out, flags=re.I)
    return out




def apply_theme(app, key):
    """切换全局配色；默认主题原样恢复所有局部样式，保证老外观零变化。"""
    global CURRENT_THEME
    t = THEMES.get(key, THEMES[DEFAULT_THEME])
    CURRENT_THEME = key if key in THEMES else DEFAULT_THEME

    widgets = []
    seen = set()
    for top in app.topLevelWidgets():
        for w in [top] + list(top.findChildren(QWidget)):
            if id(w) not in seen:
                seen.add(id(w))
                widgets.append(w)

    for w in widgets:
        try:
            if not hasattr(w, "_orig_stylesheet"):
                w._orig_stylesheet = w.styleSheet()
        except Exception:
            pass

    if CURRENT_THEME == DEFAULT_THEME:
        app.setStyleSheet("")
        for w in widgets:
            orig = getattr(w, "_orig_stylesheet", None)
            if orig is not None and w.styleSheet() != orig:
                try:
                    w.setStyleSheet(orig)
                except Exception:
                    pass
        return

    app.setStyleSheet(build_global_qss(t))
    for w in widgets:
        # 主题色块是给用户看的样例，不能被反替换
        if getattr(w, "_theme_swatch", False):
            continue
        orig = getattr(w, "_orig_stylesheet", None)
        if orig is None:
            continue
        new = _recolor_style(orig, t)
        if new != w.styleSheet():
            try:
                w.setStyleSheet(new)
            except Exception:
                pass
