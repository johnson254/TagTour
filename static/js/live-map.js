/**
 * TagTour Live Monitoring Logic
 */

let liveMap;
let guardMarkers = {};
let ws;

function initLiveMap() {
    if (liveMap) return;

    liveMap = L.map('live-map').setView([0, 0], 2);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(liveMap);
    
    connectWebSocket();
}

function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/live?client_id=${window.CLIENT_ID}`;
    
    const statusEl = document.getElementById('ws-status');
    const alertEl = document.getElementById('ws-alert');

    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
        statusEl.textContent = 'Connected Live';
        statusEl.className = 'text-success text-sm';
        alertEl.classList.add('hidden');
    };

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        updateGuardMarker(data);
    };

    ws.onclose = () => {
        statusEl.textContent = 'Disconnected';
        statusEl.className = 'text-error text-sm';
        alertEl.classList.remove('hidden');
        
        // Auto-reconnect every 5 seconds
        setTimeout(connectWebSocket, 5000);
    };

    ws.onerror = (err) => {
        console.error('WebSocket Error:', err);
        ws.close();
    };
}

function updateGuardMarker(data) {
    const { guard_id, guard_name, lat, lng, last_scanned_at } = data;
    
    // Calculate if active (scanned in last 30 min)
    const isRecentlyActive = (new Date() - new Date(last_scanned_at)) < (30 * 60 * 1000);
    const markerColor = isRecentlyActive ? '#22c55e' : '#94a3b8';

    const icon = L.divIcon({
        className: 'custom-div-icon',
        html: `<div style="background-color: ${markerColor}; width: 12px; height: 12px; border-radius: 50%; border: 2px solid white;"></div>`,
        iconSize: [12, 12],
        iconAnchor: [6, 6]
    });

    if (guardMarkers[guard_id]) {
        guardMarkers[guard_id].setLatLng([lat, lng]);
        guardMarkers[guard_id].setIcon(icon);
        guardMarkers[guard_id].setTooltipContent(`${guard_name}<br><small>Last scan: ${new Date(last_scanned_at).toLocaleTimeString()}</small>`);
    } else {
        const marker = L.marker([lat, lng], { icon }).addTo(liveMap);
        marker.bindTooltip(`${guard_name}<br><small>Last scan: ${new Date(last_scanned_at).toLocaleTimeString()}</small>`, { permanent: false });
        guardMarkers[guard_id] = marker;
        
        // Center map on first guard if map is at world view
        if (liveMap.getZoom() <= 2) {
            liveMap.setView([lat, lng], 15);
        }
    }
}
