# -*- coding: utf-8 -*-
"""
系统托盘模块。pystray + Pillow。
提供三个菜单项：打开管理界面 / 查看日志 / 退出 NetAutoPlat。
"""
import os
import sys
import threading
import webbrowser
from pathlib import Path

try:
    import pystray
    from pystray import MenuItem as Item, Menu
    from PIL import Image
except ImportError:
    pystray = None


def _find_icon_path():
    """查找 ico 图标文件，打包后和开发态都能找到。"""
    candidates = []
    if getattr(sys, 'frozen', False):
        candidates.append(Path(sys.executable).parent)              # exe 同目录
        if hasattr(sys, '_MEIPASS'):
            candidates.append(Path(sys._MEIPASS))                   # onedir 的 _internal
    else:
        candidates.append(Path(__file__).parent.parent)             # 项目根目录
    for base in candidates:
        for name in ("NetAutoPlat.ico", "app.ico", "icon.ico"):
            p = base / name
            if p.exists():
                return p
    return None


def _make_image():
    """加载 ico 图标，找不到就画一个纯色兜底图。"""
    icon_path = _find_icon_path()
    if icon_path is not None:
        try:
            im = Image.open(icon_path)
            # ICO 多尺寸时 Image.open 只给最小帧(16x16)，取最大帧避免托盘模糊
            if getattr(im, 'ico', None):
                sizes = im.ico.sizes()
                if sizes:
                    im = im.ico.getimage(max(sizes))
            return im.convert('RGBA')
        except Exception:
            pass
    # 兜底：画一个 64x64 深灰蓝方块，中间一个白色 N 字
    try:
        img = Image.new('RGBA', (64, 64), (40, 80, 140, 255))
        from PIL import ImageDraw, ImageFont
        d = ImageDraw.Draw(img)
        # 粗手写 N
        d.line([(18, 48), (18, 16), (46, 48), (46, 16)], fill=(255, 255, 255, 255), width=4)
        d.line([(18, 16), (46, 48)], fill=(255, 255, 255, 255), width=4)
        return img
    except Exception:
        # 再兜底：单色图
        return Image.new('RGB', (64, 64), (40, 80, 140))


def _open_web(icon, item):
    url = "http://127.0.0.1:49756"
    webbrowser.open(url)


def _open_log(icon, item):
    """用系统默认程序打开 app.log"""
    log_path = Path(sys.executable).parent / "data" / "logs" / "app.log" if getattr(sys, 'frozen', False) \
        else Path(__file__).parent.parent / "data" / "logs" / "app.log"
    if not log_path.exists():
        # 没有也没关系，弹一下目录让用户自己找
        log_path = log_path.parent
    try:
        os.startfile(str(log_path))  # Windows 专属
    except Exception:
        pass


def _quit(icon, item):
    """托盘菜单退出 —— 直接杀进程，比 sys.exit() 干净。"""
    try:
        icon.stop()
    except Exception:
        pass
    # os._exit 不走 cleanup handler，硬停。uvicorn/FTP 线程都是 daemon，跟着进。
    os._exit(0)


def start_tray():
    """启动托盘图标（阻塞调用，需要在后台线程里跑）。pystray 没装就跳过。"""
    if pystray is None:
        print("[tray] pystray 未安装，托盘图标不可用", flush=True)
        return
    try:
        image = _make_image()
        menu = Menu(
            Item('打开管理界面 (http://127.0.0.1:49756)', _open_web, default=True),
            Item('查看运行日志', _open_log),
            Menu.SEPARATOR,
            Item('退出 NetAutoPlat', _quit),
        )
        icon = pystray.Icon(
            "NetAutoPlat",
            image,
            "NetAutoPlat 网络自动化平台",
            menu,
        )
        print("[tray] 托盘图标已创建，进入事件循环（Win11 默认折叠在任务栏 ^ 里）", flush=True)
        # 双击 = default=True 的那个 item = 打开管理界面
        icon.run()
    except Exception:
        import traceback
        print("[tray] 托盘启动失败：", flush=True)
        traceback.print_exc()
