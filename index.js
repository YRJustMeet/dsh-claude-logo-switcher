/**
 * dsh-claude-logo-switcher — Host half.
 *
 * Persists a single volatile boolean in this profile's Config and applies the
 * matching macOS Dock icon through NSWorkspace. The Client settings section
 * edits that field through ctx.configForms; this file only reacts to the
 * resulting live value.
 */
import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { fileURLToPath } from 'node:url'
import { createRequire } from 'node:module'
import path from 'node:path'
import fs from 'node:fs'
import { CLAUDE_ICON_VARIANTS, detectMacOSVersion, selectClaudeIconVariant } from './macos.js'

const execFileAsync = promisify(execFile)
const ROOT = path.dirname(fileURLToPath(import.meta.url))

// Local directory bundles are linked from outside the DSH profile. Resolve
// the schema library from the running DSH installation instead of relying on
// Node walking up from this workspace directory.
function loadSchemastery() {
  const install = process.env.DSH_INSTALL_DIR
    ?? path.join(process.resourcesPath ?? '', 'app.asar', 'dsh', 'node_modules', '@deepseek-ai', 'dsh')
  return createRequire(path.join(install, 'package.json'))('@deepseek-ai/schemastery')
}
const z = loadSchemastery()

/** Complete .icns resources: version-matched Claude faces plus the DSH fallback. */
const CLAUDE_LIQUID_GLASS_ICON = path.join(ROOT, 'assets', 'claude.icns')
const CLAUDE_LEGACY_ICON = path.join(ROOT, 'assets', 'claude-legacy.icns')
const CLAUDE_MACOS27_ICON = path.join(ROOT, 'assets', 'claude-macos27.icns')
const DSH_ICON_FALLBACK = path.join(ROOT, 'assets', 'dsh.icns')

/** Host Config: the switch in Settings is the UI for this one field. */
export const Config = z.object({
  claudeIcon: z.boolean().default(true).volatile()
    .description('Use the Claude icon instead of the original DSH icon in the macOS Dock.'),
})

/** Find the current .app bundle from the running host executable. */
function appBundlePath() {
  if (process.platform !== 'darwin') return null
  let current = process.execPath
  while (current && current !== path.dirname(current)) {
    if (current.endsWith('.app')) return current
    current = path.dirname(current)
  }
  return fs.existsSync('/Applications/DeepSeek Harness.app') ? '/Applications/DeepSeek Harness.app' : null
}

/** Build JXA expression that sets a custom icon on one app bundle via AppKit. */
function jxaForIcon(iconPath, appPath) {
  return [
    "ObjC.import('AppKit');",
    `var image = $.NSImage.alloc.initWithContentsOfFile(${JSON.stringify(iconPath)});`,
    "if (!image) throw new Error('dsh-claude-logo-switcher: cannot load icon');",
    `var ok = $.NSWorkspace.sharedWorkspace.setIconForFileOptions(image, ${JSON.stringify(appPath)}, 0);`,
    "if (!ok) throw new Error('dsh-claude-logo-switcher: NSWorkspace refused the icon');",
    'String(ok);',
  ].join(' ')
}

async function setDockIcon(claudeIcon) {
  const appPath = appBundlePath()
  if (!appPath) return { applied: false, reason: 'unsupported-platform' }
  const defaultIcon = path.join(appPath, 'Contents', 'Resources', 'icon.icns')
  let iconPath = claudeIcon ? null : (fs.existsSync(defaultIcon) ? defaultIcon : DSH_ICON_FALLBACK)
  let selection = null
  if (claudeIcon) {
    const os = await detectMacOSVersion()
    const variant = selectClaudeIconVariant(os)
    iconPath = variant === CLAUDE_ICON_VARIANTS.liquidGlass ? CLAUDE_LIQUID_GLASS_ICON
      : variant === CLAUDE_ICON_VARIANTS.liquidGlass27 ? CLAUDE_MACOS27_ICON
      : CLAUDE_LEGACY_ICON
    selection = { variant, macOSVersion: os.version, detectedBy: os.source }
  }
  if (!fs.existsSync(iconPath)) return { applied: false, reason: 'icon-not-found' }
  await execFileAsync('/usr/bin/osascript', ['-l', 'JavaScript', '-e', jxaForIcon(iconPath, appPath)], { timeout: 20000 })
  // A custom icon is read by Dock when it loads the application tile. Restarting
  // Dock makes a switch visible immediately without restarting DSH itself.
  try {
    await execFileAsync('/usr/bin/killall', ['Dock'], { timeout: 5000 })
  } catch {
    // No Dock process (e.g. a remote session) is already a harmless outcome.
  }
  return { applied: true, ...(selection ?? {}) }
}

export function apply(ctx, config) {
  if (process.platform !== 'darwin') return
  let chain = Promise.resolve()
  const schedule = () => {
    const claudeIcon = config.claudeIcon.get() === true
    chain = chain.then(async () => {
      try {
        const result = await setDockIcon(claudeIcon)
        if (!result.applied) {
          ctx.logger?.warn?.('[dsh-claude-logo-switcher] icon not applied: %s', result.reason)
        } else if (result.variant && result.macOSVersion === null) {
          ctx.logger?.warn?.(
            '[dsh-claude-logo-switcher] macOS version could not be detected; selected the %s Claude icon',
            result.variant,
          )
        } else if (result.variant) {
          ctx.logger?.info?.(
            '[dsh-claude-logo-switcher] macOS %s (%s) → Claude %s icon',
            result.macOSVersion, result.detectedBy, result.variant,
          )
        }
      } catch (error) {
        ctx.logger?.warn?.('[dsh-claude-logo-switcher] failed to change Dock icon: %s', error instanceof Error ? error.message : String(error))
      }
    })
  }
  // The volatile Config field updates in place, so the same plugin instance
  // applies every switch without a reboot or profile recomposition.
  ctx.on('loader/volatile-update', schedule)
  schedule()
}
