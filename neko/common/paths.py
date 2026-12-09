"""全项目唯一的路径解析。

不负责：不创建目录、不读写文件。
调用方：全部模块"""

import os

from neko.common import runtime

# 更新源配置：exe 同目录 data/update.json，用户可在里面填 Gitee version.json 直链，
# 换地址不用重新打包。未配置或拉取失败一律静默，绝不打扰用户。
UPDATE_CONFIG_REL = os.path.join("data", "update.json")




def update_config_path():
    return os.path.join(app_root_dir(), UPDATE_CONFIG_REL)




# ------------------------------------------------------------ 自动更新骨架 ----
# 下载的新版 exe 暂存目录（exe 同目录 data/update/，与外置资源同级）
UPDATE_DOWNLOAD_REL = os.path.join("data", "update")




def update_download_dir():
    return os.path.join(app_root_dir(), UPDATE_DOWNLOAD_REL)




# 预设文字模板：exe 同目录 data/template/text template.json（开发态放源码目录）
TEXT_TEMPLATE_REL = os.path.join("data", "template", "text template.json")




def app_root_dir():
    """程序根目录：打包后是 exe 所在目录，开发时是项目根目录（含 neko/ 与入口脚本）。

    开发态判定不能依赖"本文件所在目录叫什么"：拆分后本文件位于 neko/common/，
    按目录名判断会把 neko/common 当成程序根，data/ 与配置文件全写错位置，
    而且打包态走 runtime 分支不受影响，这个错误只在开发时出现，更难发现。
    改为向上寻找项目标记，并支持 STEAMNEKO_ROOT 环境变量覆盖（便携版/测试用）。

    打包态一律问 common.runtime：Nuitka onefile 的 sys.executable 指向 %TEMP%
    解包副本，直接取它的 dirname 会把 data/ 定位到临时目录（配置每次退出就丢）。
    """
    if runtime.is_packed():
        return runtime.exe_dir()

    override = os.environ.get("STEAMNEKO_ROOT")
    if override and os.path.isdir(override):
        return os.path.abspath(override)

    here = os.path.dirname(os.path.abspath(__file__))
    cur = here
    for _ in range(6):
        if os.path.isdir(os.path.join(cur, "neko")) and (
                os.path.exists(os.path.join(cur, "steam_crop_app.py"))
                or os.path.exists(os.path.join(cur, "steamneko.spec"))):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    # 兜底：旧布局（单文件与 data/ 同级）
    return here




def text_template_path():
    """预设文字模板 JSON 的完整路径。"""
    return os.path.join(app_root_dir(), TEXT_TEMPLATE_REL)




def resource_path(rel):
    """外置资源路径：始终从 exe / 源码同目录读，方便直接替换头像，不内嵌进 exe。"""
    return os.path.join(app_root_dir(), str(rel).replace("/", os.sep))




def settings_path():
    return os.path.join(app_root_dir(), "data", "settings.json")
