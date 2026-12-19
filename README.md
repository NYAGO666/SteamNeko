# SteamNeko

一个简单、强大的steam主页美化工具软件\
85%由AI编程

## SteamNeko 2.0

- 网站上线：[steamneko.top](https://steamneko.top)
- 增加作图坊

[下载 Windows 公开版](https://github.com/NYAGO666/SteamNeko/releases/latest)

## 从源码运行

使用 Windows x64 和 Python 3.13。在虚拟环境中执行 `python -m pip install -r requirements.txt`。
将公开版安装目录中的 `data/bin/ffmpeg.exe` 和 `data/resource/birefnet-lite-768.onnx` 复制到仓库相同路径，分别用于媒体处理和抠图。这两个大文件随安装包提供。

运行 `python steam_crop_app.py` 启动客户端。安装 Inno Setup 6 后，可运行 `python scripts/build_editions.py` 构建公开版安装包。
