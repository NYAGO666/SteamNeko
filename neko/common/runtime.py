"""打包器差异的唯一收口：PyInstaller 与 Nuitka 的运行时路径语义完全不同。

为什么单独一个模块：这两家的「打包后」长得完全不像，照抄任何一家的习惯都会错。
本文件是**唯一**允许写 `sys.frozen` / `_MEIPASS` / `__compiled__` 的地方。

实测对照（Nuitka onefile 探针，Python 3.13 + Nuitka 4.4.2）：

| 项                  | PyInstaller        | Nuitka onefile                        | 源码运行      |
|---------------------|--------------------|---------------------------------------|---------------|
| `sys.frozen`        | True               | **不存在**（不能只靠它判断打包）      | 不存在        |
| `sys.executable`    | 真实 exe           | **%TEMP% 解包目录里的 python.exe**    | python.exe    |
| `sys.argv[0]`       | exe                | 用户双击的那个真实 exe                | 脚本路径      |
| 内置资源目录        | `sys._MEIPASS`     | `sys.prefix`（= 解包目录）            | 无            |
| 模块 `__file__`     | `_MEIPASS/neko/...`| `%TEMP%/onefile_xxx/neko/...`         | 源码路径      |

踩过的坑：Nuitka onefile 里 `os.path.dirname(sys.executable)` 是临时目录，
若照 PyInstaller 的写法拿它当程序根，`data/` 会被定位到解包目录 ——
用户改的配置、外置 ffmpeg 全部失效，且每次退出都被清空，表现为「设置不保存」。

不负责：不做拼接以外的判断，不建目录。
调用方：common.paths、app.main、app.diagnostics、media.ffmpeg.locate
"""

import os
import sys

SOURCE = "source"
PYINSTALLER = "pyinstaller"
NUITKA = "nuitka"


def _compiled():
    """Nuitka 注入的 `__compiled__` 对象；非 Nuitka 环境返回 None。"""
    return globals().get("__compiled__")


def packer():
    """当前跑在哪种形态下：source / pyinstaller / nuitka。

    判定顺序有讲究：Nuitka **不会**设置 sys.frozen，所以先看 `__compiled__`；
    再看 `_MEIPASS`（PyInstaller onefile 独有）；最后 sys.frozen 兜底。
    """
    if _compiled() is not None:
        return NUITKA
    if hasattr(sys, "_MEIPASS"):
        return PYINSTALLER
    if getattr(sys, "frozen", False):
        return PYINSTALLER
    return SOURCE


def is_packed():
    return packer() != SOURCE


def exe_path():
    """真实 exe 的完整路径；源码运行返回 None。

    Nuitka 必须用 `original_argv0`（用户双击的那个 exe）——
    `sys.executable` 在这里指向 %TEMP% 里的解包副本。
    """
    kind = packer()
    if kind == PYINSTALLER:
        return os.path.abspath(sys.executable)
    if kind == NUITKA:
        comp = _compiled()
        cand = getattr(comp, "original_argv0", None) if comp is not None else None
        cand = cand or (sys.argv[0] if sys.argv else None) or sys.executable
        return os.path.abspath(cand)
    return None


def exe_dir():
    """真实 exe 所在目录（= 程序根）；源码运行返回 None。"""
    p = exe_path()
    return os.path.dirname(p) if p else None


def bundle_dir():
    """打进 exe 的内部资源根目录；源码运行返回 None。

    PyInstaller → `_MEIPASS`；Nuitka → `sys.prefix`（实测就是解包目录）。
    """
    kind = packer()
    if kind == PYINSTALLER:
        return getattr(sys, "_MEIPASS", None)
    if kind == NUITKA:
        return sys.prefix or None
    return None


def find_bundled(name, max_up=4):
    """在内部资源里找一个文件，返回绝对路径；找不到返回 None。

    除了 `bundle_dir()` 直查，还会从本包所在目录逐级上溯 ——
    Nuitka standalone（非 onefile）下 `sys.prefix` 不一定等于资源根，
    上溯一两级总能落到真正放着资源的那层。多试几次比猜布局可靠。
    """
    rel = str(name).replace("/", os.sep)
    roots = []
    bd = bundle_dir()
    if bd:
        roots.append(bd)
    cur = os.path.dirname(os.path.abspath(__file__))
    for _ in range(max_up + 1):
        roots.append(cur)
        cur = os.path.dirname(cur)
    for root in roots:
        p = os.path.join(root, rel)
        if os.path.exists(p):
            return p
    return None
