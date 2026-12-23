# DSH ↔ Claude Logo 切换

在 macOS 上把 DeepSeek Harness 的程序坞图标在 **DSH 原图标** 与 **Claude 图标** 之间一键切换。

## 使用

1. 打开 **设置**。
2. 在设置左侧选择 **DSH ↔ Claude Logo**。
3. 打开或关闭 **使用 Claude 图标** 开关。

- 打开：使用 macOS 官方 Claude 安装器截图中的 Claude 图标本体——橙色底、白色星芒，保留原生 Liquid Glass 边缘极细高光；仅套 macOS 标准图标网格与软阴影（v1.1.2，不再重绘）。
- 关闭：恢复 DSH 自带的原图标。
- 选择会保存到当前 DSH profile，并在下次启动时自动应用。
- 切换时 Dock 会短暂刷新一次，不需要重启 DSH。

## 实现说明

Host 插件把 `claudeIcon` 声明为 profile Config 中的 volatile 布尔字段；Client 设置页通过 `ctx.configForms` 读写该字段。Host 收到值变化后，用 macOS `NSWorkspace.setIconFileOptions` 给当前 `DeepSeek Harness.app` 设置自定义图标，并让 Dock 重新载入图标。

图标资源在 `assets/` 中：

- `claude.icns`：v1.1.2 从官方安装器截图的 Claude 图标本体（裁剪区 `(221,250,451,480)`，230×230 像素）用 chroma 阈值分离内部与 1px 软 alpha 边缘——保留极细高光、去掉截图的奶油色背景（无白色外边），放大到 812px macOS 标准图标网格，外圈仅加标准阴影，不重绘。可用 `python3 scripts/build_claude_icon.py` 重现。
- `claude-official-installer.png`：用户提供的 macOS 官方 Claude 安装器窗口截图（1176×690），v1.1.2 图标本体的裁剪来源。
- `claude-official-touch-180.png`、`claude-official-star.svg`、`claude-official-touch-1024.png`：官网原始/参考资源（来源：`https://claude.com/product/overview` 引用的 icon 资源以及同域 `/apple-touch-icon.png`；1024 版为 1.0 官方样式预览，v1.1.2 已改由截图自身的 chroma 蒙版，不再借用该轮廓）。
- `dsh.icns`：DSH 原图标的备份。

## 限制

- 只支持 macOS。其他平台会停用，开关保持可读但不会改图标。
- 使用 macOS 的应用自定义图标机制，不会改写应用签名的安装内容；但 DSH 升级或重装后自定义图标可能被重置，重新打开本设置即可再次应用。
- 该开关只影响 DeepSeek Harness 这一个应用的图标。
