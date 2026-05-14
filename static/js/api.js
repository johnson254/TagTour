/**
 * TagTour API Wrapper
 * Centralized place for all fetch calls.
 */

const BASE_URL = window.GUARD_TOUR_API_URL || ''; // Empty string means relative to current host

async function apiRequest(endpoint, options = {}) {
    const url = `${BASE_URL}${endpoint}`;
    
    // Default headers
    const headers = {
        'Content-Type': 'application/json',
        ...options.headers
    };

    try {
        const response = await fetch(url, { ...options, headers });
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || `HTTP Error ${response.status}`);
        }

        return data;
    } catch (error) {
        throw error;
    }
}

const api = {
    // Admin Endpoints
    admin: {
        createClient: (name) => apiRequest('/admin/clients', { method: 'POST', body: JSON.stringify({ name }) }),
        listClients: () => apiRequest('/admin/clients'),
        
        createGuard: (name, client_id) => apiRequest('/admin/guards', { method: 'POST', body: JSON.stringify({ name, client_id }) }),
        listGuards: (client_id) => apiRequest(`/admin/guards?client_id=${client_id}`),
        
        createRoute: (data) => apiRequest('/admin/routes', { method: 'POST', body: JSON.stringify(data) }),
        listRoutes: (client_id) => apiRequest(`/admin/routes?client_id=${client_id}`),
        
        createCheckpoint: (data) => apiRequest('/admin/checkpoints', { method: 'POST', body: JSON.stringify(data) }),
        
        createTimeWindow: (data) => apiRequest('/admin/time-windows', { method: 'POST', body: JSON.stringify(data) }),
        
        createAssignment: (data) => apiRequest('/admin/assign', { method: 'POST', body: JSON.stringify(data) }),
        listAssignments: (client_id, date) => apiRequest(`/admin/assignments?client_id=${client_id}&date=${date}`),
        
        sendNotification: (data) => apiRequest('/admin/notifications/send', { method: 'POST', body: JSON.stringify(data) }),
        listNotifications: (guard_id) => apiRequest(`/admin/notifications?guard_id=${guard_id}`),
        
        setScoringConfig: (data) => apiRequest('/admin/scoring-config', { method: 'POST', body: JSON.stringify(data) })
    },

    // Guard Endpoints
    guard: {
        getRoute: (guard_id, date) => apiRequest(`/guard/route?guard_id=${guard_id}&date=${date}`),
        registerFCM: (guard_id, fcm_token) => apiRequest('/guard/fcm-token', { method: 'POST', body: JSON.stringify({ guard_id, fcm_token }) })
    },

    // Report Endpoints
    reports: {
        getLeaderboard: (client_id, date) => apiRequest(`/reports/leaderboard?client_id=${client_id}&date=${date}`),
        getGuardReport: (guard_id, date) => apiRequest(`/reports/guard/${guard_id}?date=${date}`),
        getHistory: (guard_id, start, end) => apiRequest(`/reports/guard-history/${guard_id}?start=${start}&end=${end}`),
        
        getExportUrls: (client_id, assignment_id, date) => ({
            csv: `/reports/export/csv?client_id=${client_id}&date=${date}`,
            gpx: `/reports/export/gpx?assignment_id=${assignment_id}`,
            kml: `/reports/export/kml?assignment_id=${assignment_id}`
        })
    }
};
