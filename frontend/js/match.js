const urlParams = new URLSearchParams(window.location.search);
const matchId = urlParams.get('id');

async function loadMatch() {
    const match = await api.get(`/api/matches/${matchId}`);
    if (!match) return;
    document.getElementById('match-title').innerText = `${match.map} - ${match.agent}`;

    // Start Analysis
    const analysisRes = await api.post(`/api/analysis/${matchId}`, {});
    if (analysisRes.cached) {
        renderAnalysis(analysisRes.report);
    } else {
        document.getElementById('progress-container').style.display = 'block';
        streamAnalysis(analysisRes.job_id);
    }
}

function streamAnalysis(jobId) {
    const evtSource = new EventSource(`/api/analysis/job/${jobId}/stream`);
    evtSource.onmessage = function(e) {
        const data = JSON.parse(e.data);
        if (data.error) {
            alert('Analysis failed: ' + data.error);
            evtSource.close();
            document.getElementById('progress-container').style.display = 'none';
        } else if (data.progress !== undefined) {
            document.getElementById('progress-text').innerText = data.progress;
            document.getElementById('progress-bar').style.width = `${data.progress}%`;
        } else if (data.done) {
            evtSource.close();
            document.getElementById('progress-container').style.display = 'none';
            renderAnalysis(data.report);
        }
    };
}

function renderAnalysis(report) {
    document.getElementById('analysis-results').style.display = 'block';
    
    const timeline = document.getElementById('timeline');
    timeline.innerHTML = '';
    
    report.rounds.forEach(r => {
        r.decisions.forEach(d => {
            const marker = document.createElement('div');
            marker.className = `timeline-marker marker-${d.verdict}`;
            marker.title = `Round ${r.round_no}: ${d.type}`;
            marker.onclick = () => showDetail(r.round_no, d);
            timeline.appendChild(marker);
        });
    });

    document.getElementById('habits-list').innerHTML = report.habits.map(h => `<li><strong>${h.name}</strong>: ${h.evidence}</li>`).join('');
    document.getElementById('strengths-list').innerHTML = report.strengths.map(s => `<li>${s}</li>`).join('');
    document.getElementById('drill-text').innerText = report.drill;
}

function showDetail(round_no, decision) {
    const panel = document.getElementById('detail-panel');
    panel.style.display = 'block';
    panel.innerHTML = `
        <strong>Round ${round_no} - ${decision.type.toUpperCase()}</strong>
        <span style="color: var(--${decision.verdict}); float: right; text-transform: uppercase;">${decision.verdict}</span>
        <p>${decision.reason}</p>
        <small>Confidence: ${Math.round(decision.confidence * 100)}%</small>
    `;
}

loadMatch();
