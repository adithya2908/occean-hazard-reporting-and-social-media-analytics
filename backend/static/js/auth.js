function isLoggedIn() { return Boolean(getToken()); }
function getCachedUser() {
  try { return JSON.parse(localStorage.getItem('oha_user') || 'null'); } catch { return null; }
}
async function fetchCurrentUser() {
  if (!getToken()) return null;
  try {
    const user = await apiFetch('/auth/me', { skipAuthRedirect: true });
    localStorage.setItem('oha_user', JSON.stringify(user));
    return user;
  } catch {
    clearToken();
    return null;
  }
}
function requireLogin() {
  if (!isLoggedIn()) { window.location.href = '/login.html'; return false; }
  return true;
}
function logout() { clearToken(); window.location.href = '/login.html'; }
