# DSH ↔ Claude Logo 切换

在 macOS 上把 DeepSeek Harness 的程序坞图标在 **DSH 原图标** 与 **按 macOS 版本自适应的 Claude 图标** 之间一键切换。

## 使用

1. 打开 **设置** → **DSH ↔ Claude Logo**。
2. 打开 **使用 Claude Logo**：立即识别当前 macOS 版本并应用对应的 Claude 图标；关闭：恢复 DSH 原图标。
3. 选择保存在当前 DSH profile；下次应用、重启或升级后重新应用时，会重新检测运行环境的版本。

切换时 Dock 会短暂刷新一次，不需要重启 DSH。插件只支持 macOS，不修改应用签名内容。DSH 升级或重装后如自定义图标被重置，重新点一下开关即可。

## 版本自适应（v2.2.0）

| macOS 产品版本 | 选择 | 外观 |
| --- | --- | --- |
| 15 及更早（如 14.7、15.7.1） | `legacy` | 经典哑光图标：偏暖的珊瑚橙渐变、略带奶油色的星芒、柔和内阴影和细颗粒纸感纹理，没有液态玻璃高光边。 |
| 26 及更新（如 26.0、26.5.1、27.0） | `liquid-glass` | Mango Glass 图标：高饱和亮橙玻璃底、纯白星芒、桃粉至暖橙的约 12–15px 边缘高光，体现 macOS 26 的 Liquid Glass 处理。 |
| 无法读取 | `legacy` | 保守回退到在各版本都更稳妥的经典图标。 |

判定边界在 `macos.js`：`LIQUID_GLASS_MIN_MAJOR = 26`，`major >= 26 → liquid-glass`，否则 `legacy`。比较的是数值主版本，所以 26 的补丁版本（26.0、26.5.1）都命中玻璃图标，而 15.x、16、25 等低于阈值的版本不会误命中。

### 版本检测顺序

1. **首选 `/usr/bin/sw_vers -productVersion`**（2 秒超时）：这是 macOS 官方产品版本，例如 `15.7.1` 或 `26.5.1`。不能从 Darwin 内核号直接加减固定值：macOS 15 是 Darwin 24，而 macOS 26 是 Darwin 25。
2. 回退到 Electron 宿主提供的 `process.getSystemVersion()`。
3. 再回退到 `os.release()` 的 Darwin 主版本映射：Darwin 20–24 → macOS 11–15（`darwin - 9`）；Darwin 25 起 → 对应下一年度命名（`darwin + 1`，如 Darwin 25.5.0 → 26）。
4. 全部失败才使用经典图标；Host 日志会注明检测到的版本、来源与最终选择的变体。日志只针对本地诊断，不联网。

导出函数：`parseMacOSVersion(raw)`、`macOSMajorFromDarwin(release)`、`detectMacOSVersion()`、`selectClaudeIconVariant(detection)`、`CLAUDE_ICON_VARIANTS`。检测和选择函数均为纯逻辑/只读逻辑，便于单元测试。

## 运行时选择

Host 插件声明 volatile 布尔字段 `claudeIcon`；Client 设置页只负责展示与写这个开关，不包含按机器写死的图标选择。值变化时：

- `claudeIcon === false`：恢复 `DeepSeek Harness.app/Contents/Resources/icon.icns`（或内置备份 `assets/dsh.icns`）。
- `claudeIcon === true`：先调用 `detectMacOSVersion()`，再选 `assets/claude-legacy.icns` 或 `assets/claude.icns`，通过 `NSWorkspace.setIconForFileOptions` 应用，随后刷新 Dock。
- 应用成功且检测到版本时，日志格式为 `macOS <version> (<source>) → Claude <variant> icon`。

## 资源：两个 Claude 版本 + 一个 DSH 恢复版

- `assets/claude.icns`：**macOS 26+ Mango Glass** 运行时资源，由 `scripts/build_claude_icon.py` 生成；`assets/claude-preview.png` 是同一成品 1024×1024 RGBA 预览。源 `assets/claude-official-liquid-glass.png` 为 922×942 无损 PNG，原主题位于 `(48,52)–(871,875)`（824×824）；原生主体 1:1 放在 `(100,100)`，只重建亚像素透明边缘并加标准 macOS 软阴影。不要用旧版官网图或重新拟合圆角来替代它。
- `assets/claude-legacy.icns`：**macOS ≤15 经典版** 运行时资源，由 `scripts/build_legacy_icon.py` 生成；`assets/claude-legacy-preview.png` 是 1024×1024 RGBA 预览。源 `assets/claude-official-legacy.png` 是用户提供的 1372×1382 大图（WebP 无损解码后存 PNG）。主体视觉不是玻璃：有奶油白星芒、柔和暖橙渐变、颗粒纸感与轻微内阴影。
- `assets/dsh.icns`：DSH 原图标备份；关闭时优先使用应用包内 `Contents/Resources/icon.icns`。
- `assets/claude-official-touch-*.png`、`claude-official-installer.png`、`claude-official-star*.svg`、`claude-official-dark-dock.png`：更早版本来源/参考存档，不参与 v2.2.0 的运行时选择或新经典版构建。

两份 `.icns` 都包含 16、32、64、128、256、512、1024px 的 PNG 表示；构建需要 Python 3、Pillow、NumPy 和 macOS 自带 `iconutil`。

### 经典版构建：保留大图质感，只分离外轮廓

`scripts/build_legacy_icon.py` 的步骤：

1. 读取新的 1372×1382 截图源；主体是柔和的哑光颗粒图标，底色为带渐变的鲑橙色，白色星芒边缘柔和且有奶油色层次，因此不能沿用 v2.1.0 玻璃版针对亮边/黑底的红色阈值抠像（会把渐变压平）。
2. 以 `R > 100` 得到主体范围；5×5 腐蚀得到确定不透明内部，5×5 膨胀得到可能覆盖范围，两者之间只有一条窄轮廓带需要透明度。
3. 只用局部 11×11 的红通道最小/最大值估计背景与前景端点，在轮廓带上计算亚像素覆盖率；远离内部的压缩噪声丢弃。内部（包括橙底渐变、全部颗粒与白星）的 RGB 原封不动。
4. 部分覆盖的外沿借用附近内部颜色，避免深色截图底在浅色壁纸/程序坞上形成黑边；透明区域颜色归零。
5. 将 RGBA 外轮廓裁切后以 Lanczos 缩到 824×824，放到透明 1024×1024 标准网格的 `(100,100)`；这一步保留全部纹理，只缩放主体。随后仅在轮廓下面叠加软阴影（Gaussian 16、下移 10px、强度 80/255），不经过内部像素。成品 Alpha 画布 bbox 约 `(67,77)–(957,967)`。

```sh
# 生成 Mango Glass（macOS 26+）
python3 scripts/build_claude_icon.py
# 生成经典颗粒版（macOS 15 及更早）
python3 scripts/build_legacy_icon.py
```

## 历史

- v1.x：从官网资源与安装器截图试验提取 Claude 图标。
- v2.0.0：官网 apple-touch 图加拟合超椭圆蒙版版本。
- v2.1.0：按 macOS 26 截图改为原生 824px 像素直取 + 亚像素 alpha 抠图，保留液态玻璃细节。
- v2.2.0：按运行中的 macOS 版本自动选择图标；新增用户提供的经典颗粒版大图、独立的经典版 `.icns`、版本检测模块/回退链/测试与自适应设置文案。macOS 26.5.1 实机继续使用 Mango Glass；≤15 的规则由单元测试覆盖。

- v2.3.0：新增 macOS 27+ 独立图标 `assets/claude-macos27.icns`（自用户提供的 958×956 macOS 27 原厂截图提取 824×824 图标，1:1 放入 1024px 网格）；选择逻辑：≤15 legacy，26 liquid-glass，≥27 liquid-glass-27，未知回退 legacy。
