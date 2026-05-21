# 🏀 NBA 直播

macOS 菜单栏 NBA 实时比分监控工具。

## 功能

- 菜单栏实时显示比分（如 `湖人 98–102 勇士 第3节 2:33`）
- 点击图标弹出面板，查看逐球事件流（中文翻译）
- 中文系列赛战绩、主客场信息、球员得分摘要
- 静默系统通知（进球、开赛提醒、终场结果）
- 昨天/今天/明天比赛切换
- 比赛结束后自动检测腾讯 NBA 集锦

## 安装

```bash
git clone https://github.com/your-username/nba-game-monitoring.git
cd nba-game-monitoring
pip3 install -r requirements.txt
python3 main.py
```

## 配置

编辑 `~/.nba_monitor_config.json`：

```json
{
  "notifications_enabled": true,
  "alan_url": "你的直播网站链接",
  "baidu_appid": "",
  "baidu_key": "",
  "highlights_cache": {}
}
```

- `alan_url`：底部「直播网站」按钮跳转链接（留空则按钮禁用）
- `baidu_appid` / `baidu_key`：百度翻译 API（可选，用于自动翻译未识别的事件描述）

## 说明

- 今日实时数据来自 NBA 官方 CDN（`cdn.nba.com`），无需 API Key，中国大陆需代理
- 历史/未来比赛来自腾讯体育 API，中国大陆可直接访问
- 数据延迟约 30–60 秒（NBA 官方推送节奏）

## 项目结构

```
├── main.py              # 入口
├── app.py               # 菜单栏控制器（rumps + PyObjC）
├── popover.py           # NSPopover + WKWebView 面板
├── config.py            # 用户配置
├── notifier.py          # 系统通知
├── highlights.py        # 腾讯 NBA 集锦检测
├── event_formatter.py   # NBA 事件描述中文翻译
├── player_names_zh.py   # 球员中英文名对照（200+ 球员）
├── translator.py        # 百度翻译 API（可选）
├── data/
│   ├── fetcher.py       # NBA/腾讯 数据获取
│   └── models.py        # Game / PlayEvent 数据模型
├── ui/
│   └── panel.html       # 面板 HTML/CSS/JS
└── tests/               # 单元测试（pytest）
```

## License

MIT
