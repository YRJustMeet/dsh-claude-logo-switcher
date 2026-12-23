# dsh-claude-logo-switcher

在 macOS 的 DeepSeek Harness（DSH）里，用一个设置开关在 **DSH 原 Logo** 与 **Claude 官方 Logo** 之间切换程序坞图标。

[中文](#dsh-claude-logo-switcher) · [English](#english)

<p align="center">
  <img src="assets/dsh-preview.png" width="120" alt="DSH icon">
  &nbsp;&nbsp;↔&nbsp;&nbsp;
  <img src="assets/claude-preview.png" width="120" alt="Claude icon">
</p>

## 功能

- 在 **设置 → DSH ↔ Claude Logo** 中一键切换；
- 打开：使用 claude.com 官网的 Claude App 图标（`/apple-touch-icon.png`：橙底 + 奶油白星芒），以从 macOS Dock 实测拟合的超椭圆轮廓（n=4.5）+ 4× 超采样蒙版重建，配 macOS 标准网格与柔和阴影；
- 关闭：恢复 DSH 应用自带图标；
- 选择保存到当前 DSH profile，下次启动继续生效；
- 切换时自动刷新 Dock，不需要重启 DSH；
- 只支持 macOS；其他平台不会修改任何图标。

## 安装

在 DSH Desktop 的 **插件** 页面点 **Add plugin**，填入已发布的仓库地址；或者：

```sh
dsh plugin --profile desktop add github:YRJustMeet/dsh-claude-logo-switcher
```

链接安装（本地开发）：

```sh
dsh plugin --profile desktop add link:/absolute/path/to/dsh-claude-logo-switcher
```

## 使用

1. 打开 **设置**；
2. 左侧选择 **DSH ↔ Claude Logo**；
3. 打开或关闭 **使用 Claude Logo**。

## 实现

Host 插件把一个 volatile 布尔字段 `claudeIcon` 写进当前 profile 的 Config；Client 设置页通过 `ctx.configForms` 读写它。值变化后，Host 用 macOS `NSWorkspace` 给 `DeepSeek Harness.app` 设置自定义图标，并让 Dock 重新载入。

- 不修改应用主程序、不注入代码、不联网、不读取其他文件；
- 使用 macOS 的应用自定义图标机制，所以 DSH 升级或重装后可能被重置，重新打开设置即可再次应用；
- 图标资源都在 `assets/`：`claude-official-touch-current.png` 是 claude.com 官网 App 图标，`claude-official-star-current.svg` 是官网星芒矢量；`scripts/build_claude_icon.py` 将其重采样到 812px 并用 4× 超采样超椭圆蒙版重建边缘；DSH 图标只在关闭开关时恢复。

更多说明见 [docs/DETAIL.md](docs/DETAIL.md)。

## 兼容性

- macOS
- DeepSeek Harness（需要能在 macOS Dock 里运行桌面版）

## 免责声明

这是社区插件，与 DeepSeek、Anthropic 均无隶属或官方关系。DeepSeek Harness、DSH 与 Claude 的名称和图标归各自权利人所有。

## License

[MIT](LICENSE)

---

## English

A small macOS DeepSeek Harness settings plugin that switches the Dock icon between the original DSH logo and the official Claude logo.

- Open Settings → **DSH ↔ Claude Logo**, then toggle **Use the Claude logo**.
- The choice is stored in the current DSH profile and applied again on the next launch.
- Works only on macOS. It does not modify the app's main code, make network requests, or read unrelated files.
- The Claude option uses the icon itself cropped from the official macOS Claude installer screenshot (native orange tile, white starburst, and its very fine Liquid Glass edge highlight), placed on the standard macOS icon grid with a soft shadow.
- Uses macOS's custom app-icon mechanism; a DSH upgrade or reinstall may reset the icon — reopen the setting to apply it again.

```sh
dsh plugin --profile desktop add github:YRJustMeet/dsh-claude-logo-switcher
```

Not affiliated with DeepSeek or Anthropic. All names and icons belong to their respective owners.
