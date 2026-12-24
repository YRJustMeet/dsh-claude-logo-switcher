/**
 * macOS version detection for the Claude icon chooser.
 *
 * `sw_vers -productVersion` is the authoritative marketing version.  This is
 * intentionally separate from the Darwin kernel major: macOS 15 is Darwin 24
 * while macOS 26 is Darwin 25, so a single offset cannot describe both.
 */
import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import os from 'node:os'

const execFileAsync = promisify(execFile)

/** First marketing release that ships the Liquid Glass icon treatment. */
export const LIQUID_GLASS_MIN_MAJOR = 26

/** macOS 27 ships a refreshed Liquid Glass Claude icon. */
export const MACOS_27_MIN_MAJOR = 27

export const CLAUDE_ICON_VARIANTS = Object.freeze({
  legacy: 'legacy',
  liquidGlass: 'liquid-glass',
  liquidGlass27: 'liquid-glass-27',
})

/** Parse `sw_vers`-style versions such as "15.7.1", "26.5.1" or "26". */
export function parseMacOSVersion(raw) {
  if (typeof raw !== 'string') return null
  const match = raw.trim().match(/^(\d+)(?:\.(\d+))?(?:\.(\d+))?/)
  if (!match) return null
  const major = Number(match[1])
  const minor = match[2] === undefined ? null : Number(match[2])
  const patch = match[3] === undefined ? null : Number(match[3])
  if (!Number.isSafeInteger(major) || major < 1) return null
  const parts = [major, minor, patch].filter((part) => part !== null)
  return { major, minor, patch, version: parts.join('.') }
}

/**
 * Convert the Darwin kernel release to a macOS marketing major as a fallback
 * for environments where neither `sw_vers` nor Electron's system-version API
 * is reachable.  Up to macOS 15 the marketing major is Darwin - 9; from macOS
 * 26 (Darwin 25) onward the two numbering schemes differ by +1.
 */
export function macOSMajorFromDarwin(release) {
  const match = typeof release === 'string' ? release.trim().match(/^(\d+)/) : null
  if (!match) return null
  const darwin = Number(match[1])
  if (!Number.isSafeInteger(darwin) || darwin < 20) return null
  return darwin >= 25 ? darwin + 1 : darwin - 9
}

/**
 * Detect the running Mac's product version.  Returns `{ platform, version,
 * major, source }`; `version` is null when the version could not be read.
 */
export async function detectMacOSVersion() {
  const platform = process.platform
  if (platform !== 'darwin') return { platform, version: null, major: null, source: 'unsupported-platform' }

  try {
    const { stdout } = await execFileAsync('/usr/bin/sw_vers', ['-productVersion'], { timeout: 2000 })
    const parsed = parseMacOSVersion(stdout)
    if (parsed) return { platform, version: parsed.version, major: parsed.major, source: 'sw_vers' }
  } catch {
    // Fall through to APIs embedded in the running host.
  }

  try {
    const raw = typeof process.getSystemVersion === 'function' ? process.getSystemVersion() : ''
    const parsed = parseMacOSVersion(raw)
    if (parsed) return { platform, version: parsed.version, major: parsed.major, source: 'process.getSystemVersion' }
  } catch {
    // Fall through to the kernel release mapping.
  }

  const major = macOSMajorFromDarwin(os.release())
  if (major !== null) {
    return { platform, version: `${major} (from Darwin ${os.release()})`, major, source: 'darwin-release' }
  }
  return { platform, version: null, major: null, source: 'unknown' }
}

/**
 * macOS 15 and earlier use the classic matte icon. macOS 26 uses the first
 * Liquid Glass icon and macOS 27+ uses the refreshed macOS 27 artwork.
 * An undetectable version falls back to the legacy icon, which is safe on
 * every supported macOS release.
 */
export function selectClaudeIconVariant(detection) {
  const major = typeof detection === 'number' ? detection : detection?.major
  if (!Number.isFinite(major)) return CLAUDE_ICON_VARIANTS.legacy
  if (major >= MACOS_27_MIN_MAJOR) return CLAUDE_ICON_VARIANTS.liquidGlass27
  if (major >= LIQUID_GLASS_MIN_MAJOR) return CLAUDE_ICON_VARIANTS.liquidGlass
  return CLAUDE_ICON_VARIANTS.legacy
}
