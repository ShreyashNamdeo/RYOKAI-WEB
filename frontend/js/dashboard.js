async function loadDashboard() {
    const me = await api.get('/api/auth/me');
    if (!me) return;
    document.getElementById('user-info').innerText = me.riot_id;
    document.getElementById('mind-card').src = `/api/card/${encodeURIComponent(me.riot_id)}.svg`;

    // Load Stats
    const stats = await api.get('/api/stats/overview');
    document.getElementById('stats-content').innerHTML = `
        <p>K/D: ${stats.kd} | Win Rate: ${stats.win_rate}% | Headshot: ${stats.hs_percent}%</p>
        <p>Best Agent: ${stats.best_agent} | Best Map: ${stats.best_map}</p>
    `;

    // Draw chart
    const chart = document.getElementById('trend-chart');
    const maxVal = Math.max(...stats.trends.acs);
    const minVal = Math.min(...stats.trends.acs);
    const range = maxVal - minVal;
    let pathD = `M 0,100 `;
    stats.trends.acs.forEach((val, i) => {
        const x = (i / (stats.trends.acs.length - 1)) * 100; // %
        const y = 100 - ((val - minVal) / range) * 100; // %
        pathD += `L ${x}%,${y}% `;
    });
    chart.innerHTML = `<path d="${pathD}" fill="none" stroke="var(--accent)" stroke-width="2"/>`;

    // Load matches
    const matches = await api.get('/api/matches/');
    const list = document.getElementById('matches-list');
    list.innerHTML = matches.map(m => `
        <div style="display: flex; justify-content: space-between; padding: 10px; border-bottom: 1px solid #333;">
            <span>${m.map} - ${m.agent} (${m.mode})</span>
            <button onclick="window.location.href='/match.html?id=${m.id}'">Analyse</button>
        </div>
    `).join('');
}

async function logout() {
    await api.post('/api/auth/logout', {});
    window.location.href = '/index.html';
}

function copyMindCard() {
    navigator.clipboard.writeText(window.location.origin + document.getElementById('mind-card').src);
    alert('Copied!');
}

loadDashboard();
