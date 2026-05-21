#!/bin/bash
# 双击此文件即可启动 NBA直播
cd "/Users/linjunyi/Desktop/Coding/NBA Game Monitoring"
python3 main.py &
disown

# 3 秒后关闭这个 Terminal 窗口
sleep 3
osascript -e 'tell application "Terminal" to close (every window whose name contains "NBA直播")' 2>/dev/null
