# iDriveDeck 简体中文开发资源包

仅适用于 MichaelPan24/iDriveDeck 的 feat/mobile-dashboard-profile 分支。此包没有可执行安装器或车机程序，不能刷车，不能用作 USB 更新包。请勿在车机上解压。

包中包含 12 份原生菜单 XML、全屏中文位图字库和中文安装器页面。manifest.json 记录各资源 SHA-256。字体许可见 FONT-LICENSE.txt。字库和界面应配合对应的渲染源码及 Go 服务使用。单独打开 HTML 无法连接车机。

## 从仓库根目录生成

需要 Python 3.9+、Pillow、fontTools、C99 编译器、Node.js 18+ 和 sh。以下示例使用 Debian 的 Noto Sans CJK 简体中文字体面。

```sh
python3 source/localization/bundle.py resources build/zh-CN-resources.zip \
  --font /usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc --index 2 \
  --license /usr/share/doc/fonts-noto-cjk/copyright
python3 source/localization/bundle.py check
```

资源命令在临时目录中运行测试，拒绝覆盖已有文件。check 单独检查部分原生构建及 macOS 发布依赖，缺项时返回 1。它无法验证工具链许可证、有效载荷语言或实车兼容性。

## 后续构建

在独立源码副本中使用资源。先执行上游英文资源生成步骤，再按路径合并中文 XML、字库和页面。保留原始英文源码用于重新生成和回归测试。按 source/localization/FULLSCREEN.md 设置 ID6_LOCALE、ID6_CJK_FONT 和 ID6_CJK_INDEX，使用相同字体面重新构建全屏程序。构建脚本会重新生成字库。原生 XML 与全屏程序分别打包，覆盖 XML 不会改变已编译的全屏程序。

按 source/docs/RELEASE-BUILD.md 使用已验证的中文车机程序重新准备 payload 和 installer-profiles.json，再构建桌面程序。不得将上游英文 payload 当作中文版。EntryNav2 车机程序不在此包范围内。发布前须另行核对授权、签名、备份及恢复流程。

## 离线预览

在 resources 命令后加上 `--simulator` 可从同一份中文词库生成模拟器并运行 Node.js 测试，测试通过后才将 HTML 放入压缩包的 preview 目录。使用浏览器打开该文件即可。卡片采用模拟读数，界面布局由 SVG 实现，无法验证 QNX 实机字形或车辆通信。preview 目录无需放入车机或安装器。
