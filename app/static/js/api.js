/* Thin fetch wrapper that attaches the CSRF token from <meta name="csrf-token">. */
(function () {
  const csrfMeta = document.querySelector('meta[name="csrf-token"]');
  const CSRF_TOKEN = csrfMeta ? csrfMeta.getAttribute('content') : '';

  async function request(method, url, body) {
    const opts = {
      method,
      credentials: 'same-origin',
      headers: {
        'Accept': 'application/json',
        'X-CSRFToken': CSRF_TOKEN,
      },
    };
    if (body !== undefined) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
    const resp = await fetch(url, opts);
    if (resp.status === 204) return null;
    let data = null;
    try { data = await resp.json(); } catch (_) { /* no body */ }
    if (!resp.ok) {
      const err = new Error((data && data.error) || `http_${resp.status}`);
      err.status = resp.status;
      err.data = data;
      throw err;
    }
    return data;
  }

  window.NoteItAPI = {
    listFolders: () => request('GET', '/api/folders'),
    createFolder: (name) => request('POST', '/api/folders', { name }),
    renameFolder: (id, name) => request('PATCH', `/api/folders/${id}`, { name }),
    deleteFolder: (id) => request('DELETE', `/api/folders/${id}`),

    listNotes: (folderId) => {
      const qs = folderId ? `?folder_id=${encodeURIComponent(folderId)}` : '';
      return request('GET', `/api/notes${qs}`);
    },
    createNote: (payload) => request('POST', '/api/notes', payload),
    getNote: (id) => request('GET', `/api/notes/${id}`),
    updateNote: (id, payload) => request('PATCH', `/api/notes/${id}`, payload),
    deleteNote: (id) => request('DELETE', `/api/notes/${id}`),

    search: (q) => request('GET', `/api/search?q=${encodeURIComponent(q)}`),
  };
})();
