"""批量改密模块：仅针对交换机与 Linux 资产清单内的密码记录"""

BATCH_NAV = '<button class="tab" data-tab="batchpwd" onclick="showMainTab(\'batchpwd\', this)">批量改密</button>'

BATCH_BODY = """<section id="batchpwd" class="page hidden">
  <div class="sub-nav">
    <button class="sub-tab active" onclick="bpSwitchType('switch', this)">交换机</button>
    <button class="sub-tab" onclick="bpSwitchType('linux', this)">Linux</button>
  </div>
  <div class="settings-group">
    <h3>批量设置新密码</h3>
    <div style="display:flex; gap:12px; align-items:flex-end;">
      <label class="field" style="flex:1;">新密码<input id="bpPwd" type="text" autocomplete="off" placeholder="仅更新资产清单中的密码记录"></label>
      <button class="primary" onclick="bpSubmit()">执行批量改密</button>
    </div>
    <div class="muted" id="bpResult" style="margin-top:8px;">仅更新资产清单中保存的密码记录，不会登录设备修改密码。</div>
  </div>
  <div class="toolbar">
    <span class="muted">在下方清单中勾选要改密的设备。</span>
    <button class="primary" style="margin-left:auto;" onclick="loadBatchDevices()">刷新列表</button>
  </div>
  <table class="dash-table">
    <thead>
      <tr>
        <th style="width:44px;"><input type="checkbox" id="bpAll" onclick="bpToggleAll(this)"></th>
        <th>名称</th>
        <th>IP</th>
        <th>用户名</th>
      </tr>
    </thead>
    <tbody id="bpBody"><tr><td colspan="4" class="muted">加载中…</td></tr></tbody>
  </table>
</section>"""

BATCH_JS = """// ===== 批量改密（交换机 / Linux）=====
let bpType = 'switch';

function bpSwitchType(type, btn) {
  bpType = type;
  document.querySelectorAll('#batchpwd .sub-tab').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  loadBatchDevices();
}

async function loadBatchDevices() {
  const body = $('#bpBody');
  if (!body) return;
  body.innerHTML = '<tr><td colspan="4" class="muted">加载中…</td></tr>';
  try {
    const list = await api('/api/batch/password/devices?dev_type=' + bpType);
    if (!list.length) {
      body.innerHTML = '<tr><td colspan="4" class="muted">暂无资产</td></tr>';
      return;
    }
    body.innerHTML = list.map(d => `<tr>
      <td><input type="checkbox" class="bp-chk" value="${d.id}"></td>
      <td>${esc(d.name)}</td>
      <td>${esc(d.host || '-')}</td>
      <td>${esc(d.username || '-')}</td>
    </tr>`).join('');
  } catch (e) {
    body.innerHTML = `<tr><td colspan="4" class="muted">加载失败：${esc(e.message)}</td></tr>`;
  }
}

function bpToggleAll(el) {
  document.querySelectorAll('#batchpwd .bp-chk').forEach(c => { c.checked = el.checked; });
}

async function bpSubmit() {
  const ids = [...document.querySelectorAll('#batchpwd .bp-chk:checked')].map(c => Number(c.value));
  const pwd = $('#bpPwd').value;
  if (!ids.length) { alert('请先勾选要改密的设备'); return; }
  if (!pwd) { alert('新密码不能为空'); return; }
  const label = bpType === 'switch' ? '交换机' : 'Linux';
  if (!confirm(`确认将 ${ids.length} 台${label}资产的密码记录改为新密码？`)) return;
  try {
    const res = await api('/api/batch/password', {
      method: 'POST',
      body: JSON.stringify({dev_type: bpType, ids: ids, password: pwd})
    });
    $('#bpResult').textContent = `已更新 ${res.updated} 台${label}资产的密码记录`;
    $('#bpPwd').value = '';
    $('#bpAll').checked = false;
    loadBatchDevices();
  } catch (e) {
    alert('改密失败：' + e.message);
  }
}
"""