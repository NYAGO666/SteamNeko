; SteamNeko 安装包脚本（Inno Setup 6）
; 编译：ISCC.exe installer\steamneko.iss
; 产物：dist\SteamNeko-1.0-setup.exe
;
; 三条关键决策：
;
; 1. PrivilegesRequired=lowest —— 安装全程不需要管理员权限。
;    默认目录放 {localappdata}\Programs，用户可自行改到任意「有写权限」的位置
;    （D 盘等）。为什么不装 Program Files：那里只有管理员能写，程序每次
;    自更新都会弹一次 UAC。本项目没有代码签名证书，那个弹窗的样式和
;    杀软警告极像，会让一部分用户以为中招而放弃。
;
; 2. data/ 全外置，与 exe 同级。自动更新只替换 exe，不碰这里的资源与配置。
;    卸载时不删整个 data/（里面可能有用户自己抓的背景图）。
;
; 3. 排除 settings.json / update.json / version.example.json：
;    settings.json 是开发机配置，照搬会把作者的本地设置发给用户；
;    update.json 首次启动由 updater.manifest 按默认地址自动生成；
;    version.example.json 是给开发者看的字段说明，用户不需要。

#define MyAppName "SteamNeko"
#ifndef MyAppVersion
  #define MyAppVersion "1.3"
#endif
#ifndef MyAppVersionTuple
  #define MyAppVersionTuple "1.3.0.0"
#endif
#define MyAppPublisher "五步猫"
#define MyAppExeName "SteamNeko.exe"
; 主程序所在目录：PyInstaller 打出来在 dist\，Nuitka 在 dist\nuitka\。
; 由 scripts/publish.py 用 /DMyAppExeDir=... 传入，不传就按 PyInstaller 的位置。
#ifndef MyAppExeDir
  #define MyAppExeDir "..\dist"
#endif

[Setup]
AppId={{8E4B2A91-5C7D-4F3E-9A61-2D8F7C5B1E40}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
DisableDirPage=no
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=SteamNeko-{#MyAppVersion}-setup
SetupIconFile=..\data\resource\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=no
ArchitecturesAllowed=x64compatible
VersionInfoVersion={#MyAppVersionTuple}
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} 安装程序
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}

[Languages]
Name: "chinesesimp"; MessagesFile: "ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#MyAppExeDir}\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\data\*"; DestDir: "{app}\data"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "settings.json,update.json,version.example.json"
; 许可声明：MIT 主体 + 第三方组件（PySide6 的 LGPL、ffmpeg、Inno 中文语言文件）。
; 开源分发时这份清单要随二进制一起到用户手上，不能只放在仓库里。
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\data\update"
