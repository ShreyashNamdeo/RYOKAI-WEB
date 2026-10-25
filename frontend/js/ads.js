document.addEventListener('DOMContentLoaded', async () => {
    const consent = localStorage.getItem('consent_ads');
    if (!consent) {
        document.getElementById('consent-banner').style.display = 'flex';
    }

    const page = document.querySelector('.ad-container')?.dataset.adPage;
    if (!page) return;

    try {
        const res = await fetch(`/api/ads/slots?page=${page}`);
        if (!res.ok) return;
        const slots = await res.json();
        
        const containers = document.querySelectorAll('.ad-container');
        slots.forEach(slot => {
            const container = Array.from(containers).find(c => c.dataset.adPosition === slot.position);
            if (container) {
                if (slot.html) {
                    container.innerHTML = slot.html;
                } else {
                    container.innerHTML = '<div class="ad-placeholder">Advertisement</div>';
                }
                
                // Intersection observer for impressions
                const observer = new IntersectionObserver((entries) => {
                    entries.forEach(entry => {
                            fetch('/api/ads/impression', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({slot_id: slot.id})
                            });
                            observer.unobserve(entry.target);
                        }
                    });
                });
                observer.observe(container);

                container.addEventListener('click', () => {
                    fetch('/api/ads/click', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({slot_id: slot.id})
                    });
                });
            }
        });
    } catch(e) {
        console.error("Ads error:", e);
    }
});

function acceptAds(consent) {
    localStorage.setItem('consent_ads', consent);
    document.getElementById('consent-banner').style.display = 'none';
}
