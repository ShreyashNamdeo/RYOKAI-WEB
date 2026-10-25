function getAnonId() {
    let id = localStorage.getItem('anon_id');
    if (!id) {
        id = 'anon_' + Math.random().toString(36).substr(2, 9);
        try { localStorage.setItem('anon_id', id); } catch(e) { console.warn("Could not save anon_id", e); }
    }
    return id;
}

function trackEvent(name, props={}) {
    fetch('/api/events/', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({name, props, anon_id: getAnonId()})
    }).catch(e => console.error(e));
}

// Track page view
window.addEventListener('load', () => trackEvent('page_view', {path: window.location.pathname}));
