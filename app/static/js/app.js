/* NoteIt SPA glue. State + DOM bindings for folders, notes, search, editor. */
(function () {
  const api = window.NoteItAPI;

  const shellEl = document.getElementById('app-shell');
  const sidebarEl = document.getElementById('sidebar');
  const sidebarBackdrop = document.getElementById('sidebar-backdrop');
  const sidebarToggle = document.getElementById('sidebar-toggle');

  const folderListEl = document.getElementById('folder-list');
  const noteListEl = document.getElementById('note-list');
  const notesHeading = document.getElementById('notes-heading');
  const newFolderBtn = document.getElementById('new-folder-btn');
  const newNoteBtn = document.getElementById('new-note-btn');
  const searchInput = document.getElementById('navbar-search');

  const editorEmpty = document.getElementById('editor-empty');
  const editorPane = document.getElementById('editor-pane');
  const titleInput = document.getElementById('note-title');
  const contentInput = document.getElementById('note-content');
  const previewEl = document.getElementById('note-preview');
  const modeEditBtn = document.getElementById('mode-edit');
  const modePreviewBtn = document.getElementById('mode-preview');
  const saveStatus = document.getElementById('save-status');
  const deleteBtn = document.getElementById('delete-note-btn');
  const backBtn = document.getElementById('back-to-list');

  const state = {
    folders: [],
    notes: [],
    selectedFolderId: null,
    selectedNoteId: null,
    isSearching: false,
    saveTimer: null,
  };

  marked.setOptions({ gfm: true, breaks: true, headerIds: false, mangle: false });
  function renderMarkdownClient(text) {
    return DOMPurify.sanitize(marked.parse(text || ''));
  }

  /* ---------- icons (kept here so JS-built nodes stay CSP-friendly) ------- */

  const ICON_FOLDER =
    '<svg class="nt-folder-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"'
    + ' stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    + '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'
    + '</svg>';
  const ICON_ALL =
    '<svg class="nt-folder-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"'
    + ' stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    + '<rect x="3" y="4" width="18" height="4" rx="1"/>'
    + '<rect x="3" y="10" width="18" height="4" rx="1"/>'
    + '<rect x="3" y="16" width="18" height="4" rx="1"/></svg>';
  const ICON_PENCIL =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"'
    + ' stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    + '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>';
  const ICON_TRASH =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"'
    + ' stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    + '<polyline points="3 6 5 6 21 6"/>'
    + '<path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>'
    + '<path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>';

  /* ---------- sidebar (mobile) ------------------------------------------- */

  function openSidebar() {
    sidebarEl.classList.add('open');
    sidebarBackdrop.classList.add('show');
  }
  function closeSidebar() {
    sidebarEl.classList.remove('open');
    sidebarBackdrop.classList.remove('show');
  }
  if (sidebarToggle) {
    sidebarToggle.addEventListener('click', () => {
      sidebarEl.classList.contains('open') ? closeSidebar() : openSidebar();
    });
    sidebarBackdrop.addEventListener('click', closeSidebar);
  }

  /* ---------- save status ------------------------------------------------ */

  function setSaveStatus(text, cls = '') {
    saveStatus.textContent = text;
    saveStatus.className = 'nt-save-status ' + cls;
  }

  /* ---------- folder rendering ------------------------------------------- */

  function buildFolderItem({ label, icon, active, onClick, actions }) {
    const li = document.createElement('li');
    li.className = 'nt-folder-item' + (active ? ' active' : '');
    li.tabIndex = 0;
    li.insertAdjacentHTML('beforeend', icon);
    const name = document.createElement('span');
    name.className = 'nt-folder-name';
    name.textContent = label;
    li.appendChild(name);
    if (actions && actions.length) {
      const wrap = document.createElement('span');
      wrap.className = 'nt-folder-actions';
      for (const a of actions) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'nt-icon-btn';
        btn.title = a.title;
        btn.setAttribute('aria-label', a.title);
        btn.insertAdjacentHTML('beforeend', a.icon);
        btn.addEventListener('click', (e) => { e.stopPropagation(); a.onClick(); });
        wrap.appendChild(btn);
      }
      li.appendChild(wrap);
    }
    li.addEventListener('click', onClick);
    li.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onClick(); }
    });
    return li;
  }

  function renderFolders() {
    folderListEl.innerHTML = '';
    folderListEl.appendChild(buildFolderItem({
      label: 'All notes',
      icon: ICON_ALL,
      active: state.selectedFolderId === null && !state.isSearching,
      onClick: () => selectFolder(null),
    }));
    for (const f of state.folders) {
      folderListEl.appendChild(buildFolderItem({
        label: f.name,
        icon: ICON_FOLDER,
        active: state.selectedFolderId === f.id,
        onClick: () => selectFolder(f.id),
        actions: [
          { title: 'Rename', icon: ICON_PENCIL, onClick: () => renameFolder(f) },
          { title: 'Delete', icon: ICON_TRASH,  onClick: () => deleteFolder(f) },
        ],
      }));
    }
  }

  /* ---------- notes list rendering --------------------------------------- */

  function fmtDate(iso) {
    try {
      const d = new Date(iso);
      const now = new Date();
      const sameDay = d.toDateString() === now.toDateString();
      return sameDay
        ? d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        : d.toLocaleDateString([], { month: 'short', day: 'numeric' });
    } catch { return ''; }
  }

  function renderNotes() {
    noteListEl.innerHTML = '';
    if (state.notes.length === 0) {
      const li = document.createElement('li');
      li.className = 'nt-empty';
      li.textContent = state.isSearching ? 'No matches found.' : 'No notes yet. Create one.';
      noteListEl.appendChild(li);
      return;
    }
    for (const n of state.notes) {
      const card = document.createElement('li');
      card.className = 'nt-note-card' + (state.selectedNoteId === n.id ? ' active' : '');
      card.tabIndex = 0;

      const body = document.createElement('div');
      body.className = 'nt-note-card-body';
      const t = document.createElement('h3');
      t.className = 'nt-note-title';
      t.textContent = n.title || 'Untitled';
      const m = document.createElement('div');
      m.className = 'nt-note-meta';
      m.textContent = fmtDate(n.updated_at);
      body.appendChild(t);
      body.appendChild(m);
      card.appendChild(body);

      const del = document.createElement('button');
      del.type = 'button';
      del.className = 'nt-icon-btn nt-note-card-delete';
      del.title = 'Delete note';
      del.setAttribute('aria-label', 'Delete note');
      del.insertAdjacentHTML('beforeend', ICON_TRASH);
      del.addEventListener('click', (e) => { e.stopPropagation(); deleteNoteById(n.id, n.title); });
      card.appendChild(del);

      card.addEventListener('click', () => openNote(n.id));
      card.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openNote(n.id); }
      });
      noteListEl.appendChild(card);
    }
  }

  /* ---------- data ------------------------------------------------------- */

  async function loadFolders() {
    const { folders } = await api.listFolders();
    state.folders = folders;
    renderFolders();
  }

  async function loadNotes() {
    state.isSearching = false;
    const { notes } = await api.listNotes(state.selectedFolderId);
    state.notes = notes;
    notesHeading.textContent = state.selectedFolderId
      ? (state.folders.find((f) => f.id === state.selectedFolderId)?.name || 'Folder')
      : 'All notes';
    renderNotes();
  }

  async function selectFolder(folderId) {
    state.selectedFolderId = folderId;
    if (window.innerWidth <= 900) closeSidebar();
    renderFolders();
    await loadNotes();
  }

  /* ---------- editor ----------------------------------------------------- */

  function showEditor() {
    editorEmpty.classList.add('d-none');
    editorPane.classList.remove('d-none');
    shellEl.dataset.view = 'editor';
  }
  function hideEditor() {
    editorPane.classList.add('d-none');
    editorEmpty.classList.remove('d-none');
    shellEl.dataset.view = 'list';
  }
  function showEditMode() {
    contentInput.classList.remove('d-none');
    previewEl.classList.add('d-none');
    modeEditBtn.classList.add('active');
    modePreviewBtn.classList.remove('active');
  }
  function showPreviewMode() {
    previewEl.innerHTML = renderMarkdownClient(contentInput.value);
    contentInput.classList.add('d-none');
    previewEl.classList.remove('d-none');
    modeEditBtn.classList.remove('active');
    modePreviewBtn.classList.add('active');
  }

  async function openNote(noteId) {
    state.selectedNoteId = noteId;
    renderNotes();
    const { note } = await api.getNote(noteId);
    titleInput.value = note.title;
    contentInput.value = note.content_md;
    showEditor();
    showEditMode();
    setSaveStatus('Saved', 'saved');
  }

  function closeEditor() {
    state.selectedNoteId = null;
    hideEditor();
  }

  /* ---------- folder actions -------------------------------------------- */

  async function newFolder() {
    const name = (prompt('New folder name:') || '').trim();
    if (!name) return;
    try {
      await api.createFolder(name);
      await loadFolders();
    } catch (err) {
      alert(err.message === 'duplicate_name'
        ? 'A folder with that name already exists.'
        : 'Could not create folder.');
    }
  }

  async function renameFolder(folder) {
    const name = (prompt('Rename folder:', folder.name) || '').trim();
    if (!name || name === folder.name) return;
    try {
      await api.renameFolder(folder.id, name);
      await loadFolders();
    } catch (err) {
      alert(err.message === 'duplicate_name'
        ? 'A folder with that name already exists.'
        : 'Could not rename folder.');
    }
  }

  async function deleteFolder(folder) {
    if (!confirm(`Delete folder "${folder.name}" and all its notes?`)) return;
    await api.deleteFolder(folder.id);
    if (state.selectedFolderId === folder.id) state.selectedFolderId = null;
    closeEditor();
    await loadFolders();
    await loadNotes();
  }

  /* ---------- note actions ---------------------------------------------- */

  async function newNote() {
    const { note } = await api.createNote({
      title: 'Untitled',
      content_md: '',
      folder_id: state.selectedFolderId,
    });
    await loadNotes();
    await openNote(note.id);
    titleInput.focus();
    titleInput.select();
  }

  async function deleteNoteById(noteId, noteTitle) {
    const label = (noteTitle && noteTitle.trim()) || 'Untitled';
    if (!confirm(`Delete note "${label}"? This cannot be undone.`)) return;
    try {
      await api.deleteNote(noteId);
    } catch (err) {
      alert('Could not delete note.');
      return;
    }
    if (state.selectedNoteId === noteId) closeEditor();
    await loadNotes();
  }

  async function deleteCurrentNote() {
    if (!state.selectedNoteId) return;
    const current = state.notes.find((n) => n.id === state.selectedNoteId);
    await deleteNoteById(state.selectedNoteId, current ? current.title : '');
  }

  function scheduleSave() {
    if (!state.selectedNoteId) return;
    setSaveStatus('Saving...');
    if (state.saveTimer) clearTimeout(state.saveTimer);
    state.saveTimer = setTimeout(saveNow, 600);
  }

  async function saveNow() {
    if (!state.selectedNoteId) return;
    try {
      await api.updateNote(state.selectedNoteId, {
        title: titleInput.value,
        content_md: contentInput.value,
      });
      setSaveStatus('Saved', 'saved');
      const idx = state.notes.findIndex((n) => n.id === state.selectedNoteId);
      if (idx >= 0) {
        state.notes[idx].title = titleInput.value || 'Untitled';
        state.notes[idx].updated_at = new Date().toISOString();
        renderNotes();
      }
    } catch (err) {
      setSaveStatus('Save failed', 'error');
    }
  }

  /* ---------- search ---------------------------------------------------- */

  let searchDebounce = null;
  async function onSearchInput() {
    const q = searchInput.value.trim();
    if (searchDebounce) clearTimeout(searchDebounce);
    if (!q) {
      await loadNotes();
      renderFolders();
      return;
    }
    searchDebounce = setTimeout(async () => {
      try {
        const { results } = await api.search(q);
        state.isSearching = true;
        state.notes = results;
        notesHeading.textContent = 'Search results';
        renderFolders();
        renderNotes();
      } catch (err) {
        setSaveStatus('Search failed', 'error');
      }
    }, 220);
  }

  /* ---------- wiring ---------------------------------------------------- */

  newFolderBtn.addEventListener('click', newFolder);
  newNoteBtn.addEventListener('click', newNote);
  deleteBtn.addEventListener('click', deleteCurrentNote);
  titleInput.addEventListener('input', scheduleSave);
  contentInput.addEventListener('input', scheduleSave);
  titleInput.addEventListener('blur', saveNow);
  contentInput.addEventListener('blur', saveNow);
  modeEditBtn.addEventListener('click', showEditMode);
  modePreviewBtn.addEventListener('click', showPreviewMode);
  if (searchInput) searchInput.addEventListener('input', onSearchInput);
  if (backBtn) backBtn.addEventListener('click', () => { shellEl.dataset.view = 'list'; });

  (async function init() {
    try {
      await loadFolders();
      await loadNotes();
    } catch (err) {
      console.error('Init failed:', err);
    }
  })();
})();
