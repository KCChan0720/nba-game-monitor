#!/bin/bash
# NBA直播 macOS DMG 打包脚本
# 用法：bash build_dmg.sh

set -e
cd "$(dirname "$0")"

APP_NAME="NBA直播"
DMG_NAME="${APP_NAME}.dmg"

echo "=== 1. 安装 py2app ==="
pip3 install py2app -q

echo ""
echo "=== 2. 清理上次构建 ==="
rm -rf build dist

echo ""
echo "=== 3. 打包 .app ==="
python3 setup.py py2app 2>&1

APP_PATH="dist/${APP_NAME}.app"

if [ ! -d "$APP_PATH" ]; then
    echo "❌ 打包失败，未找到 ${APP_PATH}"
    exit 1
fi
echo "✅ .app 打包完成: $APP_PATH"

echo ""
echo "=== 4. 创建 DMG ==="
rm -f "${DMG_NAME}"

# 创建临时目录放 .app 和 Applications 链接
TMP_DIR=$(mktemp -d)
cp -r "$APP_PATH" "${TMP_DIR}/"
ln -s /Applications "${TMP_DIR}/Applications"

hdiutil create \
    -volname "${APP_NAME}" \
    -srcfolder "${TMP_DIR}" \
    -ov \
    -format UDZO \
    "${DMG_NAME}"

rm -rf "${TMP_DIR}"

echo ""
echo "✅ DMG 打包完成: $(pwd)/${DMG_NAME}"
echo "   大小: $(du -sh ${DMG_NAME} | cut -f1)"
echo ""
echo "安装方法：打开 DMG，把 NBA直播.app 拖到 Applications 文件夹"
