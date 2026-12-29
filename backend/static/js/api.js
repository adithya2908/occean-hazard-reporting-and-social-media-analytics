const API_BASE = '/api';
const HAZARD_COLORS = {
  oil_spill: '#FF6B35',
  flooding: '#2EC4B6',
  storm_surge: '#7B2CBF',
  tsunami: '#E63946',
  earthquake: '#C3C6D5',
};

function getToken() { return localStorage.getItem('oha_token'); }
function setToken(t) { localStorage.setItem('oha_token', t); }
function clearToken() { localStorage.removeItem('oha_token'); localStorage.removeItem('oha_user'); }

async function apiFetch(path, options = {}) {
  const headers = Object.assign({}, options.headers || {});
  const token = getToken();
  if (token && !headers.Authorization) headers.Authorization = `Bearer ${token}`;
  if (options.body && !(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  const resp = await fetch(`${API_BASE}${path}`, Object.assign({}, options, { headers }));
  if (resp.status === 401 && !options.skipAuthRedirect) {
    clearToken();
    window.location.href = '/login.html';
    throw new Error('Authentication required.');
  }
  const ct = resp.headers.get('content-type') || '';
  const data = ct.includes('application/json') ? await resp.json() : await resp.text();
  if (!resp.ok) {
    const msg = (data && typeof data === 'object' && (data.detail || data.message)) || `Error ${resp.status}`;
    const err = new Error(msg);
    err.status = resp.status;
    throw err;
  }
  return data;
}

function formatHazard(type) { return (type || 'unknown').replace(/_/g, ' '); }

function timeAgo(iso) {
  if (!iso) return '';
  const sec = Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 1000));
  if (sec < 60) return `${sec} sec ago`;
  const min = Math.floor(sec / 60);
  if (min < 60) return `${min} min ago`;
  const hr = Math.floor(min / 60);
  if (hr < 24) return `${hr} hr ago`;
  const d = Math.floor(hr / 24);
  return `${d} day${d === 1 ? '' : 's'} ago`;
}

function showToast(message, isError = false) {
  let el = document.getElementById('app-toast');
  if (!el) {
    el = document.createElement('div');
    el.id = 'app-toast';
    document.body.appendChild(el);
  }
  el.textContent = message;
  el.className = `toast show${isError ? ' error' : ''}`;
  clearTimeout(window.__ohaToast);
  window.__ohaToast = setTimeout(() => { el.className = 'toast'; }, 3800);
}

function escapeHtml(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
