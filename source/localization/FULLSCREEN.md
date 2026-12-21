# NBT Evo 全屏中文构建

英文构建保持默认。在仓库根目录使用 Python 3、Pillow、fontTools 和 C99 编译器执行离屏测试。示例使用 Noto Sans CJK Regular 的简体中文字体面，请按本机字体核对索引。

```sh
export ID6_LOCALE=zh-CN
export ID6_CJK_FONT=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc
export ID6_CJK_INDEX=2
python3 source/localization/build_font.py "$ID6_CJK_FONT" --index "$ID6_CJK_INDEX"
python3 source/localization/test_render.py
```

具备 [QNX 构建依赖](../fullscreen/README.md) 时，在相同环境执行以下命令。仅运行生成器不会更新安装包。

```sh
(cd source/fullscreen && sh native/build.sh)
```

生成的 zh_font.h 含两个字号的灰度位图，无需在车机上加载字体。请勿提交生成文件。发布前核实字体分发许可、随附声明和全屏模块的第三方许可，尤其是 README 中标明非商业用途的头文件。

渲染时按完整字符串查找词条。全屏词库优先于普通菜单词库，缺失译文保留原文，字库外字符显示问号。离屏测试从真实源码提取绘制函数，覆盖两种构建、混排、异常输入、词条映射和增压仪表宽度。未覆盖完整 QNX 程序、上游状态拼接、故障描述或实际车机布局。
