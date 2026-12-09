(() => {
  const WIDTH = 450;
  const HEIGHT = 460;
  const MAX_PHOTO_BYTES = 24 * 1024 * 1024;
  const MAX_RESULT_BYTES = 2 * 1024 * 1024;
  const loopback = location.protocol === 'http:' && ['127.0.0.1', 'localhost'].includes(location.hostname);
  const availability = loopback
    ? fetch('./api/health', { signal: AbortSignal.timeout(3000) })
      .then((response) => response.ok ? response.json() : null)
      .then((result) => result?.service === 'mochi-tree-portrait')
      .catch(() => false)
    : Promise.resolve(false);
  const COPY = {
    zh: {
      title: '用照片做挂件', tip: '选一张单人照片。保留脸和发型，按服装色系给 Q 版身体上色。',
      select: '选择照片', import: '导入处理结果', apply: '挂到树上', reset: '换回原角色', close: '关闭',
      busy: '正在本机抠取头部、提取服装配色…', ready: '预览完成，可以挂到树上。',
      partial: '照片里可见服装较少，已套用默认配色。', current: '这是目前树上的角色。',
      size: '请选择小于 24 MB 的照片。', format: '无法读取这张照片，请换成 JPG、PNG 或 WebP。',
      face: '没有识别到清晰的脸，请换一张光线充足的单人照。',
      model: '首次运行需要下载人像模型。请检查网络并重试。',
      server: '此预览可导入本机生成的 .portrait.json。需要处理原照片时，请启动本机服务。',
      invalidResult: '无法读取这个结果。请选择本项目生成的 .portrait.json 文件。',
      error: '本机处理失败，请重新选择照片。'
    },
    en: {
      title: 'Make a photo ornament', tip: 'Choose a solo portrait. The face and hair are preserved, and the outfit colors are applied to a cartoon body.',
      select: 'Choose photo', import: 'Import processed result', apply: 'Hang on tree', reset: 'Restore original', close: 'Close',
      busy: 'Extracting the head and outfit colors on this computer…', ready: 'Preview ready to hang.',
      partial: 'Too little clothing was visible, so the default palette was used.', current: 'This ornament is already on the tree.',
      size: 'Choose a photo smaller than 24 MB.', format: 'This photo could not be opened. Try JPG, PNG, or WebP.',
      face: 'No clear face was found. Try a well-lit photo of one person.',
      model: 'The first run needs to download the model. Check your connection and retry.',
      server: 'Import a locally prepared .portrait.json here. Start the local service to process photos.',
      invalidResult: 'Choose a valid .portrait.json file created by this project.',
      error: 'Local processing failed. Choose the photo again.'
    }
  };

  async function readResult(result) {
    if (result?.version !== 1 || !Number.isFinite(result.headFraction) || result.headFraction < 0.35 || result.headFraction > 0.7
      || typeof result.image !== 'string' || result.image.length > MAX_RESULT_BYTES || !/^[A-Za-z0-9+/]+=*$/.test(result.image)) {
      throw new Error('invalidResult');
    }
    const image = new Image();
    image.src = `data:image/png;base64,${result.image}`;
    await image.decode().catch(() => { throw new Error('invalidResult'); });
    if (image.naturalWidth !== WIDTH || image.naturalHeight !== HEIGHT) throw new Error('invalidResult');
    return { image, headFraction: result.headFraction, hasOutfit: result.hasOutfit };
  }

  async function processPhoto(file) {
    if (!loopback) throw new Error('server');
    if (file.size > MAX_PHOTO_BYTES) throw new Error('size');
    const response = await fetch('./api/portrait', {
      method: 'POST',
      headers: { 'Content-Type': 'application/octet-stream' },
      body: file
    }).catch(() => { throw new Error('server'); });
    const result = await response.json().catch(() => { throw new Error('server'); });
    if (!response.ok) throw new Error(result.error || 'error');
    return readResult(result);
  }

  async function importResult(file) {
    if (file.size > MAX_RESULT_BYTES) throw new Error('invalidResult');
    const result = JSON.parse(await file.text());
    return readResult(result);
  }

  window.bindPortraitDialog = (dialog, applyPortrait) => {
    const photo = dialog.querySelector('[data-portrait-photo]');
    const asset = dialog.querySelector('[data-portrait-asset]');
    const preview = dialog.querySelector('canvas');
    const status = dialog.querySelector('[role="status"]');
    const close = dialog.querySelector('[data-portrait-close]');
    const choose = dialog.querySelector('[data-portrait-select]');
    const importButton = dialog.querySelector('[data-portrait-import]');
    const apply = dialog.querySelector('[data-portrait-apply]');
    const reset = dialog.querySelector('[data-portrait-reset]');
    let copy = COPY.zh;
    let active = null;
    let candidate = null;
    let job = 0;
    let hasLocalService = null;
    availability.then((available) => {
      hasLocalService = available;
      choose.hidden = !available;
      if (!available && dialog.open && !active && !candidate && !importButton.disabled) {
        status.textContent = copy.server;
      }
    });

    function showPreview(portrait) {
      const ctx = preview.getContext('2d');
      ctx.clearRect(0, 0, WIDTH, HEIGHT);
      preview.hidden = !portrait;
      if (portrait) ctx.drawImage(portrait.image, 0, 0);
    }

    function setBusy(busy) {
      choose.disabled = busy;
      importButton.disabled = busy;
    }

    async function loadFile(input, prepare) {
      const file = input.files[0];
      if (!file) return;
      const number = ++job;
      candidate = null;
      apply.disabled = true;
      setBusy(true);
      status.textContent = input === photo ? copy.busy : '';
      try {
        const portrait = await prepare(file);
        if (number !== job || !dialog.open) return;
        candidate = portrait;
        showPreview(portrait);
        apply.disabled = false;
        status.textContent = portrait.hasOutfit ? copy.ready : copy.partial;
      } catch (error) {
        if (number === job && dialog.open) {
          status.textContent = copy[error.message] || (input === asset ? copy.invalidResult : copy.error);
        }
      } finally {
        if (number === job) {
          setBusy(false);
          input.value = '';
        }
      }
    }

    choose.addEventListener('click', () => photo.click());
    importButton.addEventListener('click', () => asset.click());
    close.addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      job++;
      candidate = null;
      photo.value = '';
      asset.value = '';
      showPreview(null);
    });
    photo.addEventListener('change', () => loadFile(photo, processPhoto));
    asset.addEventListener('change', () => loadFile(asset, importResult));
    apply.addEventListener('click', () => {
      if (!candidate) return;
      applyPortrait(candidate);
      active = candidate;
      dialog.close();
    });
    reset.addEventListener('click', () => {
      applyPortrait(null);
      active = null;
      dialog.close();
    });

    return (language) => {
      if (dialog.open) return;
      copy = COPY[language] || COPY.zh;
      for (const label of dialog.querySelectorAll('[data-portrait-copy]')) {
        label.textContent = copy[label.dataset.portraitCopy];
      }
      close.setAttribute('aria-label', copy.close);
      setBusy(false);
      choose.hidden = hasLocalService !== true;
      apply.disabled = true;
      reset.hidden = !active;
      showPreview(active);
      status.textContent = active ? copy.current : (hasLocalService === false ? copy.server : '');
      dialog.showModal();
    };
  };
})();
