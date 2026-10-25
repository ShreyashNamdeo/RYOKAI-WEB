const api = {
    async get(url) {
        const res = await fetch(url);
        if (res.status === 401) {
            window.location.href = '/index.html';
            return null;
        }
        return res.json();
    },
    async post(url, data) {
        const res = await fetch(url, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        return res.json();
    }
};
