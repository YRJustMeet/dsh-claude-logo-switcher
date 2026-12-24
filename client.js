window.__ModuleLoader__.load({
  id: 'dsh-claude-logo-switcher',
  factory(require) {
    const React = require('react');
    const h = React.createElement;
    const NS = 'dshClaudeLogoSwitcher';

    const dictionaries = {
      zh: {
        nav: 'DSH ↔ Claude Logo',
        title: 'DSH ↔ Claude Logo',
        intro: '在 DSH 与 Claude 的官方 Logo 之间切换 macOS 程序坞图标。切换后立即生效，并保存到当前 DSH profile。',
        toggle: '使用 Claude Logo',
        description: '打开：自动识别 macOS 版本——macOS 15 及更早使用经典暖橙颗粒星芒，macOS 26 及更新使用 Liquid Glass 液态玻璃图标；关闭：DSH 原 Logo。',
        currentClaude: '当前：Claude Logo · 打开时会按系统版本自动选择图标',
        currentDsh: '当前：DSH 原 Logo',
        loading: '正在读取设置…',
        unavailable: '这项设置在当前的 DSH profile 中不可用。',
        readOnly: '当前 profile 不允许修改设置。',
        saving: '正在切换…',
        saveFailed: '切换没有保存，请重试。',
        note: '若程序坞短暂刷新属正常现象。DSH 升级后重新打开本设置可再次应用。',
      },
      en: {
        nav: 'Logo switcher',
        title: 'DSH ↔ Claude logo',
        intro: 'Switch the macOS Dock icon between the original DSH logo and the Claude logo. The Claude artwork adapts to this Mac’s macOS version. Changes apply immediately and are saved to this DSH profile.',
        toggle: 'Use the Claude logo',
        description: 'On: adapts to your macOS version — the classic warm, grainy orange starburst on macOS 15 and earlier, or the Liquid Glass icon on macOS 26 and later. Off: the original DSH logo.',
        currentClaude: 'Current: Claude logo · artwork is selected automatically from the macOS version',
        currentDsh: 'Current: original DSH logo',
        loading: 'Reading settings…',
        unavailable: 'This setting is unavailable in the current DSH profile.',
        readOnly: 'The current profile does not allow configuration changes.',
        saving: 'Switching…',
        saveFailed: 'The change was not saved. Please try again.',
        note: 'A brief Dock refresh is normal. After a DSH update, reopen this setting to apply the icon again.',
      },
    };

    return {
      inject: ['slots', 'configForms', 'locale'],
      apply(ctx) {
        ctx.effect(() => ctx.locale.register(NS, dictionaries), 'dsh-claude-logo-switcher: dictionaries');
        const t = ctx.locale.bind(NS);
        const form = ctx.configForms.get('dsh-claude-logo-switcher');

        function DockIconSection() {
          const [snapshot, setSnapshot] = React.useState(() => form.getSnapshot());
          const [busy, setBusy] = React.useState(false);
          const [error, setError] = React.useState(null);

          React.useEffect(() => form.subscribe(() => setSnapshot(form.getSnapshot())), []);

          const ready = snapshot.status === 'ready';
          const writable = snapshot.writable !== false;
          const on = snapshot.value?.claudeIcon === true;
          const disabled = !ready || !writable || busy;

          const toggle = React.useCallback(async () => {
            if (disabled) return;
            setBusy(true);
            setError(null);
            try {
              const accepted = await form.set('claudeIcon', !on);
              if (!accepted) setError(t('saveFailed'));
            } catch (cause) {
              setError(t('saveFailed'));
            } finally {
              setBusy(false);
            }
          }, [disabled, on, t]);

          return h('section', { style: { maxWidth: 720, padding: '4px 0 24px' } },
            h('h2', { style: {
              margin: '0 0 8px', fontSize: 22, fontWeight: 600, lineHeight: 1.4,
              color: 'var(--dsw-alias-label-primary)',
            } }, t('title')),
            h('p', { style: {
              margin: '0 0 20px', fontSize: 14, lineHeight: 1.65,
              color: 'var(--dsw-alias-label-secondary)',
            } }, t('intro')),
            h('div', {
              role: 'group',
              'aria-label': t('title'),
              style: {
                display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 24,
                padding: '16px 18px', borderRadius: 12,
                border: '1px solid var(--dsw-alias-border-l1)',
                background: 'var(--dsw-alias-bg-layer-2)',
              },
            },
              h('div', { style: { minWidth: 0 } },
                h('div', { style: {
                  fontSize: 15, fontWeight: 500, lineHeight: 1.5,
                  color: 'var(--dsw-alias-label-primary)',
                } }, t('toggle')),
                h('div', { style: {
                  marginTop: 4, fontSize: 13, lineHeight: 1.55,
                  color: 'var(--dsw-alias-label-secondary)',
                } }, t('description')),
                h('div', { style: {
                  marginTop: 8, fontSize: 13, lineHeight: 1.5,
                  color: on ? '#b5532e' : 'var(--dsw-alias-label-secondary)',
                } }, on ? t('currentClaude') : t('currentDsh')),
              ),
              h('button', {
                type: 'button',
                role: 'switch',
                'aria-checked': on,
                'aria-label': t('toggle'),
                disabled,
                onClick: toggle,
                style: {
                  flex: '0 0 auto', position: 'relative', width: 46, height: 26,
                  padding: 2, borderRadius: 999, border: 'none',
                  background: on ? '#d97757' : 'var(--dsw-alias-border-l2)',
                  cursor: disabled ? 'not-allowed' : 'pointer',
                  opacity: disabled && !busy ? 0.55 : 1,
                },
              }, h('span', { style: {
                display: 'block', width: 22, height: 22, borderRadius: 999,
                background: '#fff', boxShadow: '0 1px 2px rgba(0,0,0,0.25)',
                transform: on ? 'translateX(20px)' : 'translateX(0)',
                transition: 'transform 140ms ease',
              } })),
            ),
            !ready ? h('p', { style: {
              margin: '12px 0 0', fontSize: 13, color: 'var(--dsw-alias-label-secondary)',
            } }, snapshot.status === 'unavailable' ? t('unavailable') : t('loading')) : null,
            (ready && !writable) ? h('p', { style: {
              margin: '12px 0 0', fontSize: 13, color: 'var(--dsw-alias-label-secondary)',
            } }, t('readOnly')) : null,
            error ? h('p', { role: 'alert', style: {
              margin: '12px 0 0', fontSize: 13, color: 'var(--dsw-alias-state-error-primary)',
            } }, error) : null,
            busy ? h('p', { role: 'status', style: {
              margin: '12px 0 0', fontSize: 13, color: 'var(--dsw-alias-label-secondary)',
            } }, t('saving')) : null,
            h('p', { style: {
              margin: '18px 0 0', fontSize: 13, lineHeight: 1.6,
              color: 'var(--dsw-alias-label-secondary)',
            } }, t('note')),
          );
        }

        ctx.slots.inject('settings.section', () => ctx.slots.register({
          name: 'settings.section',
          id: 'dsh-claude-logo-switcher',
          order: 60,
          label: () => t('nav'),
          locale: NS,
        }, DockIconSection));
      },
    };
  },
});
