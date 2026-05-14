/**
 * TagTour Notifications Logic
 */

function initNotifications() {
    const form = document.getElementById('form-notification');
    if (!form) return;

    form.addEventListener('submit', (e) => {
        e.preventDefault();
        const guardIds = Array.from(document.querySelectorAll('.notif-guard-check:checked')).map(cb => parseInt(cb.value));
        
        if (guardIds.length === 0) {
            showToast('Please select at least one guard', 'error');
            return;
        }

        const data = {
            guard_ids: guardIds,
            title: document.getElementById('notif-title').value,
            body: document.getElementById('notif-body').value
        };

        runTask(async () => {
            await api.admin.sendNotification(data);
            form.reset();
            document.getElementById('notif-guards-list').innerHTML = '<p class="empty-state">No guards selected</p>';
            showToast('Notification sent successfully');
        });
    });

    const clientSelect = document.getElementById('notif-client-id');
    if (clientSelect) {
        clientSelect.addEventListener('change', async (e) => {
            if (!e.target.value) return;
            const guards = await api.admin.listGuards(e.target.value);
            const list = document.getElementById('notif-guards-list');
            list.innerHTML = guards.length ? guards.map(g => `
                <div class="flex items-center gap-2 p-2 hover:bg-slate-800 rounded transition-colors">
                    <input type="checkbox" class="notif-guard-check w-4 h-4 accent-accent" value="${g.id}" id="notif-g-${g.id}">
                    <label for="notif-g-${g.id}" class="mb-0 cursor-pointer flex-1">${g.name}</label>
                </div>
            `).join('') : '<p class="empty-state">No guards found for this client</p>';
        });
    }
}

// Export for use in admin.js
window.initNotifications = initNotifications;
