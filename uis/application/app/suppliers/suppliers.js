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

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
  initializeApp();
});

function initializeApp() {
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
    console.log('API_URL:', API_URL);
    console.log('Hostname:', window.location.hostname);
    console.log('Protocol:', window.location.protocol);
    
    const response = await fetch(API_URL);
    console.log('Response status:', response.status);
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    suppliers = await response.json();
    console.log('Loaded suppliers:', suppliers.length);
    updateStats();
    applyFilters();
  } catch (error) {
    console.error('Error loading suppliers:', error);
    console.error('Full API_URL:', API_URL);
    container.innerHTML = `<div class="error">
      <strong>Failed to load suppliers</strong><br>
      API Endpoint: ${API_URL}<br>
      Error: ${error.message}<br><br>
      <small>Make sure the FastAPI server is running and accessible</small>
    </div>`;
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
  
  try {
    const url = currentEditId ? `${API_URL}/${currentEditId}` : API_URL;
    const method = currentEditId ? 'PATCH' : 'POST';
    
    const response = await fetch(url, {
      method: method,
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(payload)
    });
    
    if (!response.ok) {
      const error = await response.json();
      if (error.detail) {
        const errorMessage = Array.isArray(error.detail) 
          ? error.detail.map(e => e.msg || JSON.stringify(e)).join('; ')
          : error.detail;
        showError(errorMessage);
      } else {
        showError('Failed to save supplier');
      }
      return;
    }
    
    const wasEditing = currentEditId !== null;
    closeModal();
    showSuccess(wasEditing ? 'Supplier updated' : 'Supplier created');
    await loadSuppliers();
  } catch (error) {
    console.error('Error saving supplier:', error);
    showError('An error occurred while saving');
  }
}

async function toggleSupplierStatus(id) {
  const supplier = suppliers.find(s => s.id === id);
  if (!supplier) return;
  
  const newStatus = supplier.status === 'active' ? 'suspended' : 'active';
  const actionLabel = newStatus === 'suspended' ? 'suspend' : 'activate';
  if (!confirm(`Are you sure you want to ${actionLabel} ${supplier.name}?`)) return;
  
  try {
    const response = await fetch(`${API_URL}/${id}`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ status: newStatus })
    });
    
    if (!response.ok) throw new Error('Failed to update status');
    
    showSuccess(`Supplier ${newStatus}`);
    await loadSuppliers();
  } catch (error) {
    console.error('Error updating status:', error);
    showError('Failed to update supplier status');
  }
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
  
  try {
    const response = await fetch(`${API_URL}/${id}`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ rate_per_shipment: rateNum })
    });
    
    if (!response.ok) throw new Error('Failed to update rate');
    
    showSuccess(`Rate updated to ${rateNum} ${supplier.currency}`);
    await loadSuppliers();
  } catch (error) {
    console.error('Error updating rate:', error);
    showError('Failed to update rate');
  }
}

function showError(message) {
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
