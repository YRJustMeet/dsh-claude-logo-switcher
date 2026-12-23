# DSH ↔ Claude Logo 切换

在 macOS 上把 DeepSeek Harness 的程序坞图标在 **DSH 原图标** 与 **Claude 图标** 之间一键切换。

## 使用

1. 打开 **设置**。
2. 在设置左侧选择 **DSH ↔ Claude Logo**。
3. 打开或关闭 **使用 Claude 图标** 开关。

- 打开：使用 Claude 的橙色星芒图标（按 macOS 标准图标网格重绘，带标准留白与阴影）。
- 关闭：恢复 DSH 自带的原图标。
- 选择会保存到当前 DSH profile，并在下次启动时自动应用。
- 切换时 Dock 会短暂刷新一次，不需要重启 DSH。

## 实现说明

Host 插件把 `claudeIcon` 声明为 profile Config 中的 volatile 布尔字段；Client 设置页通过 `ctx.configForms` 读写该字段。Host 收到值变化后，用 macOS `NSWorkspace.setIconFileOptions` 给当前 `DeepSeek Harness.app` 设置自定义图标，并让 Dock 重新载入图标。

图标资源在 `assets/` 中：

- `claude.icns`：按 claude.com 官网样式重绘的 Claude 图标——橙底（`#D97757`）+ 奶油色星芒（取自官网 `/apple-touch-icon.png` 的 App 图标样式，星形来自官网 `/icon.svg`），置于 macOS 标准 812px 图标网格内，带透明留白与标准阴影。
- `claude-official-touch-180.png` 与 `claude-official-star.svg`：官网原始参考资源（来源：`https://claude.com/product/overview` 引用的 icon 资源以及同域 `/apple-touch-icon.png`）。
- `dsh.icns`：DSH 原图标的备份。

## 限制

- 只支持 macOS。其他平台会停用，开关保持可读但不会改图标。
- 使用 macOS 的应用自定义图标机制，不会改写应用签名的安装内容；但 DSH 升级或重装后自定义图标可能被重置，重新打开本设置即可再次应用。
- 该开关只影响 DeepSeek Harness 这一个应用的图标。
