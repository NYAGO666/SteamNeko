"""界面用的默认输出目录。

不负责：不做路径拼接（见 common.paths）。
调用方：ui.pages"""

import os

from PySide6.QtCore import QStandardPaths



def default_output_dir():
    """所有输出目录的统一默认值：桌面/艺术作品（不存在就创建）。

    用 Qt 的 DesktopLocation 取真实桌面（兼容 OneDrive 重定向），
    失败时退回 ~/Desktop。目录不存在时自动建好，用户不用手动建。
    """
    desktop = QStandardPaths.writableLocation(QStandardPaths.DesktopLocation)
    if not desktop:
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    path = os.path.normpath(os.path.join(desktop, "艺术作品"))
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        pass
    return path


def template_export_dir():
    """模板导出默认目录：桌面/艺术作品/模板（不存在就创建）。"""
    path = os.path.normpath(os.path.join(default_output_dir(), "模板"))
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        pass
    return path


def template_store_dir():
    """模板库目录：客户端根目录/data/template/Neko_tpl（不存在就创建）。

    导出的 .neko 会静默保存一份到这里，模板创作里的「打开」下拉也从这里读。
    """
    from neko.common.paths import app_root_dir

    path = os.path.normpath(
        os.path.join(app_root_dir(), "data", "template", "Neko_tpl")
    )
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        pass
    return path
