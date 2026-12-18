/**
 * Supplier Directory Application
 * Manages the UI for the TrackFlow supplier management system
 */

// Auto-detect API endpoint
// The proxy server on port 3000 handles both static files and /api/* routing
// All requests go through the same domain/protocol, proxy routes to backend
function getAPIUrl() {
  if (window.location.protocol === 'http:' || window.location.protocol === 'https:') {
    return `${window.location.origin}/api/suppliers`;
  }

  return 'http://localhost:3000/api/suppliers';
}

const API_URL = getAPIUrl();
const AUTH_URL = `${window.location.origin}/auth`;
const TOKEN_KEY = 'trackflow_access_token';

const CATEGORIES = [
  'carrier_last_mile',
  'carrier_international',
  'warehouse_supplies',
  'packaging_materials',
  'reverse_logistics',
  'fleet_maintenance',
  'it_and_wms_software',
  'cleaning_and_facilities'
];

const CATEGORY_LABELS = {
  'carrier_last_mile': 'Last Mile Carrier',
  'carrier_international': 'International Carrier',
  'warehouse_supplies': 'Warehouse Supplies',
  'packaging_materials': 'Packaging Materials',
  'reverse_logistics': 'Reverse Logistics',
  'fleet_maintenance': 'Fleet Maintenance',
  'it_and_wms_software': 'IT & WMS Software',
  'cleaning_and_facilities': 'Cleaning & Facilities'
};

let suppliers = [];
let currentEditId = null;
let appInitialized = false;

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
  initializeAuth();
});

function authHeaders(headers = {}) {
  const token = localStorage.getItem(TOKEN_KEY);
  return token ? { ...headers, Authorization: `Bearer ${token}` } : headers;
}

async function authRequest(path, options = {}) {
  let response;
  try { response = await fetch(`${AUTH_URL}${path}`, { ...options, headers: authHeaders(options.headers || {}) }); }
  catch { throw new Error('We could not connect. Check your connection and try again.'); }
  if (response.status === 401) {
    localStorage.removeItem(TOKEN_KEY);
    showLogin();
    throw new Error('Your session expired. Please sign in again.');
  }
  return response;
}

async function protectedFetch(url, options = {}) {
  let response;
  try { response = await fetch(url, { ...options, headers: authHeaders(options.headers || {}) }); }
  catch { throw new Error('We could not connect. Check your connection and try again.'); }
  if (response.status === 401) {
    localStorage.removeItem(TOKEN_KEY);
    showLogin();
    throw new Error('Your session expired. Please sign in again.');
  }
  return response;
}

function showLogin() {
  document.getElementById('auth-panel').style.display = 'block';
  document.getElementById('profile-panel').style.display = 'none';
  document.querySelector('.container').classList.add('protected');
  document.getElementById('session-actions').style.display = 'none';
  document.getElementById('add-supplier-btn').style.display = 'none';
}

function failAuth(error) {
  document.getElementById('profile-message').textContent = error instanceof Error && !/\b(traceback|exception|stack|json parse|unexpected token)\b/i.test(error.message)
    ? error.message : 'We could not load the profile. Please try again or contact support.';
  if (!localStorage.getItem(TOKEN_KEY)) showLogin();
}

async function initializeAuth() {
  document.getElementById('auth-form').addEventListener('submit', handleAuthSubmit);
  document.getElementById('auth-switch').addEventListener('click', toggleAuthMode);
  document.getElementById('logout-btn').addEventListener('click', () => { localStorage.removeItem(TOKEN_KEY); showLogin(); });
  document.getElementById('profile-link').addEventListener('click', showProfile);
  document.getElementById('profile-back').addEventListener('click', () => { document.getElementById('profile-panel').style.display = 'none'; document.querySelector('.container').classList.remove('protected'); });
  document.getElementById('profile-form').addEventListener('submit', saveProfile);
  const token = localStorage.getItem(TOKEN_KEY);
  if (!token) { showLogin(); return; }
  try {
    const response = await authRequest('/me');
    if (!response.ok) throw new Error(await responseMessage(response));
    let account;
    try { account = await response.json(); }
    catch { throw new Error('We received an unexpected response. Please try again or contact support.'); }
    document.getElementById('session-email').textContent = account.email;
    document.getElementById('session-actions').style.display = 'flex';
    document.getElementById('add-supplier-btn').style.display = '';
    document.querySelector('.container').classList.remove('protected');
    initializeApp();
  } catch (error) {
    if (localStorage.getItem(TOKEN_KEY)) {
      document.getElementById('auth-error').textContent = error instanceof Error && !/\b(traceback|exception|stack|json parse|unexpected token)\b/i.test(error.message)
        ? error.message : 'We could not verify your session. Please sign in again.';
      showLogin();
    }
  }
}

let authMode = 'login';
function toggleAuthMode() {
  authMode = authMode === 'login' ? 'register' : 'login';
  document.getElementById('auth-title').textContent = authMode === 'login' ? 'Sign in' : 'Create your account';
  document.getElementById('auth-submit').textContent = authMode === 'login' ? 'Sign in' : 'Register';
  document.getElementById('auth-switch-label').textContent = authMode === 'login' ? 'New here?' : 'Already registered?';
  document.getElementById('auth-switch').textContent = authMode === 'login' ? 'Create an account' : 'Sign in';
  document.getElementById('auth-password').autocomplete = authMode === 'login' ? 'current-password' : 'new-password';
  document.getElementById('auth-error').textContent = '';
}

async function handleAuthSubmit(event) {
  event.preventDefault();
  const errorNode = document.getElementById('auth-error');
  const email = document.getElementById('auth-email').value;
  const password = document.getElementById('auth-password').value;
  const submitButton = document.getElementById('auth-submit');
  submitButton.disabled = true;
  submitButton.textContent = authMode === 'login' ? 'Signing in…' : 'Creating account…';
  try {
    if (authMode === 'register') {
      const created = await authRequest('/register', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password }) });
      if (!created.ok) throw new Error(await responseMessage(created));
    }
    const body = new URLSearchParams({ username: email, password });
    const response = await authRequest('/login', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body });
    if (!response.ok) throw new Error(await responseMessage(response));
    const result = await response.json();
    localStorage.setItem(TOKEN_KEY, result.access_token);
    await initializeAuthSession();
    document.getElementById('auth-panel').style.display = 'none';
  } catch (error) { errorNode.textContent = error instanceof Error && !/\b(traceback|exception|stack|json parse|unexpected token)\b/i.test(error.message) ? error.message : 'We could not sign you in. Please try again or contact support.'; }
  finally { submitButton.disabled = false; submitButton.textContent = authMode === 'login' ? 'Sign in' : 'Register'; }
}

async function responseMessage(response) {
  if (response.status === 401) return 'Your session may have expired. Please sign in again.';
  if (response.status === 403) return 'You do not have permission to do that.';
  if (response.status === 404) return 'We could not find that information.';
  if (response.status === 422) return 'Some information needs attention. Please review the form and try again.';
  if (response.status === 409) return 'That information is already in use. Please review it and try again.';
  return 'We could not complete that request. Please try again or contact support.';
}

async function initializeAuthSession() {
  const response = await authRequest('/me');
  if (!response.ok) throw new Error(await responseMessage(response));
  let account;
  try { account = await response.json(); }
  catch { throw new Error('We received an unexpected response. Please try again or contact support.'); }
  document.getElementById('session-email').textContent = account.email;
  document.getElementById('session-actions').style.display = 'flex';
  document.getElementById('add-supplier-btn').style.display = '';
  document.querySelector('.container').classList.remove('protected');
  initializeApp();
}

async function showProfile() {
  document.querySelector('.container').classList.add('protected');
  document.getElementById('profile-panel').style.display = 'block';
  document.getElementById('profile-message').textContent = 'Loading profile…';
  let response;
  try { response = await authRequest('/me'); } catch (error) { failAuth(error); return; }
  if (!response.ok) {
    document.getElementById('profile-message').textContent = await responseMessage(response);
    return;
  }
  let account;
  try { account = await response.json(); }
  catch { document.getElementById('profile-message').textContent = 'We received an unexpected response. Please try again or contact support.'; return; }
  document.getElementById('profile-email').textContent = account.email;
  let profileResponse;
  try { profileResponse = await protectedFetch(`${window.location.origin}/profiles/${encodeURIComponent(account.id)}`); }
  catch (error) { failAuth(error); return; }
  if (profileResponse.ok) {
    let profile;
    try { profile = await profileResponse.json(); }
    catch { document.getElementById('profile-message').textContent = 'We received an unexpected response. Please try again or contact support.'; return; }
    document.getElementById('profile-name').value = profile.display_name || '';
    document.getElementById('profile-phone').value = profile.phone || '';
    document.getElementById('profile-address').value = profile.address || '';
  } else if (profileResponse.status === 404) {
    document.getElementById('profile-name').value = '';
    document.getElementById('profile-phone').value = '';
    document.getElementById('profile-address').value = '';
  } else {
    document.getElementById('profile-message').textContent = await responseMessage(profileResponse);
    return;
  }
  document.getElementById('profile-panel').dataset.userId = account.id;
  document.getElementById('profile-message').textContent = '';
}

async function saveProfile(event) {
  event.preventDefault();
  const panel = document.getElementById('profile-panel');
  const userId = panel.dataset.userId;
  const messageNode = document.getElementById('profile-message');
  messageNode.textContent = '';
  if (!userId) { messageNode.textContent = 'Your account could not be verified. Please sign in again.'; return; }
  const button = document.querySelector('#profile-form button[type="submit"]');
  button.disabled = true;
  button.textContent = 'Saving…';
  try {
    const profileResponse = await protectedFetch(`${window.location.origin}/profiles/${encodeURIComponent(userId)}`);
    if (!profileResponse.ok && profileResponse.status !== 404) {
      messageNode.textContent = await responseMessage(profileResponse);
      return;
    }
    const exists = profileResponse.ok;
    const response = await protectedFetch(`${window.location.origin}/profiles/${encodeURIComponent(userId)}`, {
      method: exists ? 'PATCH' : 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ display_name: document.getElementById('profile-name').value, phone: document.getElementById('profile-phone').value, address: document.getElementById('profile-address').value })
    });
    messageNode.textContent = response.ok ? 'Profile saved.' : await responseMessage(response);
  } catch (error) { messageNode.textContent = error instanceof Error && !/\b(traceback|exception|stack|json parse|unexpected token)\b/i.test(error.message) ? error.message : 'We could not save the profile. Please try again or contact support.'; }
  finally { button.disabled = false; button.textContent = 'Save profile'; }
}

function initializeApp() {
  if (appInitialized) return;
  appInitialized = true;
  setupEventListeners();
  setupCategoryCheckboxes();
  loadSuppliers();
}

function setupEventListeners() {
  document.getElementById('add-supplier-btn').addEventListener('click', openNewSupplierModal);
  document.getElementById('cancel-btn').addEventListener('click', closeModal);
  document.getElementById('supplier-form').addEventListener('submit', handleFormSubmit);
  document.getElementById('filter-country').addEventListener('change', applyFilters);
  document.getElementById('filter-category').addEventListener('change', applyFilters);
  document.getElementById('clear-filters').addEventListener('click', clearFilters);
  
  // Close modal on background click
  document.getElementById('supplier-modal').addEventListener('click', (e) => {
    if (e.target.id === 'supplier-modal') closeModal();
  });
}

function setupCategoryCheckboxes() {
  const container = document.getElementById('categories-container');
  container.innerHTML = '';
  
  CATEGORIES.forEach(cat => {
    const label = document.createElement('label');
    label.style.display = 'flex';
    label.style.alignItems = 'center';
    label.style.gap = '0.5rem';
    label.style.marginBottom = '0.5rem';
    label.style.cursor = 'pointer';
    
    const checkbox = document.createElement('input');
    checkbox.type = 'checkbox';
    checkbox.name = 'categories';
    checkbox.value = cat;
    
    label.appendChild(checkbox);
    label.appendChild(document.createTextNode(CATEGORY_LABELS[cat]));
    container.appendChild(label);
  });
}

async function loadSuppliers() {
  const container = document.getElementById('suppliers-container');
  container.innerHTML = '<div class="loading">Loading suppliers...</div>';
  
  try {
    const response = await protectedFetch(API_URL);
    if (!response.ok) {
      throw new Error(await responseMessage(response));
    }
    try { suppliers = await response.json(); }
    catch { throw new Error('We received an unexpected response. Please try again or contact support.'); }
    updateStats();
    applyFilters();
  } catch (error) {
    container.innerHTML = '';
    const message = document.createElement('div');
    message.className = 'error';
    message.setAttribute('role', 'alert');
    const text = document.createElement('p');
    text.textContent = error instanceof Error && !/\b(traceback|exception|stack|json parse|unexpected token)\b/i.test(error.message)
      ? error.message : 'We could not load suppliers. Please try again or contact support.';
    const retry = document.createElement('button');
    retry.type = 'button'; retry.className = 'button secondary'; retry.textContent = 'Try again';
    retry.addEventListener('click', loadSuppliers);
    message.append(text, retry);
    container.appendChild(message);
  }
}

function updateStats() {
  const statsContainer = document.getElementById('stats');
  const total = suppliers.length;
  const active = suppliers.filter(s => s.status === 'active').length;
  const usa = suppliers.filter(s => s.country === 'USA').length;
  const spain = suppliers.filter(s => s.country === 'Spain').length;
  
  statsContainer.innerHTML = `
    <div class="stat-card">
      <div class="stat-value">${total}</div>
      <div class="stat-label">Total Suppliers</div>
    </div>
    <div class="stat-card">
      <div class="stat-value">${active}</div>
      <div class="stat-label">Active</div>
    </div>
    <div class="stat-card">
      <div class="stat-value">${usa}</div>
      <div class="stat-label">USA</div>
    </div>
    <div class="stat-card">
      <div class="stat-value">${spain}</div>
      <div class="stat-label">Spain</div>
    </div>
  `;
}

function applyFilters() {
  const country = document.getElementById('filter-country').value;
  const category = document.getElementById('filter-category').value;
  
  let filtered = suppliers;
  
  if (country) {
    filtered = filtered.filter(s => s.country === country);
  }
  
  if (category) {
    filtered = filtered.filter(s => s.categories.includes(category));
  }
  
  renderSuppliers(filtered);
}

function clearFilters() {
  document.getElementById('filter-country').value = '';
  document.getElementById('filter-category').value = '';
  renderSuppliers(suppliers);
}

function renderSuppliers(toRender) {
  const container = document.getElementById('suppliers-container');
  
  if (toRender.length === 0) {
    container.innerHTML = '<div class="empty-state">No suppliers found. Try adjusting your filters.</div>';
    return;
  }
  
  const table = document.createElement('table');
  table.innerHTML = `
    <thead>
      <tr>
        <th>Name</th>
        <th>Country</th>
        <th>Categories</th>
        <th>Rate</th>
        <th>Status</th>
        <th>Last Updated</th>
        <th>Actions</th>
      </tr>
    </thead>
    <tbody>
      ${toRender.map(supplier => `
        <tr>
          <td><strong>${supplier.name}</strong></td>
          <td>${supplier.country}</td>
          <td>
            <div class="category-tags">
              ${supplier.categories.map(cat => `<span class="tag">${CATEGORY_LABELS[cat]}</span>`).join('')}
            </div>
          </td>
          <td><span class="currency">${supplier.rate_per_shipment} ${supplier.currency}</span></td>
          <td>
            <span class="badge badge-${supplier.status}">
              ${supplier.status === 'active' ? '✓ Active' : '⊘ Suspended'}
            </span>
          </td>
          <td><small>${formatDate(supplier.updated_at)}</small></td>
          <td>
            <div class="actions">
              <button type="button" class="icon-btn edit" data-action="edit" data-id="${supplier.id}" title="Edit supplier">✎ Edit</button>
              <button type="button" class="icon-btn suspend" data-action="toggle-status" data-id="${supplier.id}" title="Toggle supplier status">
                ${supplier.status === 'active' ? '⊘ Suspend' : '✓ Activate'}
              </button>
              <button type="button" class="icon-btn" data-action="update-rate" data-id="${supplier.id}" title="Update supplier rate" style="color: #047857;">$ Rate</button>
            </div>
          </td>
        </tr>
      `).join('')}
    </tbody>
  `;
  
  container.innerHTML = '';
  container.appendChild(table);

  container.querySelectorAll('[data-action]').forEach((button) => {
    button.addEventListener('click', (event) => {
      event.preventDefault();
      event.stopPropagation();

      const supplierId = button.dataset.id;
      if (button.dataset.action === 'edit') {
        editSupplier(supplierId);
      } else if (button.dataset.action === 'toggle-status') {
        toggleSupplierStatus(supplierId);
      } else if (button.dataset.action === 'update-rate') {
        updateRate(supplierId);
      }
    });
  });
}

function formatDate(dateString) {
  if (!dateString) return 'N/A';
  const date = new Date(dateString);
  return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function openNewSupplierModal() {
  currentEditId = null;
  document.getElementById('modal-title').textContent = 'New Supplier';
  document.getElementById('supplier-form').reset();
  
  // Reset country-dependent currency
  document.getElementById('supplier-country').value = '';
  
  // Reset all checkboxes
  document.querySelectorAll('#categories-container input[type="checkbox"]').forEach(cb => cb.checked = false);
  
  document.getElementById('supplier-modal').classList.add('open');
}

function editSupplier(id) {
  const supplier = suppliers.find(s => s.id === id);
  if (!supplier) return;
  
  currentEditId = id;
  document.getElementById('modal-title').textContent = `Edit ${supplier.name}`;
  
  // Fill form
  document.getElementById('supplier-name').value = supplier.name;
  document.getElementById('supplier-country').value = supplier.country;
  document.getElementById('supplier-rate').value = supplier.rate_per_shipment;
  document.getElementById('supplier-status').value = supplier.status;
  document.getElementById('supplier-zone').value = supplier.service_zone || '';
  document.getElementById('supplier-email').value = supplier.contact_email || '';
  document.getElementById('supplier-notes').value = supplier.notes || '';
  
  // Set categories
  document.querySelectorAll('#categories-container input[type="checkbox"]').forEach(cb => {
    cb.checked = supplier.categories.includes(cb.value);
  });
  
  document.getElementById('supplier-modal').classList.add('open');
}

function closeModal() {
  document.getElementById('supplier-modal').classList.remove('open');
  currentEditId = null;
  document.getElementById('supplier-form').reset();
  clearFormErrors();
}

function clearFormErrors() {
  document.querySelectorAll('.error').forEach(el => {
    el.textContent = '';
  });
}

async function handleFormSubmit(e) {
  e.preventDefault();
  clearFormErrors();
  
  const formData = new FormData(document.getElementById('supplier-form'));
  
  // Collect selected categories
  const categories = Array.from(formData.getAll('categories'));
  if (categories.length === 0) {
    document.getElementById('supplier-categories-error').textContent = 'At least one category is required';
    return;
  }
  
  const payload = {
    name: formData.get('name'),
    country: formData.get('country'),
    categories: categories,
    rate_per_shipment: parseFloat(formData.get('rate_per_shipment')),
    status: formData.get('status'),
    service_zone: formData.get('service_zone') || undefined,
    contact_email: formData.get('contact_email') || undefined,
    notes: formData.get('notes') || undefined
  };
  
  // Auto-set currency based on country
  payload.currency = payload.country === 'USA' ? 'USD' : 'EUR';
  
  // Remove undefined values
  Object.keys(payload).forEach(key => {
    if (payload[key] === undefined) delete payload[key];
  });
  
  const submitButton = document.querySelector('#supplier-form button[type="submit"]');
  if (submitButton) { submitButton.disabled = true; submitButton.textContent = 'Saving…'; }
  try {
    const url = currentEditId ? `${API_URL}/${currentEditId}` : API_URL;
    const method = currentEditId ? 'PATCH' : 'POST';
    
    const response = await protectedFetch(url, {
      method: method,
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(payload)
    });
    
    if (!response.ok) {
      showError(await responseMessage(response));
      return;
    }
    
    const wasEditing = currentEditId !== null;
    closeModal();
    showSuccess(wasEditing ? 'Supplier updated' : 'Supplier created');
    await loadSuppliers();
  } catch (error) {
    showError(error instanceof Error && !/\b(traceback|exception|stack|json parse|unexpected token)\b/i.test(error.message)
      ? error.message : 'We could not save the supplier. Please try again or contact support.');
  } finally { if (submitButton) { submitButton.disabled = false; submitButton.textContent = currentEditId ? 'Update Supplier' : 'Create Supplier'; } }
}

async function toggleSupplierStatus(id) {
  const supplier = suppliers.find(s => s.id === id);
  if (!supplier) return;
  
  const newStatus = supplier.status === 'active' ? 'suspended' : 'active';
  const actionLabel = newStatus === 'suspended' ? 'suspend' : 'activate';
  if (!confirm(`Are you sure you want to ${actionLabel} ${supplier.name}?`)) return;
  
  const actionButton = document.querySelector(`[data-action="toggle-status"][data-id="${CSS.escape(id)}"]`);
  if (actionButton) { actionButton.disabled = true; actionButton.textContent = 'Updating…'; }
  try {
    const response = await protectedFetch(`${API_URL}/${id}`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ status: newStatus })
    });
    
    if (!response.ok) throw new Error(await responseMessage(response));
    
    showSuccess(`Supplier ${newStatus}`);
    await loadSuppliers();
  } catch (error) {
    showError(error instanceof Error && !/\b(traceback|exception|stack|json parse|unexpected token)\b/i.test(error.message)
      ? error.message : 'We could not update the supplier. Please try again or contact support.');
  } finally { if (actionButton) actionButton.disabled = false; }
}

async function updateRate(id) {
  const supplier = suppliers.find(s => s.id === id);
  if (!supplier) return;
  
  const newRate = prompt(`Update rate for ${supplier.name} (current: ${supplier.rate_per_shipment} ${supplier.currency}):`, supplier.rate_per_shipment);
  if (newRate === null || newRate === '') return;
  
  const rateNum = Number(newRate);
  if (!Number.isFinite(rateNum) || rateNum <= 0) {
    alert('Invalid rate. Please enter a positive number.');
    return;
  }
  const actionButton = document.querySelector(`[data-action="update-rate"][data-id="${CSS.escape(id)}"]`);
  if (actionButton) { actionButton.disabled = true; actionButton.textContent = 'Updating…'; }
  try {
    const response = await protectedFetch(`${API_URL}/${id}`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ rate_per_shipment: rateNum })
    });
    
    if (!response.ok) throw new Error(await responseMessage(response));
    
    showSuccess(`Rate updated to ${rateNum} ${supplier.currency}`);
    await loadSuppliers();
  } catch (error) {
    showError(error instanceof Error && !/\b(traceback|exception|stack|json parse|unexpected token)\b/i.test(error.message)
      ? error.message : 'We could not update the rate. Please try again or contact support.');
  } finally { if (actionButton) actionButton.disabled = false; }
}

function showError(message) {
  if (/\b(traceback|exception|stack|syntaxerror|typeerror|referenceerror|json parse|unexpected token| at [\w./:-]+:\d+)\b/i.test(message)) {
    message = 'We could not complete that request. Please try again or contact support.';
  }
  const msgDiv = document.getElementById('error-message') || createMessageDiv('error-message', 'error');
  msgDiv.style.color = '#dc2626';
  msgDiv.textContent = '❌ ' + message;
  msgDiv.style.display = 'block';
  setTimeout(() => msgDiv.style.display = 'none', 5000);
}

function showSuccess(message) {
  const msgDiv = document.getElementById('success-message') || createMessageDiv('success-message', 'success');
  msgDiv.classList.add('success');
  msgDiv.textContent = '✓ ' + message;
  msgDiv.style.display = 'block';
  setTimeout(() => msgDiv.style.display = 'none', 3000);
}

function createMessageDiv(id, className) {
  const div = document.createElement('div');
  div.id = id;
  div.className = className;
  document.querySelector('.container').insertBefore(div, document.querySelector('.filters'));
  return div;
}
