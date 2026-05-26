"""
py2app 打包配置
用法：python3 setup.py py2app
"""
from setuptools import setup
import os

APP = ['main.py']

# 需要打包进 Resources 目录的非 Python 文件
DATA_FILES = [
    ('ui', ['ui/panel.html']),
]

OPTIONS = {
    'argv_emulation': False,
    'strip': False,        # 保留符号，便于调试；发布时可改 True
    'semi_standalone': False,
    'site_packages': True,

    # app 元数据
    'plist': {
        'CFBundleName':             'NBA直播',
        'CFBundleDisplayName':      'NBA直播',
        'CFBundleIdentifier':       'com.nbamonitor.app',
        'CFBundleVersion':          '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'LSUIElement':              True,   # 菜单栏 app，不显示 Dock 图标
        'NSHighResolutionCapable':  True,
        'NSAppTransportSecurity':   {'NSAllowsArbitraryLoads': True},  # 允许 http/https 请求
    },

    # 需要显式包含的包（py2app 有时会漏掉）
    'packages': [
        'rumps',
        'nba_api',
        'requests',
        'urllib3',
        'certifi',
        'charset_normalizer',
        'webview',
        'objc',
        'Foundation',
        'AppKit',
        'WebKit',
        'Quartz',
    ],

    # 需要包含的模块
    'includes': [
        'data',
        'data.fetcher',
        'data.models',
        'player_names_zh',
        'event_formatter',
        'translator',
        'config',
        'highlights',
        'notifier',
        'popover',
        'app',
        'main',
    ],

    # 排除不需要的大包
    'excludes': [
        'tkinter',
        'matplotlib',
        'numpy',
        'PIL',
        'PyQt5',
        'wx',
    ],
}

setup(
    app=APP,
    name='NBA直播',
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)
