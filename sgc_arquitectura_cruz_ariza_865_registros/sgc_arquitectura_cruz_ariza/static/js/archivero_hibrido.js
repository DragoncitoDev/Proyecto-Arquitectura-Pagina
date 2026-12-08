(function () {
  'use strict';

  const UI_MODE_KEY = 'sgc_ui_mode';
  const GAV_COLORS = ['#C2185B', '#E0A400', '#0B5D4B', '#54246B', '#171717'];
  const FOLDER_COLORS = {
    navy: '#54246B',
    slate: '#171717',
    amber: '#E0A400',
    emerald: '#0B5D4B'
  };

  let defaultAppGav = null;
  let defaultTopbarSubtitle = '';
  let defaultTopbarCrumbs = '';
  let toastTimeout = null;
  let searchDebounce = null;

  function escapeHTML(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function refreshIcons() {
    if (window.lucide) {
      window.lucide.createIcons();
    }
  }

  function showToast(msg) {
    const box = document.getElementById('toast-box');
    const text = document.getElementById('toast-text');
    if (!box || !text) return;
    text.textContent = msg;
    box.classList.remove('hidden');
    clearTimeout(toastTimeout);
    toastTimeout = setTimeout(() => box.classList.add('hidden'), 3400);
  }

  function getUiMode() {
    return document.documentElement.dataset.uiMode === 'archivero' ? 'archivero' : 'actual';
  }

  function setGavetaAttr(idx) {
    const shell = document.getElementById('app-screen');
    if (!shell) return;
    if (idx === null || idx === undefined || idx === '') {
      shell.removeAttribute('data-gav');
    } else {
      shell.dataset.gav = String(idx);
    }
  }

  function setHeaderText(path, detail) {
    const sub = document.getElementById('topbar-subtitle-archivero');
    const crumbs = document.getElementById('header-crumbs');
    if (sub && path) sub.textContent = path;
    if (crumbs && detail) crumbs.textContent = detail;
  }

  window.setSgcUiMode = function (mode, silent) {
    const normalized = mode === 'archivero' ? 'archivero' : 'actual';
    document.documentElement.dataset.uiMode = normalized;
    try {
      localStorage.setItem(UI_MODE_KEY, normalized);
    } catch (e) {}

    if (normalized === 'actual') {
      setGavetaAttr(defaultAppGav);
      setHeaderText(defaultTopbarSubtitle, defaultTopbarCrumbs);
    } else {
      if (typeof window.__activateArchiveroView === 'function') {
        window.__activateArchiveroView();
      }
    }
    refreshIcons();
    if (!silent) {
      showToast(
        normalized === 'archivero'
          ? 'Vista Archivero 3D activada.'
          : 'Vista clásica del sistema activada.'
      );
    }
  };

  /* ---------- Arte arquitectónico SVG ---------- */
  function getArchitecturalArtwork(type) {
    const base = 'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="square" stroke-linejoin="miter"';
    if (type === 'tower') {
      return `<svg viewBox="0 0 180 110" role="img" aria-label="Torre" ${base}>
        <rect x="45" y="15" width="42" height="85"></rect>
        <rect x="87" y="32" width="48" height="68"></rect>
        <line x1="30" y1="100" x2="150" y2="100" stroke-width="2.2"></line>
        <line x1="55" y1="28" x2="77" y2="28"></line><line x1="55" y1="42" x2="77" y2="42"></line>
        <line x1="55" y1="56" x2="77" y2="56"></line><line x1="55" y1="70" x2="77" y2="70"></line>
        <line x1="97" y1="46" x2="125" y2="46"></line><line x1="97" y1="62" x2="125" y2="62"></line>
        <line x1="97" y1="78" x2="125" y2="78"></line>
      </svg>`;
    }
    if (type === 'building') {
      return `<svg viewBox="0 0 180 110" role="img" aria-label="Edificio" ${base}>
        <polygon points="25,42 90,16 155,42"></polygon>
        <rect x="35" y="42" width="110" height="56"></rect>
        <rect x="78" y="66" width="24" height="32"></rect>
        <rect x="48" y="56" width="18" height="20"></rect>
        <rect x="114" y="56" width="18" height="20"></rect>
      </svg>`;
    }
    if (type === 'blueprint') {
      return `<svg viewBox="0 0 180 110" role="img" aria-label="Plano" ${base}>
        <rect x="24" y="18" width="132" height="74"></rect>
        <line x1="85" y1="18" x2="85" y2="92"></line>
        <line x1="85" y1="55" x2="156" y2="55"></line>
        <path d="M 85 35 A 16 16 0 0 1 101 51" stroke-dasharray="3"></path>
        <circle cx="54" cy="55" r="14" stroke-dasharray="3"></circle>
      </svg>`;
    }
    if (type === 'doc') {
      return `<svg viewBox="0 0 180 110" role="img" aria-label="Documento" ${base}>
        <rect x="52" y="14" width="76" height="82" rx="1"></rect>
        <line x1="66" y1="34" x2="114" y2="34"></line>
        <line x1="66" y1="50" x2="114" y2="50"></line>
        <line x1="66" y1="66" x2="98" y2="66"></line>
        <circle cx="108" cy="76" r="8"></circle>
      </svg>`;
    }
    return `<svg viewBox="0 0 180 110" role="img" aria-label="Casa" ${base}>
      <rect x="28" y="48" width="78" height="48"></rect>
      <rect x="78" y="24" width="74" height="72"></rect>
      <line x1="18" y1="96" x2="162" y2="96" stroke-width="2.2"></line>
      <rect x="92" y="38" width="46" height="22"></rect>
      <rect x="42" y="62" width="24" height="34"></rect>
    </svg>`;
  }

  function getDocStyle(type) {
    if (type === 'cad') return { label: 'Plano CAD', ext: 'DWG', cls: 't-cad', icon: 'compass' };
    if (type === 'pdf') return { label: 'Documento PDF', ext: 'PDF', cls: 't-pdf', icon: 'file-text' };
    if (type === 'img') return { label: 'Foto o render', ext: 'IMG', cls: 't-img', icon: 'image' };
    return { label: 'Ficha / Registro', ext: 'DOC', cls: 't-doc', icon: 'file-spreadsheet' };
  }

  function buildFolderCoverHTML(folder) {
    const accent = FOLDER_COLORS[folder.theme] || FOLDER_COLORS.navy;
    const filesCount = Array.isArray(folder.files) ? folder.files.length : (folder.filesCount || 0);
    return `
      <span class="cover-spine" style="background:${accent}" aria-hidden="true"></span>
      <span class="cover-head">
        <span>${escapeHTML(folder.code)}</span>
        <span class="cover-status">${escapeHTML(folder.status || 'Activo')}</span>
      </span>
      <span class="cover-art" style="color:${accent}" aria-hidden="true">
        ${getArchitecturalArtwork(folder.artType)}
      </span>
      <span class="cover-body">
        <span class="cover-title">${escapeHTML(folder.title)}</span>
        <span class="cover-client">${escapeHTML(folder.client || 'Despacho de Arquitectura')}</span>
      </span>
      <span class="cover-foot">
        <span>${filesCount} ${filesCount === 1 ? 'archivo' : 'archivos'}</span>
        <span class="cover-open">Abrir <i data-lucide="arrow-right" class="icon-sm"></i></span>
      </span>
    `;
  }

  function countLabel(folders, files) {
    return `${folders} ${folders === 1 ? 'expediente' : 'expedientes'} · ${files} ${files === 1 ? 'archivo' : 'archivos'}`;
  }

  /* ---------- Motor reutilizable de CoverFlow 3D ---------- */
  function createCoverFlowController(opts) {
    const track = document.getElementById(opts.trackId);
    const stage = document.getElementById(opts.stageId);
    const prevBtn = document.getElementById(opts.prevBtnId);
    const nextBtn = document.getElementById(opts.nextBtnId);
    const titleEl = document.getElementById(opts.selectedTitleId);
    const metaEl = document.getElementById(opts.selectedMetaId);
    const openBtn = document.getElementById(opts.openBtnId);

    let folders = [];
    let activeIdx = 0;
    let renderedCards = [];

    function updatePositions() {
      if (!folders.length) return;
      if (activeIdx >= folders.length) activeIdx = folders.length - 1;
      if (activeIdx < 0) activeIdx = 0;

      const step = window.innerWidth < 700 ? 178 : 238;

      renderedCards.forEach((card, idx) => {
        const folder = folders[idx];
        const offset = idx - activeIdx;
        const absOffset = Math.abs(offset);
        const isCenter = offset === 0;

        let translateX = offset * step;
        if (offset < 0) translateX -= 26;
        if (offset > 0) translateX += 26;

        const scale = isCenter ? 1.03 : Math.max(0.78, 0.9 - absOffset * 0.055);
        const rotateY = offset === 0 ? 0 : (offset < 0 ? 18 : -18);
        const zIndex = 25 - absOffset;
        const opacity = absOffset > 3 ? 0 : (isCenter ? 1 : Math.max(0.5, 0.9 - absOffset * 0.13));

        card.className = `coverflow-card${isCenter ? ' is-center' : ''}`;
        card.style.transform = `translate(-50%, -50%) translateX(${translateX}px) scale(${scale}) rotateY(${rotateY}deg)`;
        card.style.zIndex = String(zIndex);
        card.style.opacity = String(opacity);
        card.style.pointerEvents = opacity === 0 ? 'none' : 'auto';
        const filesCount = Array.isArray(folder.files) ? folder.files.length : 0;
        card.setAttribute(
          'aria-label',
          `${isCenter ? 'Abrir' : 'Ver'} carpeta ${folder.title}. ${folder.code}. ${filesCount} ${filesCount === 1 ? 'documento' : 'documentos'}.`
        );
        if (isCenter) card.setAttribute('aria-current', 'true');
        else card.removeAttribute('aria-current');
      });

      const current = folders[activeIdx];
      const filesCount = Array.isArray(current.files) ? current.files.length : 0;
      if (titleEl) titleEl.textContent = current.title;
      if (metaEl) {
        metaEl.textContent = `Carpeta ${activeIdx + 1} de ${folders.length} · ${filesCount} ${filesCount === 1 ? 'documento' : 'documentos'} · ${current.code}`;
      }
      if (prevBtn) {
        prevBtn.disabled = activeIdx === 0;
        prevBtn.style.display = '';
      }
      if (nextBtn) {
        nextBtn.disabled = activeIdx === folders.length - 1;
        nextBtn.style.display = '';
      }
      if (openBtn) openBtn.disabled = false;
    }

    function setFolders(newFolders, initialIdx) {
      folders = Array.isArray(newFolders) ? newFolders : [];
      activeIdx = typeof initialIdx === 'number' ? initialIdx : 0;
      if (!track) return;
      track.innerHTML = '';
      renderedCards = [];

      if (!folders.length) {
        track.innerHTML = `
          <div class="carousel-empty">
            <h3>Esta gaveta aún no tiene carpetas</h3>
            <p>${escapeHTML(opts.emptyText || 'No hay registros que coincidan con esta sección.')}</p>
          </div>
        `;
        if (titleEl) titleEl.textContent = 'Sin carpetas';
        if (metaEl) metaEl.textContent = '0 expedientes';
        if (prevBtn) { prevBtn.disabled = true; prevBtn.style.display = 'none'; }
        if (nextBtn) { nextBtn.disabled = true; nextBtn.style.display = 'none'; }
        if (openBtn) openBtn.disabled = true;
        refreshIcons();
        return;
      }

      folders.forEach((folder, idx) => {
        const card = document.createElement('button');
        card.type = 'button';
        card.className = 'coverflow-card';
        card.innerHTML = `<span class="cover">${buildFolderCoverHTML(folder)}</span>`;
        card.onclick = () => {
          if (idx === activeIdx) {
            if (typeof opts.onOpen === 'function') opts.onOpen(folder, idx);
          } else {
            activeIdx = idx;
            updatePositions();
          }
        };
        track.appendChild(card);
        renderedCards.push(card);
      });

      updatePositions();
      refreshIcons();
    }

    function move(step) {
      if (!folders.length) return;
      const next = activeIdx + step;
      if (next >= 0 && next < folders.length) {
        activeIdx = next;
        updatePositions();
      }
    }

    function getCurrent() {
      return folders[activeIdx] || null;
    }

    if (prevBtn) prevBtn.onclick = () => move(-1);
    if (nextBtn) nextBtn.onclick = () => move(1);
    if (openBtn) {
      openBtn.onclick = () => {
        const current = getCurrent();
        if (current && typeof opts.onOpen === 'function') {
          opts.onOpen(current, activeIdx);
        }
      };
    }

    if (stage) {
      let touchStartX = 0;
      stage.addEventListener('touchstart', e => {
        touchStartX = e.changedTouches[0].screenX;
      }, { passive: true });
      stage.addEventListener('touchend', e => {
        const diff = e.changedTouches[0].screenX - touchStartX;
        if (Math.abs(diff) > 40) move(diff < 0 ? 1 : -1);
      }, { passive: true });

      let wheelLock = false;
      stage.addEventListener('wheel', e => {
        if (wheelLock || getUiMode() !== 'archivero') return;
        const delta = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
        if (Math.abs(delta) > 15) {
          wheelLock = true;
          move(delta > 0 ? 1 : -1);
          setTimeout(() => { wheelLock = false; }, 220);
        }
      }, { passive: true });
    }

    return {
      setFolders,
      move,
      updatePositions,
      getCurrent,
      getActiveIdx: () => activeIdx
    };
  }

  /* ---------- Modal de Vista Previa ---------- */
  function openPreviewModal(file, meta) {
    const modal = document.getElementById('preview-modal');
    if (!modal || !file) return;

    const accent = document.getElementById('preview-accent');
    if (accent) accent.style.background = GAV_COLORS[(meta.gavIdx || 0)] || '#171717';

    const style = getDocStyle(file.type);
    document.getElementById('preview-path').textContent = meta.path || 'Archivero Central';
    document.getElementById('preview-title').textContent = file.name;
    document.getElementById('preview-type').textContent = file.typeLabel || style.label;
    document.getElementById('preview-author').textContent = file.author || 'Despacho';
    document.getElementById('preview-date').textContent = file.date || '—';
    document.getElementById('preview-notes').textContent = file.notes || 'Sin observaciones.';

    const body = document.getElementById('preview-body');
    if (file.type === 'cad') {
      body.innerHTML = `
        <div class="cad-sheet">
          <div class="cad-head">
            <span>Plano arquitectónico · formato técnico</span>
            <span>${escapeHTML(meta.code || 'EXP')}</span>
          </div>
          <svg viewBox="0 0 380 150" role="img" aria-label="Vista esquemática del plano">
            <rect x="14" y="14" width="352" height="122" fill="none" stroke="currentColor" stroke-width="2"></rect>
            <line x1="140" y1="14" x2="140" y2="136" stroke="currentColor" stroke-width="1.4"></line>
            <line x1="255" y1="14" x2="255" y2="88" stroke="currentColor" stroke-width="1.4"></line>
            <line x1="140" y1="88" x2="366" y2="88" stroke="currentColor" stroke-width="1.4"></line>
            <text x="52" y="80" fill="currentColor" stroke="none" font-size="11" font-family="monospace">ESTANCIA</text>
            <text x="170" y="56" fill="currentColor" stroke="none" font-size="11" font-family="monospace">COMEDOR</text>
            <text x="282" y="56" fill="currentColor" stroke="none" font-size="11" font-family="monospace">COCINA</text>
            <line x1="14" y1="108" x2="140" y2="108" stroke="currentColor" stroke-width="0.8" stroke-dasharray="4 4"></line>
          </svg>
          <div class="cad-foot">
            <span>${escapeHTML(meta.folderTitle || '')}</span>
            <span>${escapeHTML(file.name)}</span>
          </div>
        </div>
      `;
    } else {
      body.innerHTML = `
        <div style="border:1px solid var(--ink);background:var(--paper);padding:18px;">
          <div class="mono" style="display:flex;justify-content:space-between;gap:12px;border-bottom:1px solid var(--ink);padding-bottom:8px;font-size:12px;letter-spacing:.04em;text-transform:uppercase;">
            <span>Despacho Arq. Cruz Ariza Simon</span>
            <span>${escapeHTML(meta.code || style.ext)}</span>
          </div>
          <p style="margin-top:14px;font-size:14px;"><strong>Carpeta / Obra:</strong> ${escapeHTML(meta.folderTitle || 'Expediente')}</p>
          <p style="margin-top:8px;font-size:14px;line-height:1.5;color:var(--muted);">${escapeHTML(file.notes || 'Registro digital del expediente.')}</p>
        </div>
      `;
    }

    const dlBtn = document.getElementById('preview-download-btn');
    if (dlBtn) {
      if (file.downloadUrl) {
        dlBtn.href = file.downloadUrl;
        dlBtn.classList.remove('hidden');
      } else {
        dlBtn.classList.add('hidden');
      }
    }

    const expBtn = document.getElementById('preview-expediente-btn');
    if (expBtn) {
      if (file.detailUrl) {
        expBtn.href = file.detailUrl;
        expBtn.classList.remove('hidden');
      } else {
        expBtn.classList.add('hidden');
      }
    }

    modal.classList.remove('hidden');
    refreshIcons();
    const closeBtn = document.getElementById('preview-close-btn');
    if (closeBtn) setTimeout(() => closeBtn.focus(), 60);
  }

  window.closePreviewModal = function () {
    const modal = document.getElementById('preview-modal');
    if (modal) modal.classList.add('hidden');
  };

  window.openSgcDocPreview = function (fileObj, meta) {
    openPreviewModal(fileObj, meta || {});
  };

  /* ---------- Buscador Global Modal ---------- */
  window.openSearchModal = function () {
    const modal = document.getElementById('search-modal');
    if (!modal) return;
    const accent = document.getElementById('search-accent');
    const activeGav = document.getElementById('app-screen')?.dataset?.gav;
    if (accent) {
      accent.style.background = activeGav ? (GAV_COLORS[Number(activeGav) - 1] || '#171717') : '#171717';
    }
    modal.classList.remove('hidden');
    const input = document.getElementById('search-modal-input');
    const resultsBox = document.getElementById('search-modal-results');
    if (input) input.value = '';
    if (resultsBox) {
      resultsBox.innerHTML = '<p class="search-hint">Escriba para buscar proyectos, planos, trámites, clientes o lecciones aprendidas.</p>';
    }
    refreshIcons();
    if (input) setTimeout(() => input.focus(), 60);
  };

  window.closeSearchModal = function () {
    const modal = document.getElementById('search-modal');
    if (modal) modal.classList.add('hidden');
  };

  window.runGlobalSearch = function (q) {
    const box = document.getElementById('search-modal-results');
    if (!box) return;
    const term = (q || '').trim();
    if (!term) {
      box.innerHTML = '<p class="search-hint">Escriba para buscar proyectos, planos, trámites, clientes o lecciones aprendidas.</p>';
      return;
    }

    clearTimeout(searchDebounce);
    searchDebounce = setTimeout(function () {
      const searchUrl = document.body.dataset.searchUrl || '/archivero/buscar/';
      fetch(`${searchUrl}?q=${encodeURIComponent(term)}`, {
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
      })
        .then(r => r.json())
        .then(data => {
          const results = Array.isArray(data.results) ? data.results : [];
          box.innerHTML = '';
          if (!results.length) {
            box.innerHTML = `<p class="search-hint">No se encontraron coincidencias para "<b>${escapeHTML(term)}</b>".</p>`;
            return;
          }
          results.forEach(hit => {
            const btn = document.createElement('a');
            btn.href = hit.url || '#';
            btn.className = 'search-hit';
            btn.style.textDecoration = 'none';
            btn.style.color = 'inherit';
            const iconName = hit.type === 'folder' ? 'folder' : (hit.type === 'user' ? 'user' : 'file-text');
            btn.innerHTML = `
              <span class="left">
                <span class="ic"><i data-lucide="${iconName}" class="icon-sm"></i></span>
                <span style="min-width:0;">
                  <b>${escapeHTML(hit.title)}</b>
                  <span>${escapeHTML(hit.sub || '')}</span>
                </span>
              </span>
              <span class="open">Abrir</span>
            `;
            box.appendChild(btn);
          });
          refreshIcons();
        })
        .catch(() => {
          box.innerHTML = '<p class="search-hint">Error al consultar el archivero.</p>';
        });
    }, 180);
  };

  /* ---------- Inicialización Dashboard Archivero 3D (5 Gavetas) ---------- */
  function initDashboardArchivero() {
    const dataEl = document.getElementById('archivero-drawers-data');
    if (!dataEl) return;

    let drawers = [];
    try {
      drawers = JSON.parse(dataEl.textContent || '[]');
    } catch (e) {
      return;
    }

    const state = {
      drawers,
      activeDrawerIdx: 0,
      activeFolderIdx: 0,
      currentView: 'cabinet'
    };

    const viewCabinet = document.getElementById('arch-view-cabinet');
    const viewCarousel = document.getElementById('arch-view-carousel');
    const viewFolder = document.getElementById('arch-view-folder');

    function switchSubView(target) {
      [viewCabinet, viewCarousel, viewFolder].forEach(v => v && v.classList.add('hidden'));
      if (target) {
        target.classList.remove('hidden');
        target.classList.remove('view-in');
        void target.offsetWidth;
        target.classList.add('view-in');
      }
      refreshIcons();
    }

    const coverflow = createCoverFlowController({
      trackId: 'coverflow-track',
      stageId: 'coverflow-stage',
      prevBtnId: 'carousel-prev-btn',
      nextBtnId: 'carousel-next-btn',
      selectedTitleId: 'carousel-selected-title',
      selectedMetaId: 'carousel-selected-meta',
      openBtnId: 'open-folder-btn',
      emptyText: 'No hay expedientes registrados en esta gaveta todavía.',
      onOpen: function (folder, idx) {
        state.activeFolderIdx = idx;
        openSelectedFolder();
      }
    });

    function showCabinetView() {
      state.currentView = 'cabinet';
      if (getUiMode() === 'archivero') {
        setGavetaAttr(null);
        setHeaderText('Archivero central / Vista general', 'Cinco gavetas · un solo archivo');
      }
      renderCabinet();
      switchSubView(viewCabinet);
    }

    function renderCabinet() {
      const list = document.getElementById('cabinet-drawers-list');
      if (!list) return;
      list.innerHTML = '';

      state.drawers.forEach((drawer, idx) => {
        const folderCount = drawer.folders.length;
        const fileCount = drawer.folders.reduce((sum, f) => sum + (f.files ? f.files.length : 0), 0);

        const btn = document.createElement('button');
        btn.type = 'button';
        btn.id = `arch-drawer-unit-${idx}`;
        btn.className = 'drawer-panel';
        btn.dataset.gav = String(idx + 1);
        btn.setAttribute('aria-label', `Abrir gaveta ${drawer.number}: ${drawer.title}. ${countLabel(folderCount, fileCount)}.`);
        btn.onclick = () => openDrawerWithAnimation(idx);

        btn.innerHTML = `
          <span class="d-top">
            <span>Gaveta ${escapeHTML(drawer.number)}</span>
            <span>${folderCount} exp. · ${fileCount} arch.</span>
          </span>
          <span class="d-bottom">
            <span class="d-title">${escapeHTML(drawer.title)}</span>
            <span class="d-sub">${escapeHTML(drawer.subtitle)}</span>
          </span>
          <span class="d-arrow" aria-hidden="true"><i data-lucide="arrow-up-right" class="icon"></i></span>
        `;
        list.appendChild(btn);
      });
      refreshIcons();
    }

    function openDrawerWithAnimation(drawerIdx) {
      const unit = document.getElementById(`arch-drawer-unit-${drawerIdx}`);
      const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (unit && !reduce && unit.animate) {
        unit.animate(
          [{ transform: 'translateY(0)' }, { transform: 'translateY(-6px)' }, { transform: 'translateY(0)' }],
          { duration: 220, easing: 'cubic-bezier(0.16, 1, 0.3, 1)' }
        );
      }
      state.activeDrawerIdx = drawerIdx;
      state.activeFolderIdx = 0;
      window.setTimeout(openCarouselView, reduce ? 0 : 150);
    }

    function openCarouselView() {
      const drawer = state.drawers[state.activeDrawerIdx];
      if (!drawer) return;
      state.currentView = 'carousel';

      if (getUiMode() === 'archivero') {
        setGavetaAttr(state.activeDrawerIdx + 1);
        const fileCount = drawer.folders.reduce((sum, f) => sum + (f.files ? f.files.length : 0), 0);
        setHeaderText(
          `Archivero / Gaveta ${drawer.number}: ${drawer.title}`,
          countLabel(drawer.folders.length, fileCount)
        );
        document.getElementById('carousel-drawer-badge').textContent = drawer.number;
        document.getElementById('carousel-drawer-title').textContent = drawer.title;
        document.getElementById('carousel-drawer-count').textContent = countLabel(drawer.folders.length, fileCount);
      }

      const createTopBtn = document.getElementById('carousel-new-folder-top');
      const createFootBtn = document.getElementById('carousel-new-folder-foot');
      [createTopBtn, createFootBtn].forEach(el => {
        if (!el) return;
        if (drawer.createUrl) {
          el.href = drawer.createUrl;
          el.classList.remove('hidden');
          const lbl = el.querySelector('.new-folder-label');
          if (lbl && drawer.createLabel) lbl.textContent = drawer.createLabel;
        } else {
          el.classList.add('hidden');
        }
      });

      switchSubView(viewCarousel);
      coverflow.setFolders(drawer.folders, state.activeFolderIdx);
    }

    function openSelectedFolder() {
      const drawer = state.drawers[state.activeDrawerIdx];
      const folder = drawer && drawer.folders[state.activeFolderIdx];
      if (!folder) return;
      state.currentView = 'folder';

      const files = folder.files || [];
      setHeaderText(
        `Archivero / Gaveta ${drawer.number} / ${folder.title}`,
        `${folder.code} · ${files.length} ${files.length === 1 ? 'documento' : 'documentos'}`
      );
      document.getElementById('inside-folder-drawer').textContent = `Gaveta ${drawer.number} · ${drawer.title}`;
      document.getElementById('inside-folder-code').textContent = folder.code;
      document.getElementById('inside-folder-status').textContent = folder.status || 'Activo';
      document.getElementById('inside-folder-title').textContent = folder.title;
      document.getElementById('inside-folder-desc').textContent = folder.description || '';
      document.getElementById('inside-folder-count').textContent = String(files.length);

      const fullExpBtn = document.getElementById('inside-open-full-btn');
      if (fullExpBtn) {
        if (folder.detailUrl) {
          fullExpBtn.href = folder.detailUrl;
          fullExpBtn.classList.remove('hidden');
        } else {
          fullExpBtn.classList.add('hidden');
        }
      }

      const uploadBtn = document.getElementById('inside-upload-btn');
      if (uploadBtn) {
        if (folder.uploadUrl) {
          uploadBtn.href = folder.uploadUrl;
          uploadBtn.classList.remove('hidden');
        } else {
          uploadBtn.classList.add('hidden');
        }
      }

      renderFolderFilesGrid(folder, drawer);
      switchSubView(viewFolder);
    }

    function renderFolderFilesGrid(folder, drawer) {
      const grid = document.getElementById('inside-files-grid');
      if (!grid) return;
      grid.innerHTML = '';
      const files = folder.files || [];

      if (!files.length) {
        grid.innerHTML = `
          <div class="empty-state">
            <i data-lucide="folder-open" class="icon"></i>
            <h3>Esta carpeta aún no tiene archivos</h3>
            <p>Abra el expediente completo para subir planos, licencias o fotografías a Supabase Storage.</p>
            ${folder.detailUrl ? `<a href="${escapeHTML(folder.detailUrl)}" class="btn btn-primary"><i data-lucide="folder-open" class="icon-sm"></i><span>Abrir expediente completo</span></a>` : ''}
          </div>
        `;
        refreshIcons();
        return;
      }

      files.forEach(file => {
        const style = getDocStyle(file.type);
        const card = document.createElement('button');
        card.type = 'button';
        card.className = 'doc-card';
        card.setAttribute('aria-label', `Ver ${file.name}. ${file.typeLabel || style.label}. ${file.date}.`);
        card.onclick = () => openPreviewModal(file, {
          gavIdx: state.activeDrawerIdx,
          path: `Gaveta ${drawer.number}: ${drawer.title} / ${folder.title}`,
          code: folder.code,
          folderTitle: folder.title
        });
        card.innerHTML = `
          <span class="doc-top">
            <span class="doc-type ${style.cls}">
              <i data-lucide="${style.icon}" class="icon-sm"></i>
              ${style.ext}
            </span>
            <span class="doc-code">${escapeHTML(file.typeLabel || style.label)}</span>
          </span>
          <span class="doc-name">${escapeHTML(file.name)}</span>
          <span class="doc-notes">${escapeHTML(file.notes || 'Sin observaciones.')}</span>
          <span class="doc-foot">
            <span>${escapeHTML(file.author || '')} · ${escapeHTML(file.date || '')}</span>
            <span class="view">Ver <i data-lucide="arrow-up-right" class="icon-sm"></i></span>
          </span>
        `;
        grid.appendChild(card);
      });
      refreshIcons();
    }

    window.__archiveroShowCabinet = showCabinetView;
    window.__archiveroBackToCarousel = openCarouselView;

    window.__activateArchiveroView = function () {
      if (state.currentView === 'carousel') {
        openCarouselView();
      } else if (state.currentView === 'folder') {
        openSelectedFolder();
      } else {
        showCabinetView();
      }
    };

    window.__archiveroResize = function () {
      if (state.currentView === 'carousel') coverflow.updatePositions();
    };

    window.__archiveroKeyNav = function (e) {
      if (state.currentView === 'carousel') {
        if (e.key === 'ArrowLeft') { e.preventDefault(); coverflow.move(-1); state.activeFolderIdx = coverflow.getActiveIdx(); }
        else if (e.key === 'ArrowRight') { e.preventDefault(); coverflow.move(1); state.activeFolderIdx = coverflow.getActiveIdx(); }
        else if (e.key === 'Enter') {
          const cur = coverflow.getCurrent();
          if (cur) { e.preventDefault(); state.activeFolderIdx = coverflow.getActiveIdx(); openSelectedFolder(); }
        }
        else if (e.key === 'Escape') { e.preventDefault(); showCabinetView(); }
      } else if (state.currentView === 'folder' && e.key === 'Escape') {
        e.preventDefault();
        openCarouselView();
      }
    };

    renderCabinet();
    if (getUiMode() === 'archivero') {
      showCabinetView();
    }
  }

  /* ---------- Inicialización Lista de Proyectos CoverFlow 3D ---------- */
  function initProyectoListCarousel() {
    const dataEl = document.getElementById('archivero-proyectos-data');
    if (!dataEl) return;

    let folders = [];
    try {
      folders = JSON.parse(dataEl.textContent || '[]');
    } catch (e) {
      return;
    }

    const coverflow = createCoverFlowController({
      trackId: 'pry-coverflow-track',
      stageId: 'pry-coverflow-stage',
      prevBtnId: 'pry-prev-btn',
      nextBtnId: 'pry-next-btn',
      selectedTitleId: 'pry-selected-title',
      selectedMetaId: 'pry-selected-meta',
      openBtnId: 'pry-open-btn',
      emptyText: 'No hay proyectos que coincidan con el filtro aplicado.',
      onOpen: function (folder) {
        if (folder && folder.detailUrl) {
          window.location.href = folder.detailUrl;
        }
      }
    });

    function renderListCarousel() {
      const totalFiles = folders.reduce((s, f) => s + (f.files ? f.files.length : 0), 0);
      setGavetaAttr(1);
      setHeaderText(
        'Archivero / Gaveta 01: PROYECTOS ACTIVOS',
        countLabel(folders.length, totalFiles)
      );
      const countEl = document.getElementById('pry-drawer-count');
      if (countEl) countEl.textContent = countLabel(folders.length, totalFiles);
      coverflow.setFolders(folders, 0);
    }

    window.__activateArchiveroView = renderListCarousel;
    window.__archiveroResize = function () {
      coverflow.updatePositions();
    };
    window.__archiveroKeyNav = function (e) {
      if (e.key === 'ArrowLeft') { e.preventDefault(); coverflow.move(-1); }
      else if (e.key === 'ArrowRight') { e.preventDefault(); coverflow.move(1); }
      else if (e.key === 'Enter') {
        const cur = coverflow.getCurrent();
        if (cur && cur.detailUrl) { e.preventDefault(); window.location.href = cur.detailUrl; }
      }
    };

    if (getUiMode() === 'archivero') {
      renderListCarousel();
    }
  }

  /* ---------- Eventos Globales ---------- */
  document.addEventListener('keydown', function (e) {
    const previewOpen = !document.getElementById('preview-modal')?.classList.contains('hidden');
    const searchOpen = !document.getElementById('search-modal')?.classList.contains('hidden');
    if (previewOpen || searchOpen) {
      if (e.key === 'Escape') {
        window.closePreviewModal();
        window.closeSearchModal();
      }
      return;
    }

    if (getUiMode() !== 'archivero') return;
    const tag = (e.target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select') return;

    if (e.key === '/') {
      e.preventDefault();
      window.openSearchModal();
      return;
    }
    if (typeof window.__archiveroKeyNav === 'function') {
      window.__archiveroKeyNav(e);
    }
  });

  let resizeTimer = null;
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      if (getUiMode() === 'archivero' && typeof window.__archiveroResize === 'function') {
        window.__archiveroResize();
      }
    }, 140);
  });

  document.addEventListener('DOMContentLoaded', function () {
    const appScreen = document.getElementById('app-screen');
    defaultAppGav = appScreen ? appScreen.getAttribute('data-gav') : null;
    defaultTopbarSubtitle = document.getElementById('topbar-subtitle-archivero')?.textContent || '';
    defaultTopbarCrumbs = document.getElementById('header-crumbs')?.textContent || '';

    const dateEl = document.getElementById('cabinet-date');
    if (dateEl) {
      const formatted = new Date().toLocaleDateString('es-MX', {
        day: '2-digit', month: 'short', year: 'numeric'
      });
      dateEl.textContent = formatted.replace(/(^|\s)([a-záéíóúñ])/g, (m, s, l) => s + l.toUpperCase());
    }

    initDashboardArchivero();
    initProyectoListCarousel();
    refreshIcons();
  });
})();
