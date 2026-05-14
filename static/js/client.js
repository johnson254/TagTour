/**
 * TagTour Client Logic
 */

let performanceChart;
let reportMap;
let pathPolyline;
let checkpointMarkers = [];

document.addEventListener('DOMContentLoaded', () => {
    if (!window.CLIENT_ID) {
        showToast('Client ID missing in URL', 'error');
        return;
    }

    initTabs();
    initDate();
    loadClientHeader();
    loadDashboardData();
    loadKeyMetrics();
    initReportModal();
});

function initTabs() {
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const tab = item.dataset.tab;
            navItems.forEach(i => i.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.add('hidden'));
            
            item.classList.add('active');
            document.getElementById(`tab-${tab}`).classList.remove('hidden');

            if (tab === 'live') initLiveMap();
        });
    });
}

function initDate() {
    const picker = document.getElementById('report-date');
    picker.value = new Date().toISOString().split('T')[0];
    picker.addEventListener('change', loadDashboardData);
}

async function loadClientHeader() {
    try {
        const clients = await api.admin.listClients();
        const client = clients.find(c => c.id === window.CLIENT_ID);
        if (client) {
            document.getElementById('client-name-title').textContent = client.name;
        }
    } catch (err) {
        console.error('Failed to load client name');
    }
}

async function loadDashboardData() {
    const date = document.getElementById('report-date').value;
    showLoading(true);
    try {
        const data = await api.reports.getLeaderboard(window.CLIENT_ID, date);
        renderLeaderboard(data.rankings);
        renderChart(data.rankings.slice(0, 5));
    } catch (err) {
        window.handleApiError(err);
    } finally {
        showLoading(false);
    }
}

async function loadKeyMetrics() {
    const date = document.getElementById('report-date').value;
    try {
        const leaderboard = await api.reports.getLeaderboard(window.CLIENT_ID, date);
        const scores = leaderboard.rankings.map(r => r.score);
        const avgScore = scores.length > 0 ? (scores.reduce((a, b) => a + b, 0) / scores.length * 100).toFixed(0) : '-';
        
        document.getElementById('avg-score').textContent = avgScore + '%';
        document.getElementById('total-guards').textContent = leaderboard.rankings.length;
        document.getElementById('active-guards').textContent = leaderboard.rankings.filter(r => r.completion_rate > 0).length;
        
        const totalDeviations = leaderboard.rankings.reduce((sum, r) => sum + (r.deviations?.length || 0), 0);
        document.getElementById('total-deviations').textContent = totalDeviations;
    } catch (err) {
        console.error('Failed to load key metrics:', err);
    }
}

function renderLeaderboard(rankings) {
    const tbody = document.querySelector('#table-leaderboard tbody');
    tbody.innerHTML = rankings.length ? rankings.map((r, i) => {
        const scoreColor = r.score >= 0.9 ? 'text-green-400' :
                           r.score >= 0.7 ? 'text-blue-400' :
                           r.score >= 0.5 ? 'text-yellow-400' : 'text-red-400';
        
        return `
        <tr class="cursor-pointer hover:bg-slate-700/30 transition-colors" onclick="openReport(${r.guard_id}, '${r.guard_name}')">
            <td class="text-center font-bold ${i < 3 ? 'text-xl' : ''}">
                ${i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : i + 1}
            </td>
            <td class="font-medium">${r.guard_name}</td>
            <td>${r.route_name || '-'}</td>
            <td>
                <span class="px-2 py-0.5 rounded-full text-xs font-bold ${scoreColor} bg-slate-700">
                    ${(r.score * 100).toFixed(1)}%
                </span>
            </td>
            <td>${(r.completion_rate || 0).toFixed(0)}%</td>
            <td>${(r.on_time_rate || 0).toFixed(0)}%</td>
            <td>${(r.fidelity_rate || 0).toFixed(0)}%</td>
            <td>${(r.speed_score || 0).toFixed(0)}%</td>
            <td><span class="badge ${r.is_complete ? 'badge-success' : 'badge-warning'}">${r.is_complete ? 'Complete' : 'In Progress'}</span></td>
            <td><button class="btn btn-ghost btn-xs">→</button></td>
        </tr>
    `}).join('') : '<tr><td colspan="10" class="empty-state">No rankings for this date</td></tr>';
}

function renderChart(topRankings) {
    const ctx = document.getElementById('performance-chart').getContext('2d');
    
    if (performanceChart) performanceChart.destroy();

    performanceChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: topRankings.map(r => r.guard_name),
            datasets: [{
                label: 'Score',
                data: topRankings.map(r => r.score),
                backgroundColor: 'rgba(56, 189, 248, 0.5)',
                borderColor: '#38bdf8',
                borderWidth: 1,
                borderRadius: 5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: { beginAtZero: true, max: 1, grid: { color: 'rgba(255,255,255,0.1)' } },
                x: { grid: { display: false } }
            },
            plugins: {
                legend: { display: false }
            }
        }
    });
}

// ── Report Modal ──
function initReportModal() {
    document.querySelector('.close-modal').addEventListener('click', () => {
        document.getElementById('report-modal').classList.add('hidden');
    });
}

async function openReport(guardId, guardName) {
    const date = document.getElementById('report-date').value;
    const modal = document.getElementById('report-modal');
    document.getElementById('modal-title').textContent = `Guard Report - ${guardName} - ${date}`;
    modal.classList.remove('hidden');

    showLoading(true);
    try {
        const report = await api.reports.getGuardReport(guardId, date);
        
        // Update Metrics
        document.getElementById('metric-completion').textContent = `${report.completion_rate.toFixed(1)}%`;
        document.getElementById('metric-ontime').textContent = `${report.on_time_rate.toFixed(1)}%`;
        document.getElementById('metric-fidelity').textContent = `${report.fidelity_rate.toFixed(1)}%`;
        document.getElementById('metric-speed').textContent = `${report.speed_score.toFixed(2)}`;

        // Deviations Table
        const devBody = document.querySelector('#table-deviations tbody');
        devBody.innerHTML = report.deviations.length ? report.deviations.map(d => `
            <tr>
                <td>${d.checkpoint_name}</td>
                <td class="text-error">${d.reason}</td>
                <td>${d.scanned_at ? new Date(d.scanned_at).toLocaleTimeString() : 'N/A'}</td>
                <td>${d.gps_error_meters ? d.gps_error_meters + 'm' : '-'}</td>
            </tr>
        `).join('') : '<tr><td colspan="4" class="empty-state">No deviations recorded</td></tr>';

        // Map
        initReportMap(report);

        // Export Buttons
        const urls = api.reports.getExportUrls(window.CLIENT_ID, report.assignment_id, date);
        document.getElementById('btn-export-csv').onclick = () => window.location.href = urls.csv;
        document.getElementById('btn-export-gpx').onclick = () => window.location.href = urls.gpx;
        document.getElementById('btn-export-kml').onclick = () => window.location.href = urls.kml;

    } catch (err) {
        window.handleApiError(err);
    } finally {
        showLoading(false);
    }
}

function initReportMap(report) {
    if (!reportMap) {
        reportMap = L.map('report-map').setView([0, 0], 2);
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(reportMap);
    }

    // Clear old layers
    if (pathPolyline) reportMap.removeLayer(pathPolyline);
    checkpointMarkers.forEach(m => reportMap.removeLayer(m));
    checkpointMarkers = [];

    // Draw path if we have scans
    const pathCoords = []; 
    
    if (report.deviations && report.deviations.length) {
        report.deviations.forEach(d => {
            if (d.lat && d.lng) {
                const marker = L.marker([d.lat, d.lng], { 
                    icon: L.divIcon({ className: 'bg-error w-3 h-3 rounded-full border-2 border-white' }) 
                }).addTo(reportMap);
                checkpointMarkers.push(marker);
                pathCoords.push([d.lat, d.lng]);
            }
        });
    }

    if (pathCoords.length) {
        pathPolyline = L.polyline(pathCoords, { color: '#38bdf8' }).addTo(reportMap);
        reportMap.fitBounds(pathPolyline.getBounds());
    } else {
        reportMap.setView([0, 0], 2);
    }
}