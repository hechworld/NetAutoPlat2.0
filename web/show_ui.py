# -*- coding: utf-8 -*-
"""「配置查看」页面片段。

由 web/ui.py 通过占位符注入到主页面，逻辑与样式全部收敛在本文件，
不改动原有页面结构（只在 nav 与 body 各留一个占位符）。
"""

SHOW_NAV = r"""  <button class="tab" data-tab="show" onclick="shOpen(this)">配置查看</button>"""

SHOW_BODY = r"""
<style>
  .show-page { display:flex; flex-direction:column; overflow:hidden; }
  .show-page.hidden { display:none; }
  .show-bar { display:flex; align-items:center; gap:10px; margin-bottom:12px; flex:none; }
  .show-bar .show-label { font-size:13px; font-weight:600; color:#374151; flex:none; }
  .show-bar input { flex:1; min-width:200px; padding:9px 11px; border:1px solid #d1d5db; border-radius:6px;
                    font-family:monospace; font-size:13px; }
  .show-body { display:flex; gap:16px; flex:1; min-height:0; }
  .show-left { width:340px; flex:none; display:flex; flex-direction:column; background:#fff; border-radius:8px;
               box-shadow:0 1px 3px rgba(0,0,0,.06); overflow:hidden; }
  .show-left-head { display:flex; align-items:center; gap:10px; padding:10px 12px; border-bottom:1px solid #e5e7eb; flex:none; }
  .show-left-head h4 { margin:0; font-size:14px; color:#374151; }
  .show-left-head button { margin-left:auto; }
  .show-left-scroll { flex:1; overflow-y:auto; }
  .show-left-scroll table { box-shadow:none; border-radius:0; margin:0; }
  .show-left-scroll th { position:sticky; top:0; z-index:10; background:#f9fafb; box-shadow:0 1px 0 #e5e7eb; }
  .show-left-scroll td { font-size:12px; }
  .show-name { max-width:120px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .sh-ok { color:#10b981; font-weight:600; }
  .sh-err { color:#dc2626; font-weight:600; }
  .sh-run { color:#2563eb; }
  .show-panes { flex:1; display:flex; gap:16px; min-width:0; }
  .show-pane { flex:1; min-width:0; display:flex; flex-direction:column; background:#fff; border-radius:8px;
               box-shadow:0 1px 3px rgba(0,0,0,.06); padding:12px; }
  .show-pane select { width:100%; padding:7px 9px; border:1px solid #d1d5db; border-radius:6px;
                      font-size:13px; margin-bottom:8px; flex:none; }
  .show-pre { flex:1; margin:0; background:#0f172a; color:#e2e8f0; padding:12px; border-radius:8px;
              overflow:auto; font-size:12px; line-height:1.5; white-space:pre; }
  .show-history { flex:none; height:150px; margin-top:12px; display:flex; flex-direction:column;
                  background:#fff; border-radius:8px; box-shadow:0 1px 3px rgba(0,0,0,.06); overflow:hidden; }
  .show-history-head { display:flex; align-items:center; gap:10px; padding:8px 12px; border-bottom:1px solid #e5e7eb; flex:none; }
  .show-history-head h4 { margin:0; font-size:14px; color:#374151; }
  .show-history-head button { padding:4px 10px; font-size:12px; }
  .show-history-head .sp { flex:1; }
  .show-history-scroll { flex:1; overflow:auto; }
  .show-history-scroll table { box-shadow:none; border-radius:0; margin:0; }
  .show-history-scroll th { position:sticky; top:0; z-index:10; background:#f9fafb; box-shadow:0 1px 0 #e5e7eb; font-size:12px; }
  .show-history-scroll td { font-size:12px; padding:6px 10px; }
  .show-history-scroll button { padding:3px 9px; font-size:12px; margin-right:6px; }
</style>

<section id="show" class="page hidden show-page">
  <div class="show-bar">
    <span class="show-label">只读命令</span>
    <input id="shCommand" placeholder="例如 dis int bri / display interface brief / show version">
    <button id="shRunBtn" class="primary" onclick="shRun()">向勾选设备执行</button>
    <span id="shHint" class="muted"></span>
  </div>

  <div class="show-body">
    <div class="show-left">
      <div class="show-left-head">
        <h4>选择目标交换机</h4>
        <button onclick="shLoadDevices()">刷新</button>
      </div>
      <div class="show-left-scroll">
        <table>
          <thead>
            <tr>
              <th width="34"><input type="checkbox" id="shCheckAll" onclick="shToggleAll(this)"></th>
              <th>名称</th>
              <th>IP</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody id="shDevBody"></tbody>
        </table>
      </div>
    </div>

    <div class="show-panes">
      <div class="show-pane">
        <select id="shSelLeft" onchange="shPick('left')"></select>
        <pre id="shPreLeft" class="show-pre">执行完成后，在此选择交换机查看回显。</pre>
      </div>
      <div class="show-pane">
        <select id="shSelRight" onchange="shPick('right')"></select>
        <pre id="shPreRight" class="show-pre">执行完成后，在此选择交换机查看回显。</pre>
      </div>
    </div>
  </div>

  <div class="show-history">
    <div class="show-history-head">
      <h4>历史采集记录</h4>
      <span class="sp"></span>
      <button onclick="shLoadHistory()">刷新</button>
      <button onclick="shRebuild()">重建索引</button>
    </div>
    <div class="show-history-scroll">
      <table>
        <thead>
          <tr><th>采集时间</th><th>命令</th><th>成功/总数</th><th width="150">操作</th></tr>
        </thead>
        <tbody id="shHistoryBody"></tbody>
      </table>
    </div>
  </div>
</section>

<script>
const shEsc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const shEl = id => document.getElementById(id);
let shTimer = null;
let shTaskId = '';
let shHistoryCache = [];

function shOpen(btn) {
  showMainTab('show', btn);
  shLoadDevices();
  shLoadHistory();
}

function shLoadDevices() {
  fetch('/api/show/devices')
    .then(r => r.json())
    .then(rows => {
      shEl('shDevBody').innerHTML = rows.map(d => `
        <tr>
          <td><input type="checkbox" class="sh-dev" value="${d.id}"></td>
          <td><span class="show-name" title="${shEsc(d.name)}">${shEsc(d.name)}</span></td>
          <td>${shEsc(d.host)}</td>
          <td id="sh-state-${d.id}" class="muted">未执行</td>
        </tr>`).join('') ||
        '<tr><td colspan="4" class="muted" style="text-align:center;padding:16px;">暂无交换机资产</td></tr>';
      shEl('shCheckAll').checked = false;
    })
    .catch(e => alert('加载交换机失败：' + e.message));
}

function shToggleAll(cb) {
  document.querySelectorAll('.sh-dev').forEach(c => c.checked = cb.checked);
}

function shPaintState(r) {
  const cell = shEl('sh-state-' + r.id);
  if (!cell) return;
  if (r.status === 'success') {
    cell.className = 'sh-ok';
    cell.textContent = '✅ 成功';
    cell.title = r.msg || '';
  } else if (r.status === 'error') {
    cell.className = 'sh-err';
    cell.textContent = '❌ 失败';
    cell.title = r.msg || '';
  } else {
    cell.className = 'sh-run';
    cell.textContent = '执行中…';
    cell.title = r.msg || '';
  }
}

async function shRun() {
  const ids = Array.from(document.querySelectorAll('.sh-dev:checked')).map(c => parseInt(c.value));
  const command = shEl('shCommand').value.trim();
  if (ids.length === 0) return alert('请先在左侧勾选需要查看的交换机');
  if (!command) return alert('请输入要执行的命令，例如 dis int bri');

  shEl('shRunBtn').disabled = true;
  shEl('shHint').textContent = '正在建立任务…';
  try {
    const res = await fetch('/api/show/run', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({device_ids: ids, command: command})
    });
    const text = await res.text();
    let data = {};
    try { data = JSON.parse(text); } catch (e) { /* 非 JSON 错误 */ }
    if (!res.ok) throw new Error(data.detail || text.slice(0, 300));

    shTaskId = data.task_id;
    shEl('shSelLeft').innerHTML = '';
    shEl('shSelRight').innerHTML = '';
    shEl('shPreLeft').textContent = '正在采集…';
    shEl('shPreRight').textContent = '正在采集…';
    shEl('shPreLeft').dataset.key = '';
    shEl('shPreRight').dataset.key = '';
    if (shTimer) clearInterval(shTimer);
    shTimer = setInterval(shPoll, 1000);
    shPoll();
  } catch (e) {
    alert('提交失败：' + e.message);
    shEl('shRunBtn').disabled = false;
    shEl('shHint').textContent = '';
  }
}

async function shPoll() {
  if (!shTaskId) return;
  try {
    const t = await (await fetch('/api/show/status/' + shTaskId)).json();
    (t.results || []).forEach(shPaintState);
    shFillSelects(shTaskId, t.results || []);
    if (t.status === 'completed') {
      clearInterval(shTimer);
      shTimer = null;
      shEl('shRunBtn').disabled = false;
      shEl('shHint').textContent = t.archived === false
        ? '执行完成，但索引写入失败，回显仅保存在本次会话'
        : '执行完成，回显已归档到 data/show';
      shLoadHistory();
    }
  } catch (e) { /* 单次轮询失败忽略，下一轮重试 */ }
}

function shFillSelects(taskId, results) {
  const okList = results.filter(r => r.status === 'success');
  const sig = taskId + '|' + okList.map(r => r.id + ':' + r.name + ':' + r.host).join(',');
  // 轮询每秒一次，内容没变化就不重绘下拉，避免打断用户选择
  if (shEl('shSelLeft').dataset.sig === sig && shEl('shSelRight').dataset.sig === sig) return;
  ['shSelLeft', 'shSelRight'].forEach((id, i) => {
    const sel = shEl(id);
    const prev = sel.value;
    sel.dataset.task = taskId;
    sel.dataset.sig = sig;
    sel.innerHTML = okList.length
      ? okList.map(r => `<option value="${r.id}">${shEsc(r.name)} (${shEsc(r.host)})</option>`).join('')
      : '<option value="">暂无可用回显</option>';
    if (prev && okList.some(r => String(r.id) === prev)) sel.value = prev;
    else if (okList.length) sel.value = String(okList[Math.min(i, okList.length - 1)].id);
  });
  shPick('left');
  shPick('right');
}

async function shPick(side) {
  const sel = shEl(side === 'left' ? 'shSelLeft' : 'shSelRight');
  const pre = shEl(side === 'left' ? 'shPreLeft' : 'shPreRight');
  const taskId = sel.dataset.task || '';
  const devId = sel.value;
  if (!taskId || !devId) {
    pre.textContent = '执行完成后，在此选择交换机查看回显。';
    return;
  }
  const key = side + ':' + taskId + ':' + devId;
  if (pre.dataset.key === key) return;
  pre.dataset.key = key;
  pre.textContent = '加载中…';
  try {
    const res = await fetch(`/api/show/text?task_id=${encodeURIComponent(taskId)}&device_id=${devId}`);
    const txt = await res.text();
    if (!res.ok) throw new Error(txt);
    pre.textContent = txt || '（空回显）';
  } catch (e) {
    pre.textContent = '读取失败：' + e.message;
    pre.dataset.key = '';
  }
}

async function shLoadHistory() {
  try {
    shHistoryCache = await (await fetch('/api/show/history?limit=50')).json();
    shEl('shHistoryBody').innerHTML = shHistoryCache.map(t => `
      <tr>
        <td>${shEsc(t.started_at || '-')}</td>
        <td><code>${shEsc(t.command || '-')}</code></td>
        <td>${t.ok}/${t.total}</td>
        <td>
          <button onclick="shOpenTask('${t.task_id}')">查看</button>
          <button class="danger" onclick="shDeleteTask('${t.task_id}')">删除</button>
        </td>
      </tr>`).join('') ||
      '<tr><td colspan="4" class="muted" style="text-align:center;padding:16px;">暂无历史记录</td></tr>';
  } catch (e) {
    shEl('shHistoryBody').innerHTML =
      '<tr><td colspan="4" class="muted" style="text-align:center;padding:16px;">读取失败</td></tr>';
  }
}

function shOpenTask(taskId) {
  const t = shHistoryCache.find(x => x.task_id === taskId);
  if (!t) return;
  const okList = (t.devices || []).filter(d => d.ok && d.file && !d.missing);
  if (okList.length === 0) return alert('该次采集没有可查看的归档文件');
  shShowTask(taskId, okList);
  shEl('shHint').textContent = '正在查看历史记录：' + (t.command || '');
}

function shShowTask(taskId, list) {
  shFillSelects(taskId, list.map(d => ({
    id: d.id, name: d.name, host: d.host, status: 'success'
  })));
}

async function shDeleteTask(taskId) {
  if (!confirm('确定删除该次采集的全部归档文件与索引记录吗？')) return;
  try {
    const res = await fetch('/api/show/task/' + encodeURIComponent(taskId), {method: 'DELETE'});
    const text = await res.text();
    if (!res.ok) throw new Error(text);
    shLoadHistory();
  } catch (e) { alert('删除失败：' + e.message); }
}

async function shRebuild() {
  if (!confirm('将按 data/show 目录下的文件重建索引，原索引列表会被覆盖，确定继续？')) return;
  try {
    const res = await fetch('/api/show/index/rebuild', {method: 'POST'});
    const text = await res.text();
    if (!res.ok) throw new Error(text);
    const data = JSON.parse(text);
    alert('索引重建完成，共 ' + data.count + ' 个采集批次');
    shLoadHistory();
  } catch (e) { alert('重建失败：' + e.message); }
}
</script>"""