const CSRF = (document.querySelector('meta[name=csrf]') || {}).content || '';
function toast(msg, kind) {
  const t = document.getElementById('toast'); if (!t) return;
  t.textContent = msg; t.style.background = kind === 'error' ? '#ef4444' : kind === 'warn' ? '#f59e0b' : '#10b981';
  t.classList.add('show'); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove('show'), 3400);
}
async function api(url, data) {
  const r = await fetch(url, {method: 'POST', credentials: 'same-origin',
    headers: {'Content-Type': 'application/json', 'X-CSRF-Token': CSRF}, body: JSON.stringify(data || {})});
  return r.json();
}
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
