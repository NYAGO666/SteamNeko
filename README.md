# SteamNeko

做 Steam 个人资料背景的小工具。丢一张图或一段视频进去，切好、压好，再帮你把上传页面填起来。

本来是自己用着方便，后来朋友也要，就做成了带界面的程序。

## 装

去 [Releases](https://github.com/NYAGO666/SteamNeko/releases/latest) 下最新的 `SteamNeko-x.y-setup.exe`，双击。

不用管理员权限，装在自己账户底下（`%LOCALAPPDATA%\Programs\SteamNeko`）。装完桌面有图标，开始菜单里也有卸载。打开后在设置里可以检查更新。

第一次运行可能被 Defender 或者别的杀软拦一下。一是没买代码签名，二是它更新的时候会替换自己的 exe，这个动作在杀软眼里跟木马没区别。仓库里是完整源码，你可以看完再决定跑不跑，也可以自己编译。

## 功能

背景切割，复刻 steam.design 那四种切法，图片走 Pillow、视频走 ffmpeg。GIF 压缩，视频或 GIF 拖进来，保持原始尺寸，帧率和颜色数自己调。五等分切割，770×449 的画布切五段最高画质的 GIF，末字节按 Steam 的要求写好。素材获取，贴链接批量抓。上传引导，用 Selenium 把艺术作品、创意工坊、指南的页面填好，发布那一下还是你自己点。

界面有六套配色，设置里换，下次启动记着。默认那套是深色，跟 Steam 客户端一个调子。

## 自己编译

Python 3.11 以上，我这边 3.13。

```bash
git clone https://github.com/NYAGO666/SteamNeko
cd SteamNeko
pip install PySide6 Pillow selenium websocket-client
python steam_crop_app.py
```

ffmpeg 没进仓库，100 MB 太重，跟着 Release 分发。要处理视频就把它放到 `data/bin/ffmpeg.exe`。没有它程序照样能启动，只是除了静态图切割以外的功能全都导不出来，而且不会提前告诉你，得等你拖进视频才发现。

字体在 `data/resource/fonts/` 里，跟着仓库一起发的。删掉也没事，会退回系统默认字体，代码是扫目录里第一个字体文件，不认文件名。

## 打包

```bash
python scripts/publish.py 1.0 --packer pyinstaller --notes "更新说明"   # 打包 + 打安装包 + 生成清单 + 发 Release
python scripts/publish.py 1.0 --packer pyinstaller --dry-run            # 只打包，不上传
python scripts/publish.py 1.0 --no-build                                # 复用 dist 里的产物
```

PyInstaller 那条路 66 MB、一分多钟，够用。`--clean` 别省，不加的话它会复用上一次的脚本缓存，打出来的 exe 跑的是旧代码，这个坑我踩过。

安装包是 Inno Setup，装到用户目录、装完不需要 UAC。装 Program Files 的话每次自更新都会弹权限框，没有签名证书时那个框长得太像杀软警告了。

Nuitka 那套（`scripts/build_nuitka.py`）也在，41 MB、启动快一倍，但编译一次要十几分钟。开源之后代码本来就公开，防反编译那条理由没了，日常发版用 PyInstaller 更省事。

## 更新是怎么走的

客户端启动后请求 `releases/latest/download/version.json`，这个地址写死在程序里。版本号比本地大就去下清单里给的安装包，校验 sha256 后替换 exe 并重启。

清单必须叫 `version.json`，每次都同名，所以每次发版都要把它和安装包一起传上去。只传安装包的话客户端读不到清单，只传清单的话下载地址 404。

顺带一句，清单不放 `raw.githubusercontent.com`。国内经常连不上，八秒超时之后静默失败，用户永远停在旧版还不知道为什么。

## 出问题

开 issue，或者去 B 站找五步猫。界面右上角设置里的「关于」页有入口。

上传引导只是帮你填表，不绕验证码，不改 Steam 的数据，也不提升任何权限。限流、封号的风险自己承担，别拿它批量刷作品。

## 许可

代码是 MIT，随便用，商用也行，留着版权声明就好。

随包的第三方：PySide6 是 LGPL 动态链接，ffmpeg 是当独立进程调起来的，Inno Setup 的简体中文翻译是 MIT，字体和它们的声明都放在 `licenses/`。

想改代码的话，`ARCHITECTURE.md` 讲模块划分，`AGENTS.md` 是「改什么去哪」的对照表，`docs/CHANGELOG.md` 里记着历次修复的根因，有些坑不看会重复踩。
