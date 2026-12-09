"""SteamNeko 入口薄壳：保持原文件名，供 PyInstaller 与用户快捷方式使用。"""

import sys

from neko.app.main import main

if __name__ == "__main__":
    sys.exit(main() or 0)
