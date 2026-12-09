"""bat 更新脚本生成与启动。

不负责：不下载新版。
调用方：app.shell"""

import os
import subprocess
import sys


def write_updater_script(old_exe, new_exe, pid, bat_path, extra_copies=None):
    """写出独立更新器 bat：等主程序退出 → 备份旧 exe → 新 exe 覆盖 → 重启 → 自删。

    Windows 不允许覆盖正在运行的 exe，必须用独立进程在主程序退出后动手。
    用 .bat 而不是再编一个 updater.exe，零额外体积、PyInstaller 单文件也能用。
    参数用单引号包裹路径里的空格/中文；PID 让脚本只等本程序，不误伤其他实例。
    extra_copies: [(源路径, 目标路径), ...]，替换 exe 后额外复制的文件。
                  用于外置 ffmpeg —— 老用户升级时把新版 ffmpeg 放进 data/bin/。
    """
    extra_copies = extra_copies or []
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        f'set "OLD_EXE={old_exe}"',
        f'set "NEW_EXE={new_exe}"',
        f'set "OLD_PID={pid}"',
    ]
    # 额外文件用编号环境变量传递，路径里的空格/中文靠 set "X=..." 保护
    for i, (src, dst) in enumerate(extra_copies):
        lines += [f'set "EXTRA_SRC_{i}={src}"', f'set "EXTRA_DST_{i}={dst}"']
    lines += [
        "set /a WAIT_N=0",
        ":wait_loop",
        # 用 tasklist 按 PID 查进程是否还活着；退出后这行查不到，errorlevel=1 就往下走
        'tasklist /FI "PID eq %OLD_PID%" 2>nul | findstr /I /C:"%OLD_PID%" >nul',
        "if errorlevel 1 goto do_replace",
        "ping -n 2 127.0.0.1 >nul",
        "set /a WAIT_N+=1",
        "if %WAIT_N% LSS 60 goto wait_loop",
        # 等了 60 秒还没退出，放弃替换，避免一直挂着
        "goto cleanup_new",
        ":do_replace",
        # 新版没下载完整就不动旧版，绝不把用户弄成打不开
        'if not exist "%NEW_EXE%" goto cleanup_new',
        'if not exist "%OLD_EXE%" goto cleanup_new',
        'copy /Y "%OLD_EXE%" "%OLD_EXE%.bak" >nul 2>&1',
        'copy /Y "%NEW_EXE%" "%OLD_EXE%" >nul 2>&1',
        'if errorlevel 1 goto restore_backup',
        # 外置资源（ffmpeg）：目标目录可能不存在，先建再复制；源文件不存在就跳过
        'for %%D in ("%OLD_EXE%") do cd /d "%%~dpD"',
    ]
    for i, (src, dst) in enumerate(extra_copies):
        dst_dir = os.path.dirname(dst)
        lines += [
            f'if not exist "%EXTRA_SRC_{i}%" goto extra_{i}_done',
            f'if not exist "{dst_dir}" mkdir "{dst_dir}" >nul 2>&1',
            f'copy /Y "%EXTRA_SRC_{i}%" "%EXTRA_DST_{i}%" >nul 2>&1',
            f':extra_{i}_done',
        ]
    lines += [
        # 从旧 exe 所在目录启动，保证 data 外置资源路径正确
        'start "" "%OLD_EXE%"',
        'del "%OLD_EXE%.bak" >nul 2>&1',
        "goto cleanup_new",
        ":restore_backup",
        'if exist "%OLD_EXE%.bak" copy /Y "%OLD_EXE%.bak" "%OLD_EXE%" >nul 2>&1',
        "goto cleanup_new",
        ":cleanup_new",
        'del "%NEW_EXE%" >nul 2>&1',
        # 清理下载的外置资源临时文件
    ]
    for i, (src, dst) in enumerate(extra_copies):
        lines.append(f'del "%EXTRA_SRC_{i}%" >nul 2>&1')
    lines.append('del "%~f0" >nul 2>&1')
    with open(bat_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return bat_path




def launch_updater(old_exe, new_exe, extra_copies=None):
    """生成并启动独立更新器，随后主程序即可退出。返回 bat 路径或 None。"""
    import tempfile
    try:
        old_exe = os.path.abspath(old_exe)
        new_exe = os.path.abspath(new_exe)
        bat = os.path.join(tempfile.gettempdir(),
                           f"steam_toolbox_updater_{os.getpid()}.bat")
        write_updater_script(old_exe, new_exe, os.getpid(), bat, extra_copies)
        # STARTF_USESHOWWINDOW + SW_HIDE 让 bat 静默运行，不弹黑框
        creation = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW
        startup = None
        if sys.platform == "win32":
            startup = subprocess.STARTUPINFO()
            startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow = 0  # SW_HIDE
        subprocess.Popen(["cmd", "/c", bat], creationflags=creation,
                         startupinfo=startup,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        return bat
    except Exception:
        return None
