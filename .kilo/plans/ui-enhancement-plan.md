# TagTour UI Enhancement Plan

## Overview
Improve the overall presentation and information density of the TagTour application's frontend. Focus on making the tour creation process more intuitive and informative, while enhancing the visual design across all pages.

---

## 1. CSS Improvements (`static/css/main.css`)

### A. Enhanced Card System
- Add card hover effects with subtle shadow transitions
- Implement card header/footer sections with background differentiation
- Add info row styling for displaying metadata (created at, status, etc.)

### B. Stat Cards Component
```css
.stat-card {
    background: linear-gradient(135deg, rgba(56, 189, 248, 0.1) 0%, rgba(129, 140, 248, 0.1) 100%);
    border: 1px solid rgba(56, 189, 248, 0.2);
    border-radius: 1rem;
    padding: 1.5rem;
    display: flex;
    align-items: center;
    gap: 1rem;
    transition: all 0.3s ease;
}
.stat-card:hover {
    transform: translateY(-2px);
    border-color: var(--accent-color);
}
.stat-icon {
    width: 48px;
    height: 48px;
    border-radius: 1rem;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.5rem;
}
.stat-value {
    font-size: 1.75rem;
    font-weight: 800;
    line-height: 1;
}
.stat-label {
    font-size: 0.8rem;
    color: var(--text-secondary);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
```

### C. Badge Components
```css
.badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.25rem 0.7rem;
    border-radius: 9999px;
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}
.badge-success { background: rgba(34, 197, 94, 0.15); color: #4ade80; }
.badge-warning { background: rgba(245, 158, 11, 0.15); color: #fbbf24; }
.badge-error { background: rgba(239, 68, 68, 0.15); color: #f87171; }
.badge-info { background: rgba(56, 189, 248, 0.15); color: #38bdf8; }
.badge-neutral { background: rgba(148, 163, 184, 0.15); color: #94a3b8; }
```

### D. Form Enhancements
```css
.form-card {
    background: rgba(30, 41, 59, 0.5);
    border: 1px solid var(--border);
    border-radius: 0.75rem;
    padding: 1.5rem;
    margin-bottom: 1rem;
}
.form-section-title {
    font-size: 0.85rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--accent-color);
    margin-bottom: 1rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}
.input-group {
    margin-bottom: 1rem;
}
.input-group label {
    display: flex;
    align-items: center;
    gap: 0.35rem;
    margin-bottom: 0.4rem;
    font-weight: 600;
}
```

### E. Tab Navigation
```css
.tab-nav {
    display: flex;
    gap: 0.25rem;
    padding: 0.25rem;
    background: rgba(15, 23, 42, 0.5);
    border-radius: 0.75rem;
    margin-bottom: 1.5rem;
    border: 1px solid var(--border);
}
.tab-btn {
    flex: 1;
    padding: 0.6rem 1rem;
    border: none;
    background: transparent;
    color: var(--text-secondary);
    border-radius: 0.5rem;
    cursor: pointer;
    font-size: 0.85rem;
    font-weight: 500;
    transition: all 0.2s ease;
}
.tab-btn:hover { color: var(--text-primary); }
.tab-btn.active {
    background: var(--accent-color);
    color: #000;
    font-weight: 600;
}
```

### F. Page Header
```css
.page-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 1.5rem;
}
.page-title {
    font-size: 1.5rem;
    font-weight: 700;
}
.page-subtitle {
    color: var(--text-secondary);
    font-size: 0.875rem;
    margin-top: 0.25rem;
}
```

### G. Timeline Component
```css
.timeline {
    position: relative;
    padding-left: 2rem;
}
.timeline::before {
    content: '';
    position: absolute;
    left: 5px;
    top: 0;
    bottom: 0;
    width: 2px;
    background: var(--border);
}
.timeline-item {
    position: relative;
    padding-bottom: 1.5rem;
}
.timeline-dot {
    position: absolute;
    left: -6px;
    top: 4px;
    width: 12px;
    height: 12px;
    border-radius: 50%;
    border: 2px solid var(--accent-color);
    background: var(--bg-color);
}
.timeline-dot.completed { background: var(--success); border-color: var(--success); }
.timeline-dot.active { background: var(--accent-color); border-color: var(--accent-color); box-shadow: 0 0 0 3px var(--accent-glow); }
```

---

## 2. Base Template Updates (`templates/base.html`)

### A. Enhanced Header with Statistics
```html
<!-- Add in sidebar -->
<div class="px-4 pb-4 border-b border-border">
    <h1 class="text-xl font-bold tracking-tight">TagTour</h1>
    <p class="text-xs text-muted-foreground mt-0.5">Guard Tour System</p>
</div>

<!-- System Info Card in sidebar -->
<div class="mt-4 px-3 py-2 bg-card rounded-lg mb-2">
    <div class="text-sm text-muted-foreground">Active Tours</div>
    <div class="text-lg font-bold text-cyan-400" id="active-tours-count">0</div>
</div>
<div class="px-3 py-2 bg-card rounded-lg mb-2">
    <div class="text-sm text-muted-foreground">Guards Online</div>
    <div class="text-lg font-bold text-green-400" id="guards-online-count">0</div>
</div>
```

### B. Page Header Block
```html
{% block page_header %}
<div class="page-header">
    <div>
        <h1 class="page-title">{% block page_title %}Dashboard{% endblock %}</h1>
        <p class="page-subtitle">{% block page_subtitle %}Welcome to TagTour{% endblock %}</p>
    </div>
    <div class="flex items-center gap-3">
        {% block page_actions %}{% endblock %}
    </div>
</div>
{% endblock %}
```

---

## 3. Admin Dashboard Improvements (`templates/admin.html`)

### A. Dashboard Statistics Row
```html
{% block content %}
<!-- Statistics Cards - shown on all admin pages -->
<div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6" id="admin-stats" style="display:none;">
    <div class="stat-card">
        <div class="stat-icon bg-cyan-500/20 text-cyan-400">👥</div>
        <div>
            <div class="stat-value" id="stat-clients">0</div>
            <div class="stat-label">Clients</div>
        </div>
    </div>
    <div class="stat-card">
        <div class="stat-icon bg-green-500/20 text-green-400">🛡️</div>
        <div>
            <div class="stat-value" id="stat-guards">0</div>
            <div class="stat-label">Guards</div>
        </div>
    </div>
    <div class="stat-card">
        <div class="stat-icon bg-amber-500/20 text-amber-400">📋</div>
        <div>
            <div class="stat-value" id="stat-assignments">0</div>
            <div class="stat-label">Active Tours</div>
        </div>
    </div>
    <div class="stat-card">
        <div class="stat-icon bg-purple-500/20 text-purple-400">✅</div>
        <div>
            <div class="stat-value" id="stat-completion">0%</div>
            <div class="stat-label">Avg Completion</div>
        </div>
    </div>
</div>
<!-- Existing content... -->
{% endblock %}
```

### B. Enhanced Assignment Form
```html
<!-- In panel-assignments section -->
<div class="card">
    <h2>📋 Create Tour Assignment</h2>
    
    <!-- Tour Information Summary -->
    <div id="assignment-summary" class="hidden mb-4">
        <div class="form-card">
            <div class="form-section-title">📊 Tour Summary</div>
            <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div>
                    <div class="text-sm text-muted-foreground">Route</div>
                    <div class="font-medium" id="summary-route">-</div>
                </div>
                <div>
                    <div class="text-sm text-muted-foreground">Type</div>
                    <div class="font-medium"><span class="badge badge-info" id="summary-type">-</span></div>
                </div>
                <div>
                    <div class="text-sm text-muted-foreground">Checkpoints</div>
                    <div class="font-medium" id="summary-checkpoints">-</div>
                </div>
                <div>
                    <div class="text-sm text-muted-foreground">Est. Duration</div>
                    <div class="font-medium" id="summary-duration">-</div>
                </div>
            </div>
        </div>
    </div>

    <!-- Assignment Form -->
    <form id="form-assignment" class="mt-4">
        <!-- ... existing form fields ... -->
    </form>
</div>
```

### C. Enhanced Guards Table
```html
<table id="table-guards">
    <thead>
        <tr>
            <th>Guard</th>
            <th>Client</th>
            <th>Active Tour</th>
            <th>Current Checkpoint</th>
            <th>Last Scan</th>
            <th>Progress</th>
            <th>Status</th>
            <th>Actions</th>
        </tr>
    </thead>
    <tbody>
        <!-- Dynamic content -->
    </tbody>
</table>
```

### D. Client-Specific Dashboard View
```html
<!-- In client-dashboard section -->
<div class="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-6">
    <!-- Total Guards Card -->
    <div class="card">
        <div class="flex items-center gap-4">
            <div class="w-12 h-12 bg-cyan-500/20 rounded-lg flex items-center justify-center">
                <span class="text-2xl">🛡️</span>
            </div>
            <div>
                <div class="text-2xl font-bold" id="total-guards">0</div>
                <div class="text-sm text-muted-foreground">Total Guards</div>
            </div>
        </div>
    </div>
    <!-- Active Tours Card -->
    <div class="card">
        <div class="flex items-center gap-4">
            <div class="w-12 h-12 bg-amber-500/20 rounded-lg flex items-center justify-center">
                <span class="text-2xl">📋</span>
            </div>
            <div>
                <div class="text-2xl font-bold" id="active-tours">0</div>
                <div class="text-sm text-muted-foreground">Active Tours</div>
            </div>
        </div>
    </div>
    <!-- Completion Rate Card -->
    <div class="card">
        <div class="flex items-center gap-4">
            <div class="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center">
                <span class="text-2xl">✅</span>
            </div>
            <div>
                <div class="text-2xl font-bold" id="completion-rate">0%</div>
                <div class="text-sm text-muted-foreground">Completion Rate</div>
            </div>
        </div>
    </div>
</div>
```

---

## 4. Client Dashboard Improvements (`templates/client.html`)

### A. Enhanced Performance Tab
```html
<!-- Key Metrics Row -->
<div class="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
    <div class="card text-center">
        <div class="text-3xl font-bold text-cyan-400" id="avg-score">-</div>
        <div class="text-sm text-muted-foreground mt-1">Average Score</div>
    </div>
    <div class="card text-center">
        <div class="text-3xl font-bold text-green-400" id="on-time-rate">-</div>
        <div class="text-sm text-muted-foreground mt-1">On-Time Rate</div>
    </div>
    <div class="card text-center">
        <div class="text-3xl font-bold text-amber-400" id="total-deviations">-</div>
        <div class="text-sm text-muted-foreground mt-1">Total Deviations</div>
    </div>
    <div class="card text-center">
        <div class="text-3xl font-bold text-purple-400" id="active-guards">-</div>
        <div class="text-sm text-muted-foreground mt-1">Guards Active</div>
    </div>
</div>

<!-- Date Filter -->
<div class="flex items-center gap-4 mb-6 p-3 bg-card rounded-lg">
    <label class="text-sm font-medium">Date:</label>
    <input type="date" id="report-date" class="btn btn-outline btn-sm">
    <button class="btn btn-primary btn-sm" id="btn-refresh">↻ Refresh</button>
    <span class="text-sm text-muted-foreground ml-auto" id="date-display">Today</span>
</div>
```

### B. Enhanced Leaderboard Table
```html
<table id="table-leaderboard">
    <thead>
        <tr>
            <th>#</th>
            <th>Guard</th>
            <th>Assigned Route</th>
            <th>Score</th>
            <th>Completion</th>
            <th>On-Time</th>
            <th>Fidelity</th>
            <th>Speed</th>
            <th>Status</th>
            <th>Details</th>
        </tr>
    </thead>
    <tbody>
        <!-- Dynamic content with colored score badges -->
    </tbody>
</table>
```

---

## 5. JavaScript Enhancements (`static/js/admin.js`)

### A. Statistics Loading
```javascript
async function loadAdminStats() {
    try {
        const [clients, guards, assignments] = await Promise.all([
            api.admin.listClients(),
            api.admin.listGuards(),
            api.admin.listAssignments()
        ]);
        
        document.getElementById('stat-clients').textContent = clients.length;
        document.getElementById('stat-guards').textContent = guards.length;
        document.getElementById('stat-assignments').textContent = assignments.length;
        document.getElementById('admin-stats').style.display = 'grid';
    } catch (err) {
        console.error('Failed to load stats:', err);
    }
}
```

### B. Enhanced Guard List Display
```javascript
function renderGuardRow(guard, assignment, progress) {
    const progressColor = progress >= 100 ? 'bg-green-500' :
                          progress >= 75 ? 'bg-blue-500' :
                          progress >= 50 ? 'bg-yellow-500' : 'bg-gray-500';
    
    return `
        <tr class="hover:bg-slate-700/50 transition-colors">
            <td class="font-medium">${guard.name}</td>
            <td>${guard.client_name || '-'}</td>
            <td>${assignment ? assignment.route_name : 'No assignment'}</td>
            <td>${assignment ? assignment.current_checkpoint || '-' : '-'}</td>
            <td>${assignment ? formatTimeAgo(assignment.last_scan_at) : '-'}</td>
            <td>
                <div class="flex items-center gap-2">
                    <div class="w-16 h-2 bg-slate-700 rounded-full overflow-hidden">
                        <div class="h-full ${progressColor}" style="width:${progress}%"></div>
                    </div>
                    <span class="text-sm">${progress}%</span>
                </div>
            </td>
            <td><span class="badge ${guard.is_online ? 'badge-success' : 'badge-neutral'}">${guard.is_online ? 'Online' : 'Offline'}</span></td>
            <td>
                <button onclick="viewGuardReport(${guard.id})" class="btn btn-ghost btn-xs" title="View Report">
                    📊
                </button>
            </td>
        </tr>
    `;
}
```

---

## 6. JavaScript Enhancements (`static/js/client.js`)

### A. Key Metrics Loading
```javascript
async function loadKeyMetrics() {
    try {
        const [leaderboard, activeGuards] = await Promise.all([
            api.reports.getLeaderboard(selectedClientId, selectedDate),
            api.guard.listActive({ client_id: selectedClientId })
        ]);
        
        // Calculate averages
        const scores = leaderboard.rankings.map(r => r.score);
        const avgScore = scores.length > 0 ? (scores.reduce((a, b) => a + b, 0) / scores.length * 100).toFixed(0) : '-';
        
        document.getElementById('avg-score').textContent = avgScore + '%';
        document.getElementById('active-guards').textContent = activeGuards.length;
        document.getElementById('total-deviations').textContent = leaderboard.rankings.reduce((sum, r) => sum + (r.deviations || []).length, 0);
        
    } catch (err) {
        console.error('Failed to load metrics:', err);
    }
}
```

### B. Enhanced Leaderboard Display
```javascript
function renderLeaderboardRow(rank, guard) {
    const scoreColor = guard.score >= 0.9 ? 'text-green-400' :
                       guard.score >= 0.7 ? 'text-blue-400' :
                       guard.score >= 0.5 ? 'text-yellow-400' : 'text-red-400';
    
    return `
        <tr class="hover:bg-slate-700/30 transition-colors cursor-pointer" onclick="openGuardReport(${guard.guard_id})">
            <td class="text-center font-bold ${rank <= 3 ? 'text-xl' : ''}">
                ${rank <= 3 ? ['🥇','🥈','🥉'][rank-1] : rank}
            </td>
            <td class="font-medium">${guard.guard_name}</td>
            <td>${guard.route_name || '-'}</td>
            <td>
                <span class="px-2 py-0.5 rounded-full text-xs font-bold ${scoreColor} bg-slate-700">
                    ${(guard.score * 100).toFixed(1)}%
                </span>
            </td>
            <td>${(guard.completion_percentage || 0).toFixed(0)}%</td>
            <td>${(guard.on_time_percentage || 0).toFixed(0)}%</td>
            <td>${(guard.fidelity_percentage || 0).toFixed(0)}%</td>
            <td>${(guard.speed_percentage || 0).toFixed(0)}%</td>
            <td><span class="badge ${guard.is_complete ? 'badge-success' : 'badge-warning'}">${guard.is_complete ? 'Complete' : 'In Progress'}</span></td>
            <td><button class="btn btn-ghost btn-xs">→</button></td>
        </tr>
    `;
}
```

---

## 7. Timeline View for Tour Creation (`templates/admin.html`)

```html
<!-- Add in panel-assignments section after form -->
<div class="card mt-4 hidden" id="tour-timeline-view">
    <h2>📅 Tour Timeline Preview</h2>
    <div class="form-card mt-4">
        <div class="form-section-title">🗓️ Scheduled Route</div>
        <div class="timeline" id="tour-timeline">
            <!-- Generated dynamically -->
        </div>
    </div>
</div>
```

### JavaScript for Timeline
```javascript
function renderTourTimeline(checkpoints) {
    const timeline = document.getElementById('tour-timeline');
    if (!timeline) return;
    
    timeline.innerHTML = checkpoints.map((cp, index) => `
        <div class="timeline-item">
            <div class="timeline-dot ${index === 0 ? 'active' : ''}"></div>
            <div class="form-card ${index === 0 ? 'border-l-2 border-cyan-500/50' : ''}">
                <div class="flex justify-between items-start">
                    <div>
                        <h4 class="font-medium">${cp.name}</h4>
                        <p class="text-sm text-muted-foreground mt-1">${cp.nfc_tag_id}</p>
                    </div>
                    <div class="text-right">
                        <span class="badge badge-neutral">Order ${cp.order_index}</span>
                        ${cp.time_window ? `<span class="text-xs text-muted-foreground block mt-1">${cp.time_window.start} - ${cp.time_window.end}</span>` : ''}
                    </div>
                </div>
                ${index === 0 ? '<div class="text-xs text-cyan-400 mt-2">⬅️ Start here</div>' : ''}
            </div>
        </div>
    `).join('');
}
```

---

## 8. Map Integration for Live Monitoring (`static/js/live-map.js`)

### Improved Marker Design
```javascript
function createGuardMarker(data) {
    const isActive = isRecentlyActive(data.last_scanned_at);
    const color = isActive ? '#22c55e' : '#94a3b8';
    
    return L.divIcon({
        className: 'custom-div-icon',
        html: `
            <div style="position: relative;">
                <div style="
                    background-color: ${color};
                    width: 14px;
                    height: 14px;
                    border-radius: 50%;
                    border: 2px solid white;
                    box-shadow: 0 0 8px ${color}88;
                "></div>
                <div style="
                    position: absolute;
                    top: 18px;
                    left: 50%;
                    transform: translateX(-50%);
                    background: rgba(15,23,42,0.8);
                    color: white;
                    padding: 2px 6px;
                    border-radius: 4px;
                    font-size: 10px;
                    white-space: nowrap;
                ">
                    ${data.guard_name}
                </div>
            </div>
        `,
        iconSize: [14, 14],
        iconAnchor: [7, 7]
    });
}
```

### Live Activity Feed
```javascript
function addActivityLog(message) {
    const feed = document.getElementById('activity-feed');
    if (!feed) return;
    
    const entry = document.createElement('div');
    entry.className = 'flex items-center gap-2 p-1.5 bg-slate-800/50 rounded';
    entry.innerHTML = `
        <span class="text-xs text-muted-foreground">${new Date().toLocaleTimeString()}</span>
        <span class="text-sm">${message}</span>
    `;
    feed.prepend(entry);
    
    // Keep only last 20 entries
    while (feed.children.length > 20) {
        feed.removeChild(feed.lastChild);
    }
}
```

---

## 9. Responsive Design Improvements

### Mobile-Specific Adjustments
```css
@media (max-width: 768px) {
    .sidebar {
        width: 60px;
    }
    .logo {
        font-size: 1.2rem;
        margin-bottom: 1rem;
    }
    .nav-item span {
        display: none;
    }
    .main-content {
        margin-left: 60px;
        padding: 1rem;
    }
    .page-header {
        flex-direction: column;
        align-items: flex-start;
        gap: 0.5rem;
    }
    .stat-card {
        padding: 1rem;
    }
}
```

### Tablet Adjustments
```css
@media (min-width: 769px) and (max-width: 1024px) {
    .grid-4 {
        grid-template-columns: repeat(2, 1fr);
    }
    .table-container {
        overflow-x: auto;
    }
}
```

---

## 10. Animations & Transitions

```css
/* Page transitions */
.page-enter {
    opacity: 0;
    transform: translateY(10px);
    animation: pageIn 0.3s ease forwards;
}

@keyframes pageIn {
    to { opacity: 1; transform: translateY(0); }
}

/* Tooltip */
.tooltip {
    position: relative;
}
.tooltip::after {
    content: attr(data-tip);
    position: absolute;
    bottom: 100%;
    left: 50%;
    transform: translateX(-50%);
    padding: 0.4rem 0.6rem;
    background: var(--bg-color);
    border: 1px solid var(--border);
    border-radius: 0.5rem;
    font-size: 0.75rem;
    white-space: nowrap;
    opacity: 0;
    transition: opacity 0.2s;
}
.tooltip:hover::after { opacity: 1; }

/* Pulse animation for online indicators */
@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.5; }
}
.pulse { animation: pulse 2s infinite; }
```

---

## Implementation Order

1. **Phase 1: CSS Foundation** (stat cards, badges, form enhancements)
2. **Phase 2: Layout Updates** (page headers, sidebar stats, responsive adjustments)
3. **Phase 3: Admin Dashboard** (enhanced guard table, assignment improvements)
4. **Phase 4: Client Dashboard** (metrics cards, leaderboard enhancements)
5. **Phase 5: Interactive Features** (timeline preview, activity feed, tooltips)
6. **Phase 6: Polish** (animations, mobile refinements, final testing)