# dsh-claude-logo-switcher

在 macOS 的 DeepSeek Harness（DSH）里，用一个设置开关在 **DSH 原 Logo** 与 **按系统版本自适应的 Claude Logo** 之间切换程序坞图标。

[中文](#dsh-claude-logo-switcher) · [English](#english)

<p align="center">
  <img src="assets/claude-adaptive-preview.png" width="760" alt="Classic icon on macOS 15 and earlier, Liquid Glass on macOS 26, new macOS 27 icon on 27 and later">
</p>

<p align="center">
  <sub><b>macOS 15 及更早</b> · 经典暖橙颗粒版 &nbsp;&nbsp;→&nbsp;&nbsp; <b>macOS 26</b> · Liquid Glass &nbsp;&nbsp;→&nbsp;&nbsp; <b>macOS 27 及更新</b> · 新版</sub>
</p>

<p align="center">
  <img src="assets/dsh-preview.png" width="120" alt="DSH icon">
  &nbsp;&nbsp;↔&nbsp;&nbsp;
  <img src="assets/claude-preview.png" width="120" alt="Claude Liquid Glass icon">
  &nbsp;&nbsp;/&nbsp;&nbsp;
  <img src="assets/claude-legacy-preview.png" width="120" alt="Claude classic icon">
</p>

## 功能（v2.3.0）

- 在 **设置 → DSH ↔ Claude Logo** 中一键切换；
- **打开时自动识别当前 macOS 产品版本**：每次应用都会先调用 `/usr/bin/sw_vers -productVersion`，再按主版本选择图标，而不是写死当前机器或只识别一次；
- **macOS 15 及更早 → 经典哑光/颗粒版 Claude 图标**：直接从新提供的 1372×1382 大图提取柔和渐变、奶油白星芒和全部细颗粒纹理，只在外轮廓做亚像素抠图，再缩到标准 824px 图标主体并加系统风格软阴影；
- **macOS 26 → Mango Glass 液态玻璃版**：保留真实 macOS 26 截图里橙底白星与桃粉/暖橙边缘高光，原生 824px 像素 1:1 放入 1024px 网格，仅重算透明抗锯齿边缘；
- **macOS 27 及更新 → 新版液态玻璃**：使用用户提供的 macOS 27 原厂 Claude 截图，824px 图标 1:1 放入 1024px 网格，保留新的橙底、白星与边缘高光；

- 版本无法读取时保守回退到兼容性更好的经典图标；关闭时恢复 DSH 应用自带图标；
- 选择保存在当前 DSH profile；切换时自动刷新 Dock，无需重启 DSH；只支持 macOS。

| 检测到的 macOS 主版本 | `variant` | 运行时资源 |
| --- | --- | --- |
| ≤ 15（如 14.7、15.0、15.7.1） | `legacy` | `assets/claude-legacy.icns` |
| 26（如 26.0、26.5.1） | `liquid-glass` | `assets/claude.icns` |
| ≥ 27（如 27.0、27.3.1、30.2.1） | `liquid-glass-27` | `assets/claude-macos27.icns` |
| 未知 | `legacy`（安全回退） | `assets/claude-legacy.icns` |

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

1. 打开 **设置 → DSH ↔ Claude Logo**；
2. 打开或关闭 **使用 Claude Logo**。

保持打开即可：换到 macOS 15、macOS 26 或 macOS 27 的机器、或 DSH 升级后重新应用时，插件会按当时检测到的系统版本选对应图标，不需要用户再手动选经典/玻璃版本。

## 实现

Host 插件把 volatile 布尔字段 `claudeIcon` 写进当前 profile 的 Config；Client 设置页通过 `ctx.configForms` 读写。值变化后，Host 先运行 `macos.js` 检测版本，再用 macOS `NSWorkspace.setIconForFileOptions` 给当前 `DeepSeek Harness.app` 设置匹配的 `.icns`，并让 Dock 重新载入。

- 不修改应用主程序、不注入代码、不联网；只读取系统版本与插件自己的图标资源；
- `sw_vers` 不可用时依次回退到 `process.getSystemVersion()` 和 Darwin 内核版本映射；版本读取失败时才回退经典图标；
- 使用 macOS 的应用自定义图标机制，DSH 升级、重装或移动应用后可能被重置，重新打开设置即可再次应用；
- 运行时资源都在 `assets/`：`claude.icns` 是 macOS 26 Liquid Glass 版，`claude-legacy.icns` 是经典版，`claude-macos27.icns` 是 macOS 27 新版，对应的 1024px RGBA 预览分别为 `claude-preview.png`、`claude-legacy-preview.png`、`claude-macos27-preview.png`；截图源在 `assets/`。DSH 图标只在关闭开关时恢复。

重新生成图标（需要 Python 3、Pillow、NumPy 与 macOS 自带的 `iconutil`）：

```sh
python3 scripts/build_claude_icon.py   # Mango Glass → claude.icns / claude-preview.png
python3 scripts/build_legacy_icon.py   # 经典颗粒版 → claude-legacy.icns / claude-legacy-preview.png
python3 scripts/build_claude_icon27.py # macOS 27 版 → claude-macos27.icns / claude-macos27-preview.png
```

运行测试：

```sh
npm test             # Node：版本解析、macOS 15 / 26 / 27 边界、Darwin 回退
npm run test:icons   # Python：ICNS 分块、透明通道、两版图标的视觉差异
```

测试依赖 Node.js；图标测试与重新构建还需要 Python 3、Pillow、NumPy。npm 脚本本身没有第三方依赖。

更多说明见 [docs/DETAIL.md](docs/DETAIL.md)。

## 兼容性

- macOS（桌面版 DSH 可在 Dock 运行）
- DeepSeek Harness（需要 Mac 桌面版）

## 免责声明

这是社区插件，与 DeepSeek、Anthropic 均无隶属或官方关系。DeepSeek Harness、DSH 与 Claude 的名称和图标归各自权利人所有。

## License

[MIT](LICENSE)

---

## English

A small macOS DeepSeek Harness settings plugin that switches the Dock icon between the original DSH logo and a **version-aware Claude icon**.

- **macOS 15 and earlier → classic Claude artwork:** the warm salmon field, cream starburst, soft shading and grain speckles come from the newly supplied large render. Only the outer contour is matted; the artwork is resampled to the standard 824px tile and gets a soft macOS-style shadow.
- **macOS 26 and later → Mango Glass:** the orange glass tile, white starburst and Liquid Glass rim highlights come from the supplied macOS 26 screenshot, with the native 824px body placed 1:1 on the icon grid and only the antialiased contour rebuilt.
- The running macOS product version is detected whenever the icon is applied (`sw_vers -productVersion`, with embedded-system and Darwin-release fallbacks). An unreadable version falls back to the classic icon. Unknown future versions are selected by numeric major version, not by a hard-coded list.
- Open **Settings → DSH ↔ Claude Logo**, then toggle **Use the Claude logo**. The choice is stored in the current DSH profile. The version-appropriate icon is chosen automatically each time it is applied — no manual “legacy / glass” switch is needed.
- Works only on macOS. It does not modify the app's main code, make network requests, or read unrelated files.
- Uses macOS's custom app-icon mechanism; a DSH upgrade or reinstall may reset the icon — reopen the setting to apply it again.

```sh
dsh plugin --profile desktop add github:YRJustMeet/dsh-claude-logo-switcher
```

Not affiliated with DeepSeek or Anthropic. All names and icons belong to their respective owners.

## Development

The plugin has no npm runtime dependencies. `macos.js` is deliberately isolated from Electron/DSH APIs so the version policy can be unit-tested with Node's built-in test runner. The Python checks validate the ICNS container structure and the two distinct icon renders; macOS `iconutil` is only needed when rebuilding the icon bundles.
