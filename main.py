import AppKit
# 设置为 Accessory 模式：不在 Dock 显示，不出现应用窗口标签
AppKit.NSApplication.sharedApplication().setActivationPolicy_(
    AppKit.NSApplicationActivationPolicyAccessory
)

from app import NBAMonitorApp

if __name__ == '__main__':
    NBAMonitorApp().run()
