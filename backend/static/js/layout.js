const NAV_LINKS = [
  { label: 'Home', href: '/index.html' },
  { label: 'Analytics', href: '/analytics.html' },
  { label: 'Reports', href: '/hazard-reporting.html' },
  { label: 'Hotspots', href: '/hotspots.html' },
  { label: 'Live Feed', href: '/live-feed.html' },
  { label: 'SMS & Warning', href: '/sms-reports.html' },
];

const WAVE_ICON = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 6c2.5-2.5 5-2.5 7.5 0s5 2.5 7.5 0 3.5-2.5 5 0"/><path d="M2 12c2.5-2.5 5-2.5 7.5 0s5 2.5 7.5 0 3.5-2.5 5 0"/><path d="M2 18c2.5-2.5 5-2.5 7.5 0s5 2.5 7.5 0 3.5-2.5 5 0"/></svg>`;

function ensureWarnModal() {
  if (document.getElementById('global-warn-modal')) return;
  const wrap = document.createElement('div');
  wrap.id = 'global-warn-modal';
  wrap.className = 'modal-backdrop';
  wrap.innerHTML = `
    <form id="global-warn-form" class="modal-card" role="dialog" aria-modal="true">
      <h2 style="font-size:19px;margin-bottom:4px;">Send a warning to all users?</h2>
      <p style="font-size:13px;margin-bottom:16px;">Every visitor will see this warning at the top of their screen.</p>
      <div class="grid grid-2" style="gap:12px;">
        <div class="field">
          <label for="gw-hazard">Hazard type</label>
          <select id="gw-hazard" class="select">
            <option value="tsunami">Tsunami</option>
            <option value="flooding">Flood</option>
            <option value="storm_surge">Storm surge</option>
            <option value="oil_spill">Oil spill</option>
          </select>
        </div>
        <div class="field">
          <label for="gw-sev">Severity</label>
          <select id="gw-sev" class="select">
            <option value="3">Warning</option>
            <option value="4">Serious</option>
            <option value="5" selected>Emergency</option>
          </select>
        </div>
      </div>
      <div class="field">
        <label for="gw-title">Title</label>
        <input id="gw-title" class="input" minlength="3" maxlength="120" required placeholder="e.g. Tsunami warning issued for Bay of Bengal">
      </div>
      <div class="field">
        <label for="gw-msg">Message</label>
        <textarea id="gw-msg" class="textarea" minlength="3" required placeholder="Move to higher ground away from the shoreline."></textarea>
      </div>
      <div style="display:flex;justify-content:flex-end;gap:10px;margin-top:6px;">
        <button type="button" class="btn btn-outline" id="gw-cancel">Cancel</button>
        <button type="submit" class="btn btn-danger">Send warning</button>
      </div>
    </form>`;
  document.body.appendChild(wrap);
  document.getElementById('gw-cancel').addEventListener('click', () => wrap.classList.remove('open'));
  document.getElementById('global-warn-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await apiFetch('/alerts/broadcast', {
        method: 'POST',
        body: JSON.stringify({
          hazard_type: document.getElementById('gw-hazard').value,
          severity: Number(document.getElementById('gw-sev').value),
          title: document.getElementById('gw-title').value.trim(),
          message: document.getElementById('gw-msg').value.trim(),
        }),
      });
      wrap.classList.remove('open');
      e.target.reset();
      showToast('Emergency warning broadcast sent.');
      window.__ohaBannerDismissed = null;
      renderAlertBanner();
    } catch (err) {
      showToast(err.message, true);
    }
  });
}

function openWarnModal() {
  const user = getCachedUser();
  if (!user || !user.is_admin) {
    showToast('Admins only — sign in as responder@oceanhazard.org.', true);
    return;
  }
  ensureWarnModal();
  document.getElementById('global-warn-modal').classList.add('open');
}

async function renderAlertBanner() {
  let host = document.getElementById('app-banner');
  if (!host) {
    host = document.createElement('div');
    host.id = 'app-banner';
    const nav = document.getElementById('app-nav');
    if (nav && nav.nextSibling) nav.parentNode.insertBefore(host, nav.nextSibling);
    else document.body.prepend(host);
  }
  try {
    const alerts = await apiFetch('/alerts/active', { skipAuthRedirect: true });
    if (!Array.isArray(alerts) || !alerts.length) { host.innerHTML = ''; return; }
    const top = alerts[0];
    if (window.__ohaBannerDismissed === top.id) { host.innerHTML = ''; return; }
    const sevLabel = top.severity >= 5 ? 'Emergency' : (top.severity === 4 ? 'Serious' : 'Warning');
    host.innerHTML = `
      <div class="alert-banner" role="alert">
        <div class="alert-banner-inner">
          <div class="alert-banner-left">
            <span class="alert-sev">${sevLabel}</span>
            <strong>${escapeHtml(top.title)}</strong>
            <span style="opacity:.92;">${escapeHtml(top.message)}</span>
          </div>
          <button type="button" class="alert-close" aria-label="Dismiss warning" onclick="window.__ohaBannerDismissed=${top.id};document.getElementById('app-banner').innerHTML='';">×</button>
        </div>
      </div>`;
  } catch {
    host.innerHTML = '';
  }
}

function renderLayout() {
  const navHost = document.getElementById('app-nav');
  const isLogin = document.body.dataset.authPage === 'true';
  const current = window.location.pathname === '/' ? '/index.html' : window.location.pathname;
  const user = getCachedUser();
  const isAdmin = Boolean(user && user.is_admin);

  if (navHost) {
    if (isLogin) {
      navHost.innerHTML = `
        <header class="site-header">
          <div class="nav-inner">
            <a class="brand" href="/index.html"><span class="brand-mark">${WAVE_ICON}</span><span>Ocean Hazard</span></a>
            <div class="nav-right">
              <span class="pill"><span class="pulse-dot"></span>Monitoring online</span>
              <a href="/sms-reports.html" style="font-size:13px;color:var(--muted);font-weight:500;">Offline SMS Guide</a>
            </div>
          </div>
        </header>`;
    } else {
      const links = NAV_LINKS.map((l) => `<a class="nav-link${current.endsWith(l.href) ? ' active' : ''}" href="${l.href}">${l.label}</a>`).join('');
      navHost.innerHTML = `
        <header class="site-header">
          <div class="nav-inner">
            <a class="brand" href="/index.html"><span class="brand-mark">${WAVE_ICON}</span><span>Ocean Hazard</span></a>
            <div class="nav-right">
              <nav class="nav-links" aria-label="Primary navigation">${links}</nav>
              <button type="button" class="btn btn-warn-pill" onclick="openWarnModal()" ${isAdmin ? '' : 'disabled title="Admins only"'}>⚠ Warn all users</button>
            </div>
          </div>
        </header>`;
    }
  }

  let footer = document.getElementById('app-footer');
  if (!footer) {
    footer = document.createElement('footer');
    footer.id = 'app-footer';
    footer.className = 'site-footer';
    const leftText = document.body.dataset.footerLeft || 'Ocean Hazard Analytics · Coastal Early Warning';
    const rightText = document.body.dataset.footerRight || 'v2.4 · Localhost Ready';
    footer.innerHTML = `
      <div class="footer-inner">
        <span>${escapeHtml(leftText)} · <a href="/data-integrity.html" style="color:var(--muted);">Data Integrity</a> · <a href="/modules.html" style="color:var(--muted);">Modules</a></span>
        <span class="mono">${escapeHtml(rightText)}</span>
      </div>`;
    document.body.appendChild(footer);
  }

  ensureWarnModal();
  renderAlertBanner();
  if (!window.__ohaBannerTimer) {
    window.__ohaBannerTimer = setInterval(renderAlertBanner, 60000);
  }
}

document.addEventListener('DOMContentLoaded', async () => {
  if (isLoggedIn()) await fetchCurrentUser();
  renderLayout();
});
