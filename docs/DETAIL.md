# DSH ↔ Claude Logo 切换

在 macOS 上把 DeepSeek Harness 的程序坞图标在 **DSH 原图标** 与 **Claude 图标** 之间一键切换。

## 使用

1. 打开 **设置**。
2. 在设置左侧选择 **DSH ↔ Claude Logo**。
3. 打开或关闭 **使用 Claude 图标** 开关。

- 打开：使用 macOS 官方 Claude 安装器截图中的 Claude 图标本体——橙色底、白色星芒，保留原生 Liquid Glass 边缘极细高光；仅套 macOS 标准图标网格与软阴影（v1.1.2 / v2.0.0：不再重绘）。
- 关闭：恢复 DSH 自带的原图标。
- 选择会保存到当前 DSH profile，并在下次启动时自动应用。
- 切换时 Dock 会短暂刷新一次，不需要重启 DSH。

## 实现说明

Host 插件把 `claudeIcon` 声明为 profile Config 中的 volatile 布尔字段；Client 设置页通过 `ctx.configForms` 读写该字段。Host 收到值变化后，用 macOS `NSWorkspace.setIconFileOptions` 给当前 `DeepSeek Harness.app` 设置自定义图标，并让 Dock 重新载入图标。

图标资源在 `assets/` 中：

- `claude.icns`：v2.0.0 从官方安装器截图的 Claude 图标本体按精确边界裁剪（裁剪区 `(222,251,450,478)`，228×227 像素），再套用干净的 812px macOS 圆角蒙版——不用颜色阈值生成 alpha（避免毛边），蒙版也不放大（避免白色外圈）；保留截图原生的极细高光，仅加标准阴影。可用 `python3 scripts/build_claude_icon.py` 重现。
- `claude-official-installer.png`：用户提供的 macOS 官方 Claude 安装器窗口截图（1176×690），v2.0.0 图标本体的裁剪来源。
- `claude-official-touch-180.png`、`claude-official-star.svg`、`claude-official-touch-1024.png`：官网原始/参考资源（来源：`https://claude.com/product/overview` 引用的 icon 资源以及同域 `/apple-touch-icon.png`；1024 版为 1.0 官方样式预览，v2.0.0 使用其干净圆角轮廓做最终蒙版）。
- `dsh.icns`：DSH 原图标的备份。

## 限制

- 只支持 macOS。其他平台会停用，开关保持可读但不会改图标。
- 使用 macOS 的应用自定义图标机制，不会改写应用签名的安装内容；但 DSH 升级或重装后自定义图标可能被重置，重新打开本设置即可再次应用。
- 该开关只影响 DeepSeek Harness 这一个应用的图标。

- v2.0.0：为消除截图放大后 1–2px 浅色抗锯齿形成的白边，将圆角轮廓向内收 7px；保留顶部极细的暖色高光，不再使用像素阈值生成的毛边。

- v2.0.0：按截图实测（228px 宽时圆角约 58px）将 812px 圆角蒙版半径定为 207px、取消 7px inset；这样匹配 macOS 实际圆角曲线，不再在四角露出浅色背景。

- v2.0.0：按用户提供的深色底官方 Claude 截图优化。直接使用 568×586 Dock 截图中的 206×206 原厂图标本体（裁剪区 `(193,331,401,539)` 保留 1px 抗锯齿），亮度通道生成 alpha，保留真实 macOS squircle 曲率、橙色渐变与极细高光；不再用人工圆角半径拟合。来源文件 `assets/claude-official-dark-dock.png`。

- v2.0.0：在 v1.3.0 的深色 Dock 截图轮廓上，将 alpha 外缘再向内收 2 个源像素，消除放大后最后一圈浅色白边；保留顶部非常细的暖橙高光。

- v2.0.0：修正 v1.3.1 的锯齿、光晕丢失与缩小问题。对深色 Dock 截图 alpha 向内收 2 源像素后裁到紧致包围盒并放大回完整 812px 占位。映射到 1024 的 alpha 用 1.2px Gaussian 羽化，边缘平滑并恢复极细光晕。

- v2.0.0：用深色截图轮廓拟合出的超椭圆（n=4.5，IoU 0.9898）重新生成 4x 超采样 alpha 蒙版，消除低分辨率截图放大后的四角锯齿；body 仍取截图并放大到完整 812px 占位，0.6px 羽化保留极细液态玻璃光晕。

- v2.0.0：按用户要求严格采用 claude.com 官网图标。图像源改为官网 `/apple-touch-icon.png`（官网 App 图标的橙底+奶油白星芒，#D97757 体系），高分辨率重采样至 812px；轮廓使用由深色 Dock 截图拟合的 Apple 超椭圆 n=4.5，4x 超采样 alpha、0.6px feather，标准 softened shadow，无白边无锯齿。仍保留 `/icon.svg` 与深色截图为验证参考。

- v2.0.0 最终稿的图标来源为官网 `/apple-touch-icon.png`（也保存了官网 `/icon.svg` 作为星芒矢量参考）；SHA-256 / 尺寸：apple-touch 180×180；官网图标色为橙底暖色渐变与奶油白星芒。
