import test from 'node:test'
import assert from 'node:assert/strict'
import {
  CLAUDE_ICON_VARIANTS,
  LIQUID_GLASS_MIN_MAJOR,
  MACOS_27_MIN_MAJOR,
  macOSMajorFromDarwin,
  parseMacOSVersion,
  selectClaudeIconVariant,
} from '../macos.js'

test('parses sw_vers output with trailing whitespace', () => {
  assert.deepEqual(parseMacOSVersion('15.7.1\n'), { major: 15, minor: 7, patch: 1, version: '15.7.1' })
  assert.deepEqual(parseMacOSVersion(' 26.5.1 '), { major: 26, minor: 5, patch: 1, version: '26.5.1' })
  assert.deepEqual(parseMacOSVersion('26'), { major: 26, minor: null, patch: null, version: '26' })
  assert.deepEqual(parseMacOSVersion('26.0.0'), { major: 26, minor: 0, patch: 0, version: '26.0.0' })
})

test('rejects unusable version strings', () => {
  for (const value of [null, undefined, '', '   ', 'abc', '0.1', '-26', 26]) {
    assert.equal(parseMacOSVersion(value), null)
  }
})

test('macOS 15 and earlier select the classic icon', () => {
  for (const raw of ['11.7.10', '12.7.6', '13.7.8', '14.7.4', '15.0', '15.5', '15.7.1']) {
    assert.equal(selectClaudeIconVariant(parseMacOSVersion(raw)), CLAUDE_ICON_VARIANTS.legacy, raw)
  }
})

test('macOS 26 selects the Liquid Glass icon', () => {
  assert.equal(LIQUID_GLASS_MIN_MAJOR, 26)
  for (const raw of ['26.0', '26.0.0', '26.5.1']) {
    assert.equal(selectClaudeIconVariant(parseMacOSVersion(raw)), CLAUDE_ICON_VARIANTS.liquidGlass, raw)
  }
})

test('macOS 27 and newer select the macOS 27 Liquid Glass icon', () => {
  assert.equal(MACOS_27_MIN_MAJOR, 27)
  for (const raw of ['27.0', '27.3.1', '28.0', '30.2.1']) {
    assert.equal(selectClaudeIconVariant(parseMacOSVersion(raw)), CLAUDE_ICON_VARIANTS.liquidGlass27, raw)
  }
})

test('unknown or undetectable versions safely fall back to classic', () => {
  for (const value of [null, undefined, {}, { major: null }, { major: NaN }, { major: '26' }]) {
    assert.equal(selectClaudeIconVariant(value), CLAUDE_ICON_VARIANTS.legacy)
  }
})

test('Darwin fallback handles the numbering break at macOS 26', () => {
  assert.equal(macOSMajorFromDarwin('24.6.0'), 15)
  assert.equal(macOSMajorFromDarwin('23.6.0'), 14)
  assert.equal(macOSMajorFromDarwin('25.5.0'), 26)
  assert.equal(macOSMajorFromDarwin('26.0.0'), 27)
  assert.equal(macOSMajorFromDarwin('nonsense'), null)
  assert.equal(macOSMajorFromDarwin(''), null)
})
