/* WebView camera editor. No renderer is hidden behind this UI. */
(function () {
  'use strict';
  const Core = window.CameraCore;
  const $ = function (id) { return document.getElementById(id); };
  const film = $('film');
  const statusBox = $('status');
  const PARAM_DEFS = [
    { key: 'azimuth', label: 'Azimuth', hint: 'orbit around the hole', min: -180, max: 180, step: 0.1, digits: 1 },
    { key: 'elevation', label: 'Elevation', hint: '0 = disk plane, 89 = over', min: -89, max: 89, step: 0.01, digits: 2 },
    { key: 'distance', label: 'Distance', hint: 'camera distance in scene units', min: 20, max: 300, step: 0.01, digits: 2 },
    { key: 'field_of_view', label: 'Field of view', hint: 'horizontal lens angle', min: 2, max: 60, step: 0.01, digits: 2 },
    { key: 'roll', label: 'Roll', hint: 'degrees', min: -45, max: 45, step: 0.1, digits: 1 },
    { key: 'centerX', label: 'Frame centre X', hint: 'zip centre offset', min: -0.5, max: 0.5, step: 0.001, digits: 3 },
    { key: 'centerY', label: 'Frame centre Y', hint: 'zip centre offset', min: -0.5, max: 0.5, step: 0.001, digits: 3 }
  ];
  const VIEW_SHORTCUTS = [
    { name: 'Start view', camera: Core.defaultCamera() },
    { name: 'Edge-on', patch: { elevation: 1.5 } },
    { name: 'Over the top', patch: { elevation: 85 } },
    { name: 'Underneath', patch: { elevation: -85 } },
    { name: 'Fly near', patch: { distance: 60 } },
    { name: 'Far away', patch: { distance: 200 } }
  ];
  const EASE_PRESETS = [
    { name: 'Linear', bezier: [0, 0, 1, 1] },
    { name: 'Ease in', bezier: [0.42, 0, 1, 1] },
    { name: 'Ease out', bezier: [0, 0, 0.58, 1] },
    { name: 'In-out', bezier: [0.42, 0, 0.58, 1] },
    { name: 'Snap out', bezier: [0.19, 1, 0.22, 1] },
    { name: 'Overshoot', bezier: [0.34, 1.56, 0.64, 1] }
  ];

  let project = Core.defaultProject();
  let selectedSegment = 0;
  let currentTime = 0;
  let camera = Core.cameraAt(project, currentTime);
  let dragHandle = null;
  let holdFrame = true;
  let playbackStartedAt = 0;
  let playbackStartTime = 0;
  let playbackFrame = null;
  let lastPlaybackPreview = 0;

  function cloneCamera(value) { return Core.cloneCamera(value); }
  function status(message, kind) {
    statusBox.textContent = message;
    statusBox.className = 'status ' + (kind || '');
  }
  function updatePreviewMode() {
    const held = holdFrame && film.paused;
    $('previewMode').textContent = held ?
      '1 FRAME HELD · ROUGH SOURCE PREVIEW' : 'ZIP SOURCE + 2D GUIDE · NOT A 3D RENDER';
    $('holdFrame').classList.toggle('on', holdFrame);
    $('holdFrame').setAttribute('aria-pressed', String(holdFrame));
    $('play').textContent = film.paused ? 'Play video' : 'Pause';
  }
  function playbackNow() {
    return window.performance && window.performance.now ? window.performance.now() : Date.now();
  }
  function stopPlaybackClock() {
    if (playbackFrame !== null) {
      window.cancelAnimationFrame(playbackFrame);
      playbackFrame = null;
    }
  }
  function playbackTick(timestamp) {
    if (film.paused || holdFrame) {
      playbackFrame = null;
      return;
    }
    const now = Number.isFinite(timestamp) ? timestamp : playbackNow();
    const elapsed = (now - playbackStartedAt) / 1000;
    currentTime = (playbackStartTime + elapsed) % project.duration;
    // A lightweight rough preview does not need a full display-frame update.
    if (now - lastPlaybackPreview >= 66) {
      camera = Core.cameraAt(project, currentTime);
      updateTimeUI();
      syncCameraRows();
      applyPreview();
      lastPlaybackPreview = now;
    }
    playbackFrame = window.requestAnimationFrame(playbackTick);
  }
  function startPlaybackClock() {
    stopPlaybackClock();
    playbackStartedAt = playbackNow();
    playbackStartTime = currentTime;
    lastPlaybackPreview = 0;
    playbackFrame = window.requestAnimationFrame(playbackTick);
  }
  function paramValue(value, key) {
    return key === 'centerX' ? value.center[0] : key === 'centerY' ? value.center[1] : value[key];
  }
  function setParam(value, key, next) {
    if (key === 'centerX') value.center[0] = next;
    else if (key === 'centerY') value.center[1] = next;
    else value[key] = next;
  }
  function renumberSegments() {
    project.segments.forEach(function (segment, index) { segment.index = index; });
  }
  function cloneBezier(segment) { return { index: 0, bezier: segment ? segment.bezier.slice() : [0, 0, 1, 1] }; }

  function syncTimingControls() {
    $('duration').value = project.duration;
    $('fps').value = project.fps;
    ['seek', 'timelineSeek'].forEach(function (id) { $(id).max = project.duration; });
  }

  function drawTimingPresets() {
    $('durationPresets').innerHTML = [5, 15, 30, 60].map(function (value) {
      return '<button class="chip" data-duration="' + value + '">' + value + ' s</button>';
    }).join('');
    $('fpsPresets').innerHTML = [24, 30, 60].map(function (value) {
      return '<button class="chip" data-fps="' + value + '">' + value + ' fps</button>';
    }).join('');
  }

  function applyTiming() {
    const parsedDuration = parseFloat($('duration').value);
    const parsedFps = parseFloat($('fps').value);
    const nextDuration = Core.clamp(Number.isFinite(parsedDuration) ? parsedDuration : project.duration,
      Core.MIN_DURATION, Core.MAX_DURATION);
    const nextFps = Core.clamp(Math.round(Number.isFinite(parsedFps) ? parsedFps : project.fps), 1, Core.MAX_FPS);
    if (nextDuration === project.duration && nextFps === project.fps) {
      syncTimingControls();
      return;
    }
    const oldDuration = project.duration;
    const ratio = nextDuration / oldDuration;
    const last = project.keyframes.length - 1;
    project.keyframes.forEach(function (key, index) {
      key.t = index === 0 ? 0 : index === last ? nextDuration : key.t * ratio;
    });
    project.duration = nextDuration;
    project.fps = nextFps;
    currentTime = Core.clamp((currentTime / oldDuration) * nextDuration, 0, nextDuration);
    holdFrame = true;
    try { film.pause(); } catch (error) { /* metadata may not be ready */ }
    syncTimingControls();
    drawTimeline();
    drawSegmentChips();
    drawGraph();
    seekTo(currentTime);
    updatePreviewMode();
    status('Clip set to ' + nextDuration + ' s at ' + nextFps + ' fps. Keyframe times were scaled; one frame is held.', 'ok');
  }

  function sourceDuration() {
    return Number.isFinite(film.duration) && film.duration > 0 ? film.duration : Core.SOURCE_DURATION;
  }

  function sourceTimeFor(time) {
    return Core.clamp((time / project.duration) * sourceDuration(), 0, sourceDuration());
  }

  function syncCameraRows() {
    PARAM_DEFS.forEach(function (def) {
      const row = document.querySelector('#cameraRows .slider[data-key="' + def.key + '"]');
      if (!row) return;
      const input = row.querySelector('input');
      const value = paramValue(camera, def.key);
      input.value = value;
      row.querySelector('output').textContent = Number(value).toFixed(def.digits);
    });
    const zipCamera = Core.cameraToZip(camera);
    $('cameraDerived').textContent = 'Zip camera: frame width ' + zipCamera.frame_width.toFixed(3) +
      ' · focal ' + zipCamera.focal_mm.toFixed(2) + ' mm · sensor 36 mm';
  }

  function buildCameraRows() {
    $('cameraRows').innerHTML = PARAM_DEFS.map(function (def) {
      return '<div class="slider" data-key="' + def.key + '"><div class="slider-top"><label>' + def.label +
        '<small>' + def.hint + '</small></label><output></output></div><input type="range" min="' + def.min +
        '" max="' + def.max + '" step="' + def.step + '"></div>';
    }).join('');
    document.querySelectorAll('#cameraRows .slider').forEach(function (row) {
      const def = PARAM_DEFS.find(function (item) { return item.key === row.dataset.key; });
      const input = row.querySelector('input');
      input.addEventListener('input', function () {
        const value = parseFloat(input.value);
        setParam(camera, def.key, value);
        row.querySelector('output').textContent = value.toFixed(def.digits);
        if ($('autoKey').checked) upsertKey(currentTime, camera);
        else {
          applyPreview();
          syncCameraDerivedOnly();
          status('Preview-only change. Enable Auto-key or press Add keyframe to save it.', '');
        }
      });
    });
  }

  function syncCameraDerivedOnly() {
    const zipCamera = Core.cameraToZip(camera);
    $('cameraDerived').textContent = 'Zip camera: frame width ' + zipCamera.frame_width.toFixed(3) +
      ' · focal ' + zipCamera.focal_mm.toFixed(2) + ' mm · sensor 36 mm';
  }

  function applyPreview() {
    if (!$('guideEnabled').checked) {
      film.style.transform = 'none';
      return;
    }
    // This is deliberately only a 2D framing guide. It is not represented as
    // an azimuth/elevation render; those values go to the original Blender camera.
    const start = Core.defaultCamera();
    const startZip = Core.cameraToZip(start);
    const zipCamera = Core.cameraToZip(camera);
    const zoom = Core.clamp(startZip.frame_width / Math.max(zipCamera.frame_width, 0.001), 0.35, 4);
    const dx = (camera.center[0] - start.center[0]) * film.clientWidth;
    const dy = -(camera.center[1] - start.center[1]) * film.clientHeight;
    const roll = camera.roll - start.roll;
    film.style.transform = 'translate(' + dx + 'px,' + dy + 'px) scale(' + zoom + ') rotate(' + roll + 'deg)';
  }

  function holdCurrentFrame() {
    holdFrame = true;
    try { film.pause(); } catch (error) { /* the metadata may not be ready */ }
    seekTo(currentTime);
    updatePreviewMode();
    status('One frame held at ' + currentTime.toFixed(2) + ' s. Adjust settings; the still will stay visible.', 'ok');
  }

  function drawViewShortcuts() {
    $('viewPresets').innerHTML = VIEW_SHORTCUTS.map(function (item, index) {
      return '<button class="chip" data-i="' + index + '">' + item.name + '</button>';
    }).join('');
  }

  function applyViewShortcut(index) {
    const item = VIEW_SHORTCUTS[index];
    camera = item.camera ? cloneCamera(item.camera) : cloneCamera(camera);
    if (item.patch) Object.keys(item.patch).forEach(function (key) { camera[key] = item.patch[key]; });
    if ($('autoKey').checked) upsertKey(currentTime, camera);
    else { syncCameraRows(); applyPreview(); }
  }

  function drawTimeline() {
    $('keyLayer').innerHTML = project.keyframes.map(function (key, index) {
      return '<span class="key" data-i="' + index + '" style="left:' + (key.t / project.duration * 100) +
        '%" title="' + key.t.toFixed(2) + 's — shift-click to delete"></span>';
    }).join('');
    document.querySelectorAll('#keyLayer .key').forEach(function (element) {
      element.addEventListener('pointerdown', function (event) {
        event.stopPropagation();
        const index = Number(element.dataset.i);
        if (event.shiftKey) deleteKey(index);
        else seekAndHold(project.keyframes[index].t);
      });
    });
    const count = project.keyframes.length;
    $('keyCount').textContent = count + ' camera keyframes · ' + project.segments.length + ' easing segments';
  }

  function upsertKey(time, value) {
    const t = Core.clamp(time, 0, project.duration);
    const snapshot = cloneCamera(value);
    const found = project.keyframes.find(function (key) { return Math.abs(key.t - t) < 0.025; });
    if (found) found.camera = snapshot;
    else {
      let index = project.keyframes.findIndex(function (key) { return key.t > t; });
      if (index === -1) index = project.keyframes.length;
      if (index === 0) project.segments.splice(0, 0, cloneBezier(project.segments[0]));
      else if (index === project.keyframes.length) project.segments.push(cloneBezier(project.segments[project.segments.length - 1]));
      else project.segments.splice(index, 0, cloneBezier(project.segments[index - 1]));
      project.keyframes.splice(index, 0, { t: t, camera: snapshot });
      selectedSegment = Core.clamp(index, 0, project.keyframes.length - 2);
    }
    renumberSegments();
    drawTimeline();
    drawSegmentChips();
    drawGraph();
    syncCameraRows();
    applyPreview();
    status('Camera keyframe updated.', 'ok');
  }

  function deleteKey(index) {
    if (project.keyframes.length <= 2) {
      status('Keep at least two keyframes for a camera move.', 'error');
      return;
    }
    project.keyframes.splice(index, 1);
    if (index === 0) project.segments.splice(0, 1);
    else if (index === project.keyframes.length) project.segments.splice(index - 1, 1);
    else project.segments.splice(index - 1, 2, cloneBezier(project.segments[index - 1]));
    renumberSegments();
    selectedSegment = Core.clamp(selectedSegment, 0, project.segments.length - 1);
    drawTimeline();
    drawSegmentChips();
    drawGraph();
    schedulePreview();
    status('Keyframe deleted.', 'ok');
  }

  function resetCamera() {
    project = Core.defaultProject({ duration: project.duration, fps: project.fps });
    selectedSegment = 0;
    currentTime = 0;
    holdFrame = true;
    camera = Core.cameraAt(project, currentTime);
    try { film.pause(); film.currentTime = 0; } catch (error) { /* metadata may not be ready */ }
    drawTimeline();
    drawSegmentChips();
    drawGraph();
    syncTimingControls();
    updateTimeUI();
    syncCameraRows();
    applyPreview();
    updatePreviewMode();
    status('Camera reset to the zip’s original push-in. One frame is held; clip timing is unchanged.', 'ok');
  }

  function seekTo(time) {
    currentTime = Core.clamp(time, 0, project.duration);
    try { film.currentTime = sourceTimeFor(currentTime); } catch (error) { /* metadata may not be ready */ }
    camera = Core.cameraAt(project, currentTime);
    updateTimeUI();
    syncCameraRows();
    applyPreview();
  }

  function seekAndHold(time) {
    holdFrame = true;
    try { film.pause(); } catch (error) { /* metadata may not be ready */ }
    seekTo(time);
    updatePreviewMode();
  }

  function updateTimeUI() {
    $('timecode').textContent = currentTime.toFixed(2) + ' / ' + project.duration.toFixed(2) + ' s';
    $('seek').max = project.duration;
    $('timelineSeek').max = project.duration;
    $('seek').value = currentTime;
    $('timelineSeek').value = currentTime;
  }

  function drawSegmentChips() {
    renumberSegments();
    const container = $('segmentChips');
    container.innerHTML = project.keyframes.slice(0, -1).map(function (key, index) {
      return '<button class="chip ' + (index === selectedSegment ? 'on' : '') + '" data-segment="' + index + '">' +
        (index + 1) + ' · ' + key.t.toFixed(2) + '–' + project.keyframes[index + 1].t.toFixed(2) + 's</button>';
    }).join('');
    container.querySelectorAll('button').forEach(function (button) {
      button.addEventListener('click', function () {
        selectedSegment = Number(button.dataset.segment);
        drawSegmentChips();
        drawGraph();
      });
    });
    const segment = project.segments[selectedSegment];
    const left = project.keyframes[selectedSegment];
    const right = project.keyframes[selectedSegment + 1];
    $('easeLabel').textContent = 'Segment ' + (selectedSegment + 1) + ' · ' + left.t.toFixed(2) + 's → ' +
      right.t.toFixed(2) + 's · ' + segment.bezier.map(function (value) { return value.toFixed(2); }).join('  ');
  }

  function drawEasePresets() {
    $('easePresets').innerHTML = EASE_PRESETS.map(function (item, index) {
      return '<button class="chip" data-i="' + index + '">' + item.name + '</button>';
    }).join('');
    document.querySelectorAll('#easePresets button').forEach(function (button) {
      button.addEventListener('click', function () {
        project.segments[selectedSegment].bezier = EASE_PRESETS[Number(button.dataset.i)].bezier.slice();
        drawSegmentChips();
        drawGraph();
        schedulePreview();
        status('Easing applied to this segment only.', 'ok');
      });
    });
  }

  const graph = $('easeGraph');
  const PAD = 24;
  const YMIN = -0.5;
  const YMAX = 1.5;
  function graphPoint(x, y, width, height) {
    return { x: PAD + x * (width - 2 * PAD), y: PAD + (YMAX - y) / (YMAX - YMIN) * (height - 2 * PAD) };
  }
  function drawGraph() {
    const rect = graph.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const width = Math.max(100, rect.width || 300);
    const height = Math.max(100, rect.height || 180);
    graph.width = Math.round(width * dpr);
    graph.height = Math.round(height * dpr);
    const context = graph.getContext('2d');
    context.setTransform(dpr, 0, 0, dpr, 0, 0);
    context.clearRect(0, 0, width, height);
    context.fillStyle = '#0d0d10';
    context.fillRect(0, 0, width, height);
    context.strokeStyle = '#28282f';
    context.lineWidth = 1;
    [0, 0.5, 1].forEach(function (value) {
      const a = graphPoint(0, value, width, height);
      const b = graphPoint(1, value, width, height);
      context.beginPath(); context.moveTo(a.x, a.y); context.lineTo(b.x, b.y); context.stroke();
    });
    const a = graphPoint(0, 0, width, height);
    const b = graphPoint(1, 1, width, height);
    context.setLineDash([4, 5]); context.strokeStyle = '#44444e';
    context.beginPath(); context.moveTo(a.x, a.y); context.lineTo(b.x, b.y); context.stroke(); context.setLineDash([]);
    const bezier = project.segments[selectedSegment].bezier;
    const easing = Core.cubicBezier.apply(null, bezier);
    context.strokeStyle = '#f5c000'; context.lineWidth = 2.5; context.beginPath();
    for (let i = 0; i <= 64; i += 1) {
      const u = i / 64;
      const point = graphPoint(u, easing(u), width, height);
      if (i) context.lineTo(point.x, point.y); else context.moveTo(point.x, point.y);
    }
    context.stroke();
    const p0 = graphPoint(0, 0, width, height);
    const p1 = graphPoint(1, 1, width, height);
    const h1 = graphPoint(bezier[0], bezier[1], width, height);
    const h2 = graphPoint(bezier[2], bezier[3], width, height);
    context.strokeStyle = '#9b7b20'; context.lineWidth = 1.5; context.beginPath();
    context.moveTo(p0.x, p0.y); context.lineTo(h1.x, h1.y); context.moveTo(p1.x, p1.y); context.lineTo(h2.x, h2.y); context.stroke();
    [[h1, dragHandle === 0], [h2, dragHandle === 1]].forEach(function (entry) {
      const point = entry[0];
      context.beginPath(); context.arc(point.x, point.y, entry[1] ? 8 : 6, 0, Math.PI * 2);
      context.fillStyle = entry[1] ? '#fff8ef' : '#f5c000'; context.fill();
      context.strokeStyle = '#17171b'; context.lineWidth = 2; context.stroke();
    });
  }
  function graphPosition(event) {
    const rect = graph.getBoundingClientRect();
    return { x: event.clientX - rect.left, y: event.clientY - rect.top, w: rect.width, h: rect.height };
  }
  graph.addEventListener('pointerdown', function (event) {
    const point = graphPosition(event);
    const bezier = project.segments[selectedSegment].bezier;
    const h1 = graphPoint(bezier[0], bezier[1], point.w, point.h);
    const h2 = graphPoint(bezier[2], bezier[3], point.w, point.h);
    const d1 = Math.hypot(point.x - h1.x, point.y - h1.y);
    const d2 = Math.hypot(point.x - h2.x, point.y - h2.y);
    if (Math.min(d1, d2) > 20) return;
    dragHandle = d1 <= d2 ? 0 : 1;
    graph.setPointerCapture(event.pointerId);
    event.preventDefault();
  });
  graph.addEventListener('pointermove', function (event) {
    if (dragHandle === null) return;
    const point = graphPosition(event);
    const u = Core.clamp((point.x - PAD) / (point.w - 2 * PAD), 0, 1);
    const v = Core.clamp(YMAX - (point.y - PAD) / (point.h - 2 * PAD) * (YMAX - YMIN), YMIN, YMAX);
    const bezier = project.segments[selectedSegment].bezier;
    if (dragHandle === 0) { bezier[0] = u; bezier[1] = v; }
    else { bezier[2] = u; bezier[3] = v; }
    drawSegmentChips(); drawGraph();
  });
  function endGraphDrag(event) {
    if (dragHandle === null) return;
    dragHandle = null;
    if (graph.hasPointerCapture(event.pointerId)) graph.releasePointerCapture(event.pointerId);
    drawGraph(); schedulePreview();
  }
  graph.addEventListener('pointerup', endGraphDrag);
  graph.addEventListener('pointercancel', endGraphDrag);

  function schedulePreview() {
    camera = Core.cameraAt(project, currentTime);
    syncCameraRows(); applyPreview();
  }
  function projectJson() {
    Core.validateProject(project);
    return JSON.stringify(project, null, 2);
  }
  function downloadProject() {
    try {
      const blob = new Blob([projectJson()], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url; anchor.download = 'camera-project.json';
      document.body.appendChild(anchor); anchor.click(); anchor.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
      status('Camera JSON downloaded. Upload it with the Colab package.', 'ok');
    } catch (error) { status(error.message, 'error'); }
  }
  function exportProject() {
    try {
      const json = projectJson();
      if (window.RustBridge && typeof window.RustBridge.exportCamera === 'function') {
        const result = window.RustBridge.exportCamera(json);
        if (result === 'OK') status('Colab package saved. Choose a destination in the share sheet.', 'ok');
        else status(result || 'Rust export failed.', 'error');
      } else downloadProject();
    } catch (error) { status(error.message, 'error'); }
  }
  function switchPage(name) {
    document.querySelectorAll('.tab').forEach(function (button) { button.classList.toggle('on', button.dataset.page === name); });
    $('page-camera').hidden = name !== 'camera';
    $('page-render').hidden = name !== 'render';
    if (name === 'camera') drawGraph();
  }

  $('play').addEventListener('click', function () {
    if (film.paused) {
      holdFrame = false;
      updatePreviewMode();
      const playback = film.play();
      if (playback && playback.catch) playback.catch(function () {
        holdFrame = true;
        updatePreviewMode();
        status('Tap Play video again to start the source video.', 'error');
      });
    } else holdCurrentFrame();
  });
  $('holdFrame').addEventListener('click', holdCurrentFrame);
  film.addEventListener('play', function () {
    holdFrame = false;
    startPlaybackClock();
    updatePreviewMode();
  });
  film.addEventListener('pause', function () { stopPlaybackClock(); updatePreviewMode(); });
  film.addEventListener('timeupdate', function () {
    // requestAnimationFrame owns project time during normal playback. This
    // fallback only runs if a WebView does not provide an active clock.
    if (film.paused || holdFrame || playbackFrame !== null) return;
    currentTime = Core.clamp((film.currentTime / sourceDuration()) * project.duration, 0, project.duration);
    camera = Core.cameraAt(project, currentTime);
    updateTimeUI(); syncCameraRows(); applyPreview();
  });
  film.addEventListener('loadedmetadata', function () {
    if (holdFrame) {
      try { film.currentTime = sourceTimeFor(currentTime); } catch (error) { /* metadata may not be ready */ }
    }
    updatePreviewMode();
  });
  film.addEventListener('error', function () {
    stopPlaybackClock();
    status('The bundled source video could not be decoded on this WebView.', 'error');
  });
  ['seek', 'timelineSeek'].forEach(function (id) {
    $(id).addEventListener('input', function (event) { seekAndHold(parseFloat(event.target.value)); });
  });
  $('timeline').addEventListener('dblclick', function (event) {
    if (event.target.classList.contains('key')) return;
    const rect = $('timeline').getBoundingClientRect();
    const time = Core.clamp((event.clientX - rect.left) / rect.width, 0, 1) * project.duration;
    seekAndHold(time); upsertKey(time, camera);
  });
  $('addKey').addEventListener('click', function () { upsertKey(currentTime, camera); });
  $('resetKeys').addEventListener('click', resetCamera);
  $('guideEnabled').addEventListener('change', applyPreview);
  $('duration').addEventListener('change', applyTiming);
  $('fps').addEventListener('change', applyTiming);
  $('durationPresets').addEventListener('click', function (event) {
    const button = event.target.closest('button');
    if (!button) return;
    $('duration').value = button.dataset.duration;
    applyTiming();
  });
  $('fpsPresets').addEventListener('click', function (event) {
    const button = event.target.closest('button');
    if (!button) return;
    $('fps').value = button.dataset.fps;
    applyTiming();
  });
  $('viewPresets').addEventListener('click', function (event) {
    const button = event.target.closest('button');
    if (button) applyViewShortcut(Number(button.dataset.i));
  });
  document.querySelectorAll('.tab').forEach(function (button) { button.addEventListener('click', function () { switchPage(button.dataset.page); }); });
  ['exportTop', 'exportRender'].forEach(function (id) { $(id).addEventListener('click', exportProject); });
  $('downloadJson').addEventListener('click', downloadProject);
  window.addEventListener('resize', drawGraph);

  buildCameraRows();
  drawTimingPresets();
  syncTimingControls();
  drawViewShortcuts();
  drawEasePresets();
  drawTimeline();
  drawSegmentChips();
  syncCameraRows();
  applyPreview();
  updateTimeUI();
  updatePreviewMode();
  requestAnimationFrame(drawGraph);
})();
