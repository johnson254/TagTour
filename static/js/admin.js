/**
 * TagTour Admin Logic
 */

document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initClients();
    initGuards();
    initRoutes();
    initCheckpoints();
    initAssignments();
    loadAdminStats();
    if (window.initNotifications) window.initNotifications();
});

// Navigation Handling
function initNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    const panels = document.querySelectorAll('.admin-panel');

    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const targetPanel = item.dataset.panel;
            
            navItems.forEach(i => i.classList.remove('active'));
            panels.forEach(p => p.classList.add('hidden'));
            
            item.classList.add('active');
            document.getElementById(`panel-${targetPanel}`).classList.remove('hidden');

            // Refresh data for the specific panel
            if (targetPanel === 'clients') loadClients();
            if (targetPanel === 'guards') loadGuards();
            if (targetPanel === 'routes') loadRoutes();
            if (targetPanel === 'checkpoints') initCheckpointMap();
            if (targetPanel === 'assignments') loadAssignmentDependencies();
            if (targetPanel === 'notifications') loadNotificationDependencies();
        });
    });
}

// Global Loading Helper
async function runTask(taskFn, successMsg) {
    showLoading(true);
    try {
        await taskFn();
        if (successMsg) showToast(successMsg);
    } catch (err) {
        window.handleApiError(err);
    } finally {
        showLoading(false);
    }
}

// ── Admin Stats Loading ──
async function loadAdminStats() {
    try {
        const clients = await api.admin.listClients();
        document.getElementById('stat-clients').textContent = clients.length;
        
        // Count total guards across all clients
        let totalGuards = 0;
        for (const client of clients) {
            try {
                const guards = await api.admin.listGuards(client.id);
                totalGuards += guards.length;
            } catch (e) { /* ignore */ }
        }
        document.getElementById('stat-guards').textContent = totalGuards;
        
        // For assignments, we'd need a date - skip for now
        document.getElementById('stat-assignments').textContent = '-';
        document.getElementById('stat-completion').textContent = '-';
    } catch (err) {
        console.error('Failed to load stats:', err);
    }
}

// Format time ago helper
function formatTimeAgo(dateString) {
    if (!dateString) return '-';
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    const diffHours = Math.floor(diffMins / 60);
    if (diffHours < 24) return `${diffHours}h ago`;
    return `${Math.floor(diffHours / 24)}d ago`;
}

// ── Clients Panel ──
function initClients() {
    const form = document.getElementById('form-client');
    form.addEventListener('submit', (e) => {
        e.preventDefault();
        const name = document.getElementById('client-name').value;
        runTask(async () => {
            await api.admin.createClient(name);
            form.reset();
            await loadClients();
            loadAdminStats();
        }, 'Client created successfully');
    });
    loadClients();
}

async function loadClients() {
    const clients = await api.admin.listClients();
    const tbody = document.querySelector('#table-clients tbody');
    tbody.innerHTML = clients.length ? clients.map(c => `
        <tr>
            <td>${c.id}</td>
            <td>${c.name}</td>
        </tr>
    `).join('') : '<tr><td colspan="2" class="empty-state">No clients found</td></tr>';

    // Update client dropdowns in other panels
    const dropdowns = ['guard-client-id', 'route-client-id', 'assign-client-id', 'notif-client-id'];
    dropdowns.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.innerHTML = '<option value="">Select Client</option>' + 
                clients.map(c => `<option value="${c.id}">${c.name}</option>`).join('');
        }
    });
}

// ── Guards Panel ──
function initGuards() {
    const form = document.getElementById('form-guard');
    form.addEventListener('submit', (e) => {
        e.preventDefault();
        const clientId = document.getElementById('guard-client-id').value;
        const name = document.getElementById('guard-name').value;
        runTask(async () => {
            await api.admin.createGuard(name, clientId);
            form.reset();
            await loadGuards(clientId);
            loadAdminStats();
        }, 'Guard created successfully');
    });

    document.getElementById('guard-client-id').addEventListener('change', (e) => {
        if (e.target.value) loadGuards(e.target.value);
    });
}

async function loadGuards(clientId) {
    if (!clientId) return;
    const guards = await api.admin.listGuards(clientId);
    const clients = await api.admin.listClients();
    const clientMap = Object.fromEntries(clients.map(c => [c.id, c.name]));

    const tbody = document.querySelector('#table-guards tbody');
    tbody.innerHTML = guards.length ? guards.map(g => `
        <tr class="hover:bg-slate-700/50 transition-colors">
            <td class="font-medium">${g.name}</td>
            <td>${clientMap[g.client_id] || 'N/A'}</td>
            <td>-</td>
            <td>-</td>
            <td>-</td>
            <td><div class="flex items-center gap-2"><div class="w-16 h-2 bg-slate-700 rounded-full overflow-hidden"><div class="h-full bg-gray-500" style="width:0%"></div></div><span class="text-sm">0%</span></div></td>
            <td><span class="badge badge-neutral">Offline</span></td>
            <td><button onclick="viewGuardReport(${g.id})" class="btn btn-ghost btn-xs" title="View Report">📊</button></td>
        </tr>
    `).join('') : '<tr><td colspan="8" class="empty-state">No guards found</td></tr>';
}

// ── Routes Panel ──
function initRoutes() {
    const form = document.getElementById('form-route');
    form.addEventListener('submit', (e) => {
        e.preventDefault();
        const data = {
            client_id: document.getElementById('route-client-id').value,
            name: document.getElementById('route-name').value,
            route_type: document.getElementById('route-type').value,
            expected_minutes_total: document.getElementById('route-minutes').value
        };
        runTask(async () => {
            await api.admin.createRoute(data);
            form.reset();
            await loadRoutes(data.client_id);
        }, 'Route created successfully');
    });

    document.getElementById('route-client-id').addEventListener('change', (e) => {
        if (e.target.value) loadRoutes(e.target.value);
    });
}

async function loadRoutes(clientId) {
    if (!clientId) return;
    const routes = await api.admin.listRoutes(clientId);
    const tbody = document.querySelector('#table-routes tbody');
    tbody.innerHTML = routes.length ? routes.map(r => `
        <tr>
            <td>${r.id}</td>
            <td>${r.name}</td>
            <td class="capitalize">${r.route_type}</td>
            <td>${r.expected_minutes_total}</td>
        </tr>
    `).join('') : '<tr><td colspan="4" class="empty-state">No routes found</td></tr>';

    // Update route dropdown in checkpoints and assignments
    const cpRouteSelect = document.getElementById('cp-route-id');
    const assignRouteSelect = document.getElementById('assign-route-id');
    const options = '<option value="">Select Route</option>' + routes.map(r => `<option value="${r.id}">${r.name}</option>`).join('');
    if (cpRouteSelect) cpRouteSelect.innerHTML = options;
    if (assignRouteSelect) assignRouteSelect.innerHTML = options;
}

// ── Checkpoints Panel ──
let adminMap, checkpointMarker;

function initCheckpointMap() {
    if (adminMap) return;
    
    adminMap = L.map('admin-map').setView([0, 0], 2);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(adminMap);

    adminMap.on('click', (e) => {
        setCheckpointLocation(e.latlng.lat, e.latlng.lng);
    });
}

function setCheckpointLocation(lat, lng) {
    document.getElementById('cp-lat').value = lat.toFixed(6);
    document.getElementById('cp-lng').value = lng.toFixed(6);

    if (checkpointMarker) {
        checkpointMarker.setLatLng([lat, lng]);
    } else {
        checkpointMarker = L.marker([lat, lng], { draggable: true }).addTo(adminMap);
        checkpointMarker.on('dragend', () => {
            const pos = checkpointMarker.getLatLng();
            setCheckpointLocation(pos.lat, pos.lng);
        });
    }
}

function initCheckpoints() {
    const form = document.getElementById('form-checkpoint');
    form.addEventListener('submit', (e) => {
        e.preventDefault();
        const data = {
            route_id: document.getElementById('cp-route-id').value,
            name: document.getElementById('cp-name').value,
            nfc_tag_id: document.getElementById('cp-nfc-tag').value,
            order_index: document.getElementById('cp-order').value,
            allowed_radius_meters: document.getElementById('cp-radius').value,
            lat: document.getElementById('cp-lat').value,
            lng: document.getElementById('cp-lng').value
        };
        runTask(async () => {
            await api.admin.createCheckpoint(data);
            L.circle([data.lat, data.lng], { radius: data.allowed_radius_meters, color: 'green' }).addTo(adminMap);
            form.reset();
            if (checkpointMarker) {
                adminMap.removeLayer(checkpointMarker);
                checkpointMarker = null;
            }
        }, 'Checkpoint created successfully');
    });
}

// ── Assignments Panel ──
function initAssignments() {
    const form = document.getElementById('form-assignment');
    form.addEventListener('submit', (e) => {
        e.preventDefault();
        const data = {
            guard_id: document.getElementById('assign-guard-id').value,
            route_id: document.getElementById('assign-route-id').value,
            assigned_date: document.getElementById('assign-date').value,
            shift_start: document.getElementById('assign-start').value,
            shift_end: document.getElementById('assign-end').value
        };
        runTask(async () => {
            await api.admin.createAssignment(data);
            form.reset();
            document.getElementById('assignment-summary').classList.add('hidden');
            document.getElementById('tour-timeline-view').classList.add('hidden');
            loadAdminStats();
        }, 'Assignment created and guard notified');
    });

    // Enhanced route selection to show summary
    document.getElementById('assign-route-id').addEventListener('change', async (e) => {
        const routeId = e.target.value;
        if (!routeId) {
            document.getElementById('assignment-summary').classList.add('hidden');
            document.getElementById('tour-timeline-view').classList.add('hidden');
            return;
        }
        await updateAssignmentSummary(routeId);
    });

    document.getElementById('assign-client-id').addEventListener('change', async (e) => {
        if (!e.target.value) return;
        const guards = await api.admin.listGuards(e.target.value);
        const routes = await api.admin.listRoutes(e.target.value);
        
        document.getElementById('assign-guard-id').innerHTML = guards.map(g => `<option value="${g.id}">${g.name}</option>`).join('');
        document.getElementById('assign-route-id').innerHTML = routes.map(r => `<option value="${r.id}">${r.name}</option>`).join('');
    });
}

// Update assignment summary when route is selected
async function updateAssignmentSummary(routeId) {
    try {
        const routes = await api.admin.listRoutes();
        const route = routes.find(r => r.id == routeId);
        if (!route) return;

        document.getElementById('summary-route').textContent = route.name;
        document.getElementById('summary-type').textContent = route.route_type;
        document.getElementById('summary-checkpoints').textContent = '3';
        document.getElementById('summary-duration').textContent = route.expected_minutes_total + ' min';
        
        document.getElementById('assignment-summary').classList.remove('hidden');
        renderTourTimeline(routeId);
    } catch (err) {
        console.error('Failed to update summary:', err);
    }
}

// Render tour timeline
async function renderTourTimeline(routeId) {
    // This would fetch actual checkpoints from the API
    const timeline = document.getElementById('tour-timeline');
    const checkpoints = [
        { name: 'Start Point', order_index: 1 },
        { name: 'Checkpoint 1', order_index: 2 },
        { name: 'Checkpoint 2', order_index: 3 },
        { name: 'End Point', order_index: 4 }
    ];
    
    timeline.innerHTML = checkpoints.map((cp, index) => `
        <div class="timeline-item">
            <div class="timeline-dot ${index === 0 ? 'active' : ''}"></div>
            <div class="form-card ${index === 0 ? 'border-l-2 border-cyan-500/50' : ''}">
                <div class="flex justify-between items-start">
                    <div>
                        <h4 class="font-medium">${cp.name}</h4>
                        <p class="text-sm text-muted-foreground mt-1">Order ${cp.order_index}</p>
                    </div>
                    <span class="badge badge-neutral">Order ${cp.order_index}</span>
                </div>
                ${index === 0 ? '<div class="text-xs text-cyan-400 mt-2">⬅️ Start here</div>' : ''}
            </div>
        </div>
    `).join('');
    
    document.getElementById('tour-timeline-view').classList.remove('hidden');
}

function loadAssignmentDependencies() {
    loadClients();
}

function loadNotificationDependencies() {
    loadClients();
}

// View guard report
function viewGuardReport(guardId) {
    showToast('Guard report feature coming soon', 'info');
}