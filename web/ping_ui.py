# -*- coding: utf-8 -*-
"""资产清单「连通性检测」前端逻辑。

由 web/ui.py 通过占位符注入到主页面的脚本块内，避免往原有 loadDevices 里堆逻辑。
"""

PING_JS = r"""
// ======= 资产连通性检测 =======
// 结果按「类型-设备ID」保存：交换机、Linux 的 ID 都从 1 开始，只按 ID 会让两台设备串结果
let pingResults = {};

function pingKey(type, id) {
  return type + '-' + id;
}

function pingCell(type, id) {
  return document.getElementById('ping-' + type + '-' + id);
}

function renderPing(type, id, r) {
  const cell = pingCell(type, id);
  if (!cell) return;
  if (r.ok) {
    cell.textContent = r.ms === 0 ? '✅ <1ms' : (r.ms ? '✅ ' + r.ms + 'ms' : '✅ 可达');
    cell.style.color = '#10b981';
    cell.style.fontWeight = '600';
  } else {
    cell.textContent = '❌ 不通';
    cell.style.color = '#dc2626';
    cell.style.fontWeight = '600';
  }
  cell.title = r.msg || '';
}

function renderPingAll() {
  Object.keys(pingResults).forEach(k => {
    const r = pingResults[k];
    renderPing(r.type, r.id, r);
  });
}

function pingErrText(data, text) {
  if (data && data.detail) {
    return typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
  }
  return (text || '').slice(0, 300) || '未知错误';
}

async function checkPing(btn) {
  const type = currentSubTab;
  const boxes = Array.from(document.querySelectorAll('.dev-checkbox'));
  if (boxes.length === 0) return alert('当前表格没有设备');
  const checked = boxes.filter(c => c.checked).map(c => parseInt(c.value));
  const ids = checked.length ? checked : boxes.map(c => parseInt(c.value));

  const tip = checked.length ? `选中的 ${ids.length} 台` : `当前表格全部 ${ids.length} 台`;
  if (!checked.length && ids.length > 20 && !confirm(`未勾选设备，将检测${tip}，可能耗时较久，继续吗？`)) return;

  if (btn) btn.disabled = true;
  ids.forEach(id => {
    const cell = pingCell(type, id);
    if (cell) {
      cell.textContent = '检测中…';
      cell.style.color = '#2563eb';
      cell.style.fontWeight = 'normal';
      cell.title = '';
    }
  });

  try {
    const res = await fetch('/api/actions/ping', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({dev_type: type, ids: ids})
    });
    const text = await res.text();
    let data = {};
    try { data = JSON.parse(text); } catch (e) { /* 非 JSON 错误 */ }
    if (!res.ok) throw new Error(pingErrText(data, text));

    (data.results || []).forEach(r => {
      r.type = type;
      pingResults[pingKey(type, r.id)] = r;
      renderPing(type, r.id, r);
    });
    ids.forEach(id => {
      if (!pingResults[pingKey(type, id)]) {
        const cell = pingCell(type, id);
        if (cell) cell.textContent = '-';
      }
    });
  } catch (e) {
    alert('检测失败：' + e.message);
    ids.forEach(id => {
      const cell = pingCell(type, id);
      if (cell) { cell.textContent = '-'; cell.title = ''; }
    });
  } finally {
    if (btn) btn.disabled = false;
  }
}

// 一键勾选「检测过且连通」的设备：未检测过的保持不勾，其余全部取消
function markReachable() {
  const type = currentSubTab;
  const boxes = Array.from(document.querySelectorAll('.dev-checkbox'));
  if (boxes.length === 0) return alert('当前表格没有设备');

  let hit = 0;
  boxes.forEach(c => {
    const id = parseInt(c.value);
    const r = pingResults[pingKey(type, id)];
    const ok = !!(r && r.ok);
    c.checked = ok;
    if (ok) hit++;
  });

  const allBox = document.getElementById('checkAllDev');
  if (allBox) allBox.checked = (hit > 0 && hit === boxes.length);
  if (!hit) alert('当前没有检测为连通的设备，请先执行连通性检测');
}
"""