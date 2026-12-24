STATIC_HTML = r"""<!doctype html>
<html lang="zh"><head><meta charset="utf-8">
<title>NetAutoPlat</title>
<style>
  * { box-sizing: border-box; }
  body { font-family: system-ui, "Microsoft YaHei", sans-serif; margin: 0; background:#f4f6f8; color:#222; overflow: hidden; }
  header { display:flex; align-items:center; gap:16px; padding:12px 20px; background:#1f2937; color:#fff; height: 60px; }
  header h1 { font-size:18px; margin:0; font-weight:600; }
  header .sp { flex:1; }
  button { padding:6px 12px; border:1px solid #d1d5db; border-radius:6px; background:#fff; cursor:pointer; font-size:13px; }
  button.primary { background:#2563eb; color:#fff; border-color:#2563eb; }
  button.danger { background:#dc2626; color:#fff; border-color:#dc2626; }
  button.action { background:#10b981; color:#fff; border-color:#10b981; }
  button.export { background:#f59e0b; color:#fff; border-color:#f59e0b; }
  button:disabled { opacity: 0.5; cursor: not-allowed; }
  header button { border:none; }

  nav { display:flex; gap:6px; padding:10px 20px; background:#fff; border-bottom:1px solid #e5e7eb; height: 50px; }
  nav .tab { background:transparent; border:1px solid transparent; font-weight:600; }
  nav .tab.active { border-color:#2563eb; color:#2563eb; }

  .sub-nav { display:flex; gap:8px; margin-bottom: 16px; border-bottom: 1px solid #e5e7eb; padding-bottom: 8px; }
  .sub-tab { background:#f3f4f6; border:1px solid #e5e7eb; padding:6px 14px; border-radius:6px; color:#4b5563; font-size:13px; cursor:pointer;}
  .sub-tab.active { background:#e0e7ff; color:#2563eb; border-color:#bfdbfe; font-weight:bold;}

  .page { padding:16px 20px; height: calc(100vh - 110px); overflow-y: auto; }
  .hidden { display:none; }
  table { width:100%; border-collapse:collapse; background:#fff; border-radius:8px; overflow:hidden; box-shadow:0 1px 3px rgba(0,0,0,.06); }
  th, td { text-align:left; padding:8px 10px; border-bottom:1px solid #eef1f4; font-size:13px; }
  th { background:#f9fafb; font-weight:600; color:#374151; }
  tr.row:hover { background:#f3f6ff; }
  code { background:#f1f5f9; padding:1px 5px; border-radius:4px; }

  .grid { display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:12px; max-width:1200px; }
  .field { display:flex; flex-direction:column; gap:4px; font-size:13px; }
  .field input, .field select, .field textarea { padding:7px 9px; border:1px solid #d1d5db; border-radius:6px; font-family:inherit; }
  .field.full { grid-column: 1 / -1; }
  .toolbar { display:flex; gap:8px; margin-bottom:12px; align-items:center; }
  pre.config-pre { background:#0f172a; color:#e2e8f0; padding:12px; border-radius:8px; overflow:auto; max-height:50vh; font-size:12px; margin: 0; }
  pre.config-pre .lg-err { color:#f87171; }
  pre.config-pre .lg-warn { color:#fbbf24; }
  pre.lg-box { font-size:14px; line-height:1.75; }
  .muted { color:#6b7280; font-size:12px; }

  .device-form { background:#fff; padding:16px; border-radius:8px; box-shadow:0 1px 3px rgba(0,0,0,.06); margin-bottom:16px; }
  .settings-group { background:#fff; border-radius:8px; box-shadow:0 1px 3px rgba(0,0,0,.06); padding:20px; margin-bottom:20px; }
  .settings-group h3 { margin-top:0; font-size:15px; border-bottom:1px solid #eee; padding-bottom:10px; margin-bottom:15px; color:#1f2937;}

  .dash-table { width:100%; border-collapse:collapse; background:#fff; border-radius:8px; box-shadow:0 1px 3px rgba(0,0,0,.06); }
  .dash-table th { background:#f9fafb; padding:10px; text-align:left; font-size:13px; font-weight:600; color:#374151; border-bottom:1px solid #e5e7eb; }
  .dash-table td { padding:10px; border-bottom:1px solid #f3f4f6; vertical-align:top; }
  
  
  
  
  
  .dash-table .caret { display:inline-block; width:12px; font-size:10px; color:#9ca3af; transition:transform .2s; }
  .dash-table .caret.open { transform:rotate(90deg); }
  .dash-table tr.dev-main { cursor:pointer; }
  .dash-table tr.dev-main:hover { background:#f9fafb; }

  .sub-configs { margin-top:10px; border-left:2px solid #2563eb; padding-left:16px; }
  .sub-configs table { width:100%; background:#f8fafc; border-radius:6px; border:1px solid #e5e7eb; box-shadow:none; }
  .sub-configs th { background:#f1f5f9; font-size:12px; padding:6px 10px; border-bottom:1px solid #e2e8f0; }
  .sub-configs td { padding:6px 10px; font-size:12px; border-bottom:1px solid #e2e8f0; }

  .deploy-container { display:flex; gap:20px; height: 100%; }
  .deploy-left { flex: 1; display:flex; flex-direction:column; background:#fff; border-radius:8px; box-shadow:0 1px 3px rgba(0,0,0,.06); overflow:hidden; height: 100%; }
  .deploy-left .scroll-body { flex:1; overflow-y:auto; }
  .deploy-left table { box-shadow:none; border-radius:0; margin: 0; }
  .deploy-left th { position:sticky; top:0; z-index:10; background:#f9fafb; box-shadow: 0 1px 0 #e5e7eb; }

  .deploy-right { flex: 1.2; display:flex; flex-direction:column; background:#fff; border-radius:8px; box-shadow:0 1px 3px rgba(0,0,0,.06); padding:16px; height: 100%; overflow:hidden; }
  .code-editor { flex:none; height:150px; width:100%; resize:none; font-family:monospace; font-size:14px; padding:10px; border:1px solid #ccc; border-radius:6px; background:#f8fafc; line-height:1.5; margin-bottom:10px; }

  #deployResultPanel { display:flex; flex:1; flex-direction:column; border-top:1px solid #eee; padding-top:10px; overflow: hidden; }
  .deploy-result-scroll { flex:1; overflow-y:auto; background:#f8fafc; border:1px solid #e5e7eb; border-radius:6px; padding:10px; }
  .deploy-result-scroll table { box-shadow:none; background:transparent; margin:0; }
  .deploy-result-scroll th { position: sticky; top: 0; background: #f8fafc; z-index: 10; box-shadow: 0 1px 0 #e5e7eb; }
</style></head><body>

<header>
  <h1>NetAutoPlat</h1>
  <span class="sp"></span>
</header>

<nav>
  <button class="tab active" data-tab="files" onclick="showMainTab('files', this)">收到的配置</button>
  <button class="tab" data-tab="ftp_files" onclick="showMainTab('ftp_files', this)">FTP/SFTP 接收文件</button>
  <button class="tab" data-tab="devices" onclick="showMainTab('devices', this)">资产清单</button>
  <button class="tab" data-tab="deploy" onclick="showMainTab('deploy', this)">配置下发</button>
<!--SHOW_NAV-->
<!--BATCH_NAV-->
  <button class="tab" data-tab="settings" onclick="showMainTab('settings', this)">接收参数</button>
  <button class="tab" data-tab="logs" onclick="showMainTab('logs', this)">运行日志</button>
</nav>

<section id="files" class="page">
  <div class="sub-nav">
    <button class="sub-tab active" onclick="switchSubTab('files', 'firewall', this)">防火墙配置</button>
    <button class="sub-tab" onclick="switchSubTab('files', 'switch', this)">交换机配置</button>
    <button class="sub-tab" onclick="switchSubTab('files', 'linux', this)">Linux 配置</button>
  </div>
  <div class="toolbar">
    <span class="muted">点击设备前方的箭头展开历史版本，点击“查看”浏览内容。</span>
    <button class="primary" style="margin-left:auto;" onclick="loadDashboard()">刷新列表</button>
  </div>
  <table class="dash-table">
    <thead><tr><th style="width:110px;">设备ID</th><th>设备名称</th><th style="width:160px;">IP地址</th><th style="width:190px;">上次备份时间</th></tr></thead>
    <tbody id="fileBody"></tbody>
  </table>
</section>

<section id="ftp_files" class="page hidden">
  <div class="settings-group">
    <h3>内嵌 FTP / SFTP 服务端</h3>
    <div class="grid" style="grid-template-columns:repeat(4, 1fr);">
      <label class="field">FTP 端口<input id="s_ftp_port" type="number"></label>
      <label class="field">FTP 用户名<input id="s_ftp_user"></label>
      <label class="field">FTP 密码<input id="s_ftp_pass" type="password" autocomplete="new-password"></label>
      <label class="field" style="flex-direction:row;align-items:center;gap:8px;"><input id="s_ftp_enabled" type="checkbox"> 启用 FTP 服务</label>
      <label class="field">SFTP 端口<input id="s_sftp_port" type="number"></label>
      <label class="field">SFTP 用户名<input id="s_sftp_user"></label>
      <label class="field">SFTP 密码<input id="s_sftp_pass" type="password" autocomplete="new-password"></label>
      <label class="field" style="flex-direction:row;align-items:center;gap:8px;"><input id="s_sftp_enabled" type="checkbox"> 启用 SFTP 服务</label>
    </div>
    <div style="display:flex; align-items:flex-end; gap:12px; margin-top:12px;">
      <label class="field" style="flex:1;">接收目录（FTP/SFTP 共用）<input id="s_ftp_root"></label>
      <button class="primary" onclick="saveSettings()">保存 FTP/SFTP 配置</button>
    </div>
  </div>
  <div class="toolbar">
    <span class="muted">此列表展示通过内嵌 FTP / SFTP 服务端接收到的原始文件。</span>
    <button class="primary" style="margin-left:auto;" onclick="doIngest()">扫描防火墙配置文件</button>
    <button class="primary" onclick="loadFtpFiles()">刷新列表</button>
  </div>
  <table>
    <thead><tr><th>文件名</th><th>大小</th><th>修改时间</th><th>操作</th></tr></thead>
    <tbody id="ftpFileBody"></tbody>
  </table>
</section>

<section id="devices" class="page hidden">
  <div class="sub-nav">
    <button class="sub-tab active" onclick="switchSubTab('devices', 'firewall', this)">防火墙设备</button>
    <button class="sub-tab" onclick="switchSubTab('devices', 'switch', this)">交换机设备</button>
    <button class="sub-tab" onclick="switchSubTab('devices', 'linux', this)">Linux 主机</button>
  </div>
  <div class="toolbar">
    <button class="danger" onclick="batchDelete()">批量删除选中</button>
    <button class="action" onclick="checkPing(this)">连通性检测</button>
    <button class="action" onclick="markReachable()">勾选连通设备</button>
    <button class="action" id="btnPullSelected" onclick="pullSelected(currentSubTab)">拉取勾选的设备</button>
    <span class="sp" style="flex:1"></span>
    <input type="file" id="excelFile" accept=".xlsx, .xls" style="display:none" onchange="uploadExcel(this)">
    <button class="action" onclick="document.getElementById('excelFile').click()">导入 Excel</button>
    <button class="export" onclick="downloadTemplate()">下载模板</button>
  </div>

  <div id="form-firewall" class="device-form">
    <div class="grid" style="grid-template-columns:repeat(4, 1fr)">
      <label class="field">设备 ID (留空自动生成)<input id="d_fw_id" type="number"></label>
      <label class="field">设备名称<input id="d_fw_name" placeholder="如: RAD_FW_D1"></label>
      <label class="field">IP 地址<input id="d_fw_host"></label>
      <label class="field">厂商/备注<input id="d_fw_vendor"></label>
      <label class="field">传输方式
        <select id="d_fw_protocol"><option value="ftp">FTP</option><option value="sftp">SFTP</option></select>
      </label>
      <div style="display:flex; align-items:center; gap:16px; grid-column: 1 / -1;">
        <label class="field" style="flex-direction:row;align-items:center;gap:8px"><input id="d_fw_enabled" type="checkbox" checked> 启用</label>
        <button class="primary" onclick="saveDevice('firewall')">保存防火墙</button>
        <button onclick="resetForm('firewall')">取消编辑</button>
      </div>
    </div>
  </div>

  <div id="form-switch" class="device-form hidden">
    <div class="grid">
      <label class="field">设备 ID<input id="d_sw_id" type="number"></label>
      <label class="field">设备名称<input id="d_sw_name"></label>
      <label class="field">IP 地址<input id="d_sw_host"></label>
      <label class="field">厂商/型号<input id="d_sw_vendor" placeholder="H3C / Huawei"></label>
      <label class="field">端口<input id="d_sw_port" type="number" value="22"></label>
      <label class="field">用户名<input id="d_sw_user"></label>
      <label class="field">密码<input id="d_sw_pass" type="password"></label>
      <label class="field">SCP 路径<input id="d_sw_cmd" value="flash:/startup.cfg"></label>
      <label class="field">计划模式
        <select id="d_sw_mode"><option value="scheduled">定时自动</option><option value="manual">仅手工</option></select>
      </label>
      <div style="display:flex; align-items:center; gap:16px; grid-column: 1 / -1;">
        <label class="field" style="flex-direction:row;align-items:center;gap:8px"><input id="d_sw_enabled" type="checkbox" checked> 启用</label>
        <button class="primary" onclick="saveDevice('switch')">保存交换机</button>
        <button onclick="resetForm('switch')">取消编辑</button>
      </div>
    </div>
  </div>

  <div id="form-linux" class="device-form hidden">
    <div class="grid">
      <label class="field">设备 ID<input id="d_lx_id" type="number"></label>
      <label class="field">设备名称<input id="d_lx_name"></label>
      <label class="field">IP 地址<input id="d_lx_host"></label>
      <label class="field">端口<input id="d_lx_port" type="number" value="22"></label>
      <label class="field">用户名<input id="d_lx_user" value="root"></label>
      <label class="field">密码<input id="d_lx_pass" type="password"></label>
      <label class="field">计划模式
        <select id="d_lx_mode"><option value="scheduled">定时自动</option><option value="manual">仅手工</option></select>
      </label>
      <div style="display:flex; align-items:center; gap:16px; grid-column: 1 / -1; margin-top:10px;">
        <label class="field" style="flex-direction:row;align-items:center;gap:8px"><input id="d_lx_enabled" type="checkbox" checked> 启用</label>
        <button class="primary" onclick="saveDevice('linux')">保存 Linux</button>
        <button onclick="resetForm('linux')">取消编辑</button>
      </div>
    </div>
  </div>

  <table>
    <thead id="devTableHead"></thead>
    <tbody id="devBody"></tbody>
  </table>
</section>

<section id="deploy" class="page hidden">
  <div class="deploy-container">
    <div class="deploy-left">
      <div style="padding:12px 16px; border-bottom:1px solid #e5e7eb; display:flex; align-items:center; gap:10px; flex:none;">
        <h3 style="margin:0; font-size:15px; color:#374151;">选择目标交换机</h3>
        <button class="primary" onclick="loadDeployDevices()" style="margin-left:auto;">刷新列表</button>
      </div>
      <div class="scroll-body">
        <table>
          <thead>
            <tr>
              <th width="40"><input type="checkbox" id="checkAllDeploy" onclick="toggleAllDeploy(this)"></th>
              <th>ID</th>
              <th>名称</th>
              <th>IP</th>
              <th>厂商</th>
            </tr>
          </thead>
          <tbody id="deployBody"></tbody>
        </table>
      </div>
    </div>

    <div class="deploy-right">
      <div style="display:flex; align-items:center; gap:10px; margin-bottom:10px; flex:none;">
        <h3 style="margin:0; font-size:15px; color:#dc2626;">⚠️ 配置命令下发</h3>
      </div>
      <textarea id="deployConfigText" class="code-editor" placeholder="示例：&#10;vlan 100&#10;description Test_VLAN&#10;quit"></textarea>

      <div style="display:flex; justify-content:flex-end; align-items:center; gap:15px; margin-bottom:10px; flex:none;">
        <button id="btnDeploy" class="danger" onclick="doDeploy()" style="padding:10px 20px; font-size:15px;">立即向选中设备下发</button>
      </div>

      <div id="deployResultPanel">
        <h4 style="margin:0 0 10px 0; font-size:14px; color:#374151; flex:none;">执行结果</h4>
        <div class="deploy-result-scroll">
          <table>
            <thead>
              <tr><th>设备名</th><th>IP</th><th>状态</th><th>详细信息</th></tr>
            </thead>
            <tbody id="deployResultBody">
              <tr><td colspan="4" class="muted" style="text-align:center; padding: 20px;">暂无下发任务，请在左侧勾选设备并点击下发。</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</section>

<section id="settings" class="page hidden">
  <div class="settings-group">
    <h3>存储归档目录</h3>
    <div class="grid" style="grid-template-columns:repeat(2, 1fr);">
      <label class="field full">防火墙归档目录<input id="s_fw_store"></label>
      <label class="field full">交换机归档目录<input id="s_sw_store"></label>
      <label class="field full">配置查看归档目录<input id="s_show_store"></label>
      <label class="field full">Linux归档目录<input id="s_lx_store"></label>
    </div>
  </div>
  <div class="settings-group">
    <h3>Linux 默认抓取命令</h3>
    <textarea id="s_lx_paths" rows="6" style="width:100%; padding:8px; font-family:monospace;" placeholder="cat /etc/hosts&#10;ifconfig"></textarea>
  </div>
  <div class="settings-group">
    <h3>全局参数</h3>
    <div class="grid" style="grid-template-columns:repeat(3, 1fr);">
      <label class="field">拉取间隔（小时）<input id="s_pull_interval" type="number" step="0.1"></label>
      <label class="field">拉取并发数<input id="s_pull_concurrency" type="number" value="1"></label>
      <label class="field">文件静止判定（秒）<input id="s_min_age_sec" type="number"></label>
      <div class="field full" style="flex-direction:row;gap:20px;margin-top:10px;">
        <label class="field" style="flex-direction:row;align-items:center;gap:8px"><input id="s_pull_enabled" type="checkbox"> 启用定时拉取</label>
      </div>
      <div class="field full" style="margin-top:15px;"><button class="primary" onclick="saveSettings()">保存所有参数</button></div>
    </div>
  </div>
</section>

<section id="logs" class="page hidden">
  <div class="toolbar">
    <button id="lgTabPull" class="primary" onclick="switchLogTab('pull')">配置拉取日志</button>
    <button id="lgTabDeploy" onclick="switchLogTab('deploy')">配置下发日志</button>
    <button id="lgTabXfer" onclick="switchLogTab('xfer')">FTP/SFTP 日志</button>
    <button class="action" style="margin-left:auto;" onclick="loadLogs()">刷新日志</button>
  </div>
  <div style="display:flex; flex-direction:column; height:calc(100vh - 200px);">
    <pre id="pullLogBox" class="config-pre lg-box" style="flex:1; margin:0; overflow:auto;"></pre>
    <pre id="deployLogBox" class="config-pre lg-box hidden" style="flex:1; margin:0; overflow:auto;"></pre>
    <pre id="xferLogBox" class="config-pre lg-box hidden" style="flex:1; margin:0; overflow:auto;"></pre>
  </div>
</section>

<!--SHOW_BODY-->
<!--BATCH_BODY-->

<script>
const $ = s => document.querySelector(s);
let currentMainTab = 'files';
let currentSubTab = 'firewall';
let deployTimer = null;

async function api(url, opt) {
  const r = await fetch(url, Object.assign({headers:{'Content-Type':'application/json'}}, opt));
  if (!r.ok) throw new Error(await r.text());
  const ct = r.headers.get('content-type') || '';
  return ct.includes('json') ? r.json() : r.text();
}
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

function showMainTab(name, btn) {
  currentMainTab = name;
  document.querySelectorAll('.page').forEach(p => p.classList.add('hidden'));
  document.getElementById(name).classList.remove('hidden');
  document.querySelectorAll('nav .tab').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');

  if (name === 'files') loadDashboard();
  if (name === 'devices') { loadDevices(); resetForm(); }
  if (name === 'settings') loadSettings();
  if (name === 'logs') loadLogs();
  if (name === 'ftp_files') { loadFtpFiles(); loadSettings(); }
  if (name === 'deploy') loadDeployDevices();
  if (name === 'batchpwd') loadBatchDevices();
}

function switchSubTab(mainTab, type, btn) {
  currentSubTab = type;
  const parentNav = btn.parentElement;
  parentNav.querySelectorAll('.sub-tab').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');

  if (mainTab === 'files') loadDashboard();
  if (mainTab === 'devices') {
    document.querySelectorAll('.device-form').forEach(f => f.classList.add('hidden'));
    document.getElementById('form-' + type).classList.remove('hidden');
    loadDevices(); resetForm();
  }
}

function getPrefix(type) {
  if (type === 'firewall') return 'FW-';
  if (type === 'switch') return 'SW-';
  if (type === 'linux') return 'LNX-';
  return '';
}

// 展开/收起某台设备的历史版本行
function toggleVersions(id) {
  const row = document.getElementById('ver-' + id);
  const caret = document.getElementById('caret-' + id);
  if (!row) return;
  const hidden = row.classList.toggle('hidden');
  if (caret) caret.classList.toggle('open', !hidden);
}

async function loadDashboard() {
  const devices = await api('/api/dashboard/' + currentSubTab);

  $('#fileBody').innerHTML = devices.map(d => {
    const recentList = d.recent_configs.length > 0 
      ? d.recent_configs.map(c => `
          <tr>
            <td>v${c.version}</td>
            <td>${esc(c.created_at)}</td>
            <td>${esc(c.source)}</td>
            <td><a href="javascript:void(0)" onclick="viewConfig(this, '${currentSubTab}', ${c.id})" style="color:#2563eb;text-decoration:none;">查看配置</a></td>
          </tr>`).join('')
      : '<tr><td colspan="4" class="muted">暂无备份记录</td></tr>';

    return `
      <tr class="dev-main" onclick="toggleVersions(${d.id})">
        <td style="white-space:nowrap; font-weight:600; color:#374151;"><span id="caret-${d.id}" class="caret">▶</span> ${getPrefix(currentSubTab)}${d.id}</td>
        <td style="word-break:break-all; font-weight:600; color:#2563eb;">${esc(d.name)}</td>
        <td style="white-space:nowrap; color:#6b7280;">${esc(d.host || '-')}</td>
        <td style="white-space:nowrap; color:#6b7280;">${esc(d.last_backup)}</td>
      </tr>
      <tr id="ver-${d.id}" class="hidden">
        <td colspan="4" style="padding:0;">
          <div class="sub-configs">
            <table>
              <thead><tr><th>版本号</th><th>备份时间</th><th>来源</th><th>操作</th></tr></thead>
              <tbody>${recentList}</tbody>
            </table>
          </div>
        </td>
      </tr>`;
  }).join('') || '<tr><td colspan="4" class="muted" style="padding:20px;text-align:center;">暂无资产</td></tr>';
}

async function viewConfig(el, devType, configId) {
  const currentTr = el.closest('tr');
  let nextTr = currentTr.nextElementSibling;

  if (nextTr && nextTr.classList.contains('config-view-row')) {
    nextTr.remove();
    return;
  }
  document.querySelectorAll('.config-view-row').forEach(r => r.remove());

  const newTr = document.createElement('tr');
  newTr.className = 'config-view-row';
  newTr.innerHTML = `<td colspan="4" style="padding:0; background:#f8fafc;">
    <pre class="config-pre" style="margin:10px; border:1px solid #334155;">加载中...</pre>
  </td>`;

  currentTr.after(newTr);
  const preEl = newTr.querySelector('.config-pre');

  try {
    const txt = await api(`/api/configs/${devType}/${configId}/content`);
    if (txt.startsWith('<a href=')) {
      preEl.innerHTML = `<div style="padding:20px; text-align:center;"><p>该文件为压缩包或二进制格式，无法直接以文本预览。</p>${txt}</div>`;
    } else {
      preEl.textContent = txt;
    }
  } catch(e) { preEl.textContent = '获取配置失败：' + e.message; }
}

async function loadFtpFiles() {
  try {
    const files = await api('/api/ftp_files');
    $('#ftpFileBody').innerHTML = files.map(f => `
      <tr>
        <td>${esc(f.name)}</td>
        <td>${(f.size / 1024).toFixed(2)} KB</td>
        <td>${esc(f.mtime)}</td>
        <td><a href="/api/ftp_files/download?name=${encodeURIComponent(f.name)}" style="color:#2563eb;text-decoration:none;">下载</a></td>
      </tr>
    `).join('') || '<tr><td colspan="4" class="muted" style="text-align:center; padding:20px;">暂无接收文件</td></tr>';
  } catch (e) { alert("获取 FTP 文件列表失败：" + e.message); }
}

async function loadDevices() {
  const rows = await api('/api/devices/' + currentSubTab);

  if (currentSubTab === 'firewall') {
    $('#devTableHead').innerHTML = '<tr><th width="40"><input type="checkbox" id="checkAllDev" onclick="toggleAllDev(this)"></th><th>ID</th><th>名称</th><th>备注</th><th>IP</th><th>连通</th><th>传输方式</th><th>启用</th><th>操作</th></tr>';
  } else if (currentSubTab === 'switch') {
    $('#devTableHead').innerHTML = '<tr><th width="40"><input type="checkbox" id="checkAllDev" onclick="toggleAllDev(this)"></th><th>ID</th><th>名称</th><th>IP</th><th>连通</th><th>厂商</th><th>SCP路径</th><th>计划</th><th>启用</th><th>操作</th></tr>';
  } else {
    $('#devTableHead').innerHTML = '<tr><th width="40"><input type="checkbox" id="checkAllDev" onclick="toggleAllDev(this)"></th><th>ID</th><th>名称</th><th>IP</th><th>连通</th><th>计划</th><th>启用</th><th>操作</th></tr>';
  }

  // 批量拉取按钮跟随当前资产类型：防火墙没有拉取概念，直接隐藏
  const pullBtnBar = $('#btnPullSelected');
  if (pullBtnBar) {
    if (currentSubTab === 'firewall') {
      pullBtnBar.classList.add('hidden');
    } else {
      pullBtnBar.classList.remove('hidden');
      pullBtnBar.textContent = currentSubTab === 'switch' ? '拉取勾选的交换机' : '拉取勾选的 Linux';
    }
  }

  $('#devBody').innerHTML = rows.map(d => {
    const displayId = `${getPrefix(currentSubTab)}${d.id}`;
    const pullBtn = currentSubTab !== 'firewall' ? `<button class="action" onclick='pullSingle("${currentSubTab}", ${d.id}, "${esc(d.name)}")'>立即拉取</button>` : '';
    const checkBox = `<td><input type="checkbox" class="dev-checkbox" value="${d.id}"></td>`;
    let tr = '';

    if (currentSubTab === 'firewall') {
      tr = `${checkBox}<td>${displayId}</td><td>${esc(d.name)}</td><td>${esc(d.vendor)}</td><td>${esc(d.host)}</td><td id="ping-${currentSubTab}-${d.id}" class="muted">-</td><td>${(d.protocol || 'ftp').toUpperCase()}</td><td>${d.enabled ? '是' : '否'}</td>
            <td><button onclick='editDevice(${JSON.stringify(d)})'>编辑</button><button class="danger" onclick="delDevice(${d.id})">删除</button></td>`;
    } else if (currentSubTab === 'switch') {
      tr = `${checkBox}<td>${displayId}</td><td>${esc(d.name)}</td><td>${esc(d.host)}</td><td id="ping-${currentSubTab}-${d.id}" class="muted">-</td><td>${esc(d.vendor || '-')}</td><td><code>${esc(d.command)}</code></td>
            <td style="color:${d.schedule_mode==='manual'?'#f59e0b':'#10b981'}">${d.schedule_mode==='manual'?'手工':'定时'}</td>
            <td>${d.enabled ? '是' : '否'}</td>
            <td>${pullBtn}<button onclick='editDevice(${JSON.stringify(d)})'>编辑</button><button class="danger" onclick="delDevice(${d.id})">删除</button></td>`;
    } else {
      tr = `${checkBox}<td>${displayId}</td><td>${esc(d.name)}</td><td>${esc(d.host)}</td><td id="ping-${currentSubTab}-${d.id}" class="muted">-</td>
            <td style="color:${d.schedule_mode==='manual'?'#f59e0b':'#10b981'}">${d.schedule_mode==='manual'?'手工':'定时'}</td>
            <td>${d.enabled ? '是' : '否'}</td>
            <td>${pullBtn}<button onclick='editDevice(${JSON.stringify(d)})'>编辑</button><button class="danger" onclick="delDevice(${d.id})">删除</button></td>`;
    }
    return `<tr>${tr}</tr>`;
  }).join('') || '<tr><td colspan="10" class="muted">暂无资产</td></tr>';
  renderPingAll();
}

function toggleAllDev(cb) {
  document.querySelectorAll('.dev-checkbox').forEach(c => c.checked = cb.checked);
}

async function batchDelete() {
  const checked = Array.from(document.querySelectorAll('.dev-checkbox:checked')).map(c => parseInt(c.value));
  if (checked.length === 0) return alert('请先勾选需要删除的设备');
  if (!confirm(`确定要批量删除选中的 ${checked.length} 台设备及其历史配置吗？`)) return;

  try {
    await api(`/api/devices/${currentSubTab}/delete_batch`, {
      method: 'POST',
      body: JSON.stringify(checked)
    });
    alert('批量删除成功');
    loadDevices();
  } catch(e) { alert('删除失败: ' + e.message); }
}

// 只有点「编辑」带入的 ID 才是更新；手工在 ID 框里填数字属于「新增并指定 ID」
let editingId = { firewall: null, switch: null, linux: null };

function resetForm() {
  editingId[currentSubTab] = null;
  if (currentSubTab === 'firewall') {
    ['d_fw_id','d_fw_name','d_fw_host','d_fw_vendor'].forEach(i => $('#'+i).value = '');
    $('#d_fw_protocol').value = 'ftp';
    $('#d_fw_enabled').checked = true;
  } else if (currentSubTab === 'switch') {
    ['d_sw_id','d_sw_name','d_sw_host','d_sw_vendor','d_sw_user','d_sw_pass'].forEach(i => $('#'+i).value = '');
    $('#d_sw_port').value = 22; $('#d_sw_cmd').value = 'flash:/startup.cfg'; $('#d_sw_mode').value = 'scheduled'; $('#d_sw_enabled').checked = true;
  } else {
    ['d_lx_id','d_lx_name','d_lx_host','d_lx_pass'].forEach(i => $('#'+i).value = '');
    $('#d_lx_port').value = 22; $('#d_lx_user').value = 'root'; $('#d_lx_mode').value = 'scheduled'; $('#d_lx_enabled').checked = true;
  }
}

function editDevice(d) {
  editingId[currentSubTab] = d.id;
  if (currentSubTab === 'firewall') {
    $('#d_fw_id').value = d.id; $('#d_fw_name').value = d.name; $('#d_fw_host').value = d.host || '';
    $('#d_fw_vendor').value = d.vendor || ''; $('#d_fw_protocol').value = d.protocol || 'ftp'; $('#d_fw_enabled').checked = !!d.enabled;
  } else if (currentSubTab === 'switch') {
    $('#d_sw_id').value = d.id; $('#d_sw_name').value = d.name; $('#d_sw_host').value = d.host || '';
    $('#d_sw_vendor').value = d.vendor || '';
    $('#d_sw_port').value = d.port || 22; $('#d_sw_user').value = d.username || ''; $('#d_sw_pass').value = d.password || '';
    $('#d_sw_cmd').value = d.command || 'flash:/startup.cfg'; $('#d_sw_mode').value = d.schedule_mode || 'scheduled'; $('#d_sw_enabled').checked = !!d.enabled;
  } else {
    $('#d_lx_id').value = d.id; $('#d_lx_name').value = d.name; $('#d_lx_host').value = d.host || '';
    $('#d_lx_port').value = d.port || 22; $('#d_lx_user').value = d.username || ''; $('#d_lx_pass').value = d.password || '';
    $('#d_lx_mode').value = d.schedule_mode || 'scheduled'; $('#d_lx_enabled').checked = !!d.enabled;
  }
}

async function saveDevice(type) {
  let body = {};
  if (type === 'firewall') {
    body = { id: $('#d_fw_id').value || null, name: $('#d_fw_name').value.trim(), host: $('#d_fw_host').value.trim(), vendor: $('#d_fw_vendor').value.trim(), protocol: $('#d_fw_protocol').value, enabled: $('#d_fw_enabled').checked };
  } else if (type === 'switch') {
    body = { id: $('#d_sw_id').value || null, name: $('#d_sw_name').value.trim(), host: $('#d_sw_host').value.trim(), vendor: $('#d_sw_vendor').value.trim(), port: parseInt($('#d_sw_port').value), username: $('#d_sw_user').value, password: $('#d_sw_pass').value, command: $('#d_sw_cmd').value, schedule_mode: $('#d_sw_mode').value, enabled: $('#d_sw_enabled').checked };
  } else {
    body = { id: $('#d_lx_id').value || null, name: $('#d_lx_name').value.trim(), host: $('#d_lx_host').value.trim(), port: parseInt($('#d_lx_port').value), username: $('#d_lx_user').value, password: $('#d_lx_pass').value, schedule_mode: $('#d_lx_mode').value, enabled: $('#d_lx_enabled').checked };
  }
  if (!body.name) return alert('设备名称必填');

  // 更新还是新增，取决于是否点了「编辑」，而不是 ID 框里有没有数字，
  // 否则手填 ID 新增时会对着不存在的记录发 PUT，后端更新 0 行也算成功
  const editId = editingId[type];
  body.id = editId || (body.id ? parseInt(body.id, 10) : null);

  try {
    const url = editId ? `/api/devices/${type}/${editId}` : `/api/devices/${type}`;
    const method = editId ? 'PUT' : 'POST';
    await api(url, {method, body: JSON.stringify(body)});
    alert('保存成功'); resetForm(); loadDevices();
  } catch(e) { alert('保存失败：' + e.message); }
}

async function delDevice(id) {
  if (!confirm('确定删除该资产及其历史配置吗？')) return;
  await api(`/api/devices/${currentSubTab}/${id}`, {method: 'DELETE'});
  loadDevices();
}

async function pullSingle(type, id, name) {
  if (!confirm(`确定要立即拉取【${name}】吗？`)) return;
  await api(`/api/actions/pull_single/${type}/${id}`, {method: 'POST'});
  alert(`已加入后台拉取队列。`);
}

function downloadTemplate() { window.location.href = '/api/template/' + currentSubTab; }

async function uploadExcel(input) {
  if (!input.files || !input.files[0]) return;
  const formData = new FormData(); formData.append('file', input.files[0]);
  try {
    const res = await fetch('/api/import/' + currentSubTab, {method: 'POST', body: formData});
    const text = await res.text();
    let data = null;
    try { data = JSON.parse(text); } catch (e) { /* 服务端返回非 JSON（如未捕获异常） */ }
    if (!res.ok) throw new Error((data && data.detail) || ('HTTP ' + res.status + '：' + text.slice(0, 300)));
    alert(`导入完成，成功处理 ${data.count} 条资产。`); loadDevices();
  } catch (e) { alert(e.message); } finally { input.value = ''; }
}

async function doIngest() {
  const r = await api('/api/actions/ingest', {method:'POST'});
  alert('扫描完成，处理文件数：' + r.count);
  if(currentMainTab === 'files') loadDashboard();
}

async function doPullAll(type) {
  await api(`/api/actions/pull/${type}`, {method:'POST'});
  alert(`已触发后台强制拉取任务。`);
}

async function pullSelected(type) {
  const checked = Array.from(document.querySelectorAll('.dev-checkbox:checked')).map(c => parseInt(c.value));
  if (!checked.length) return alert('请先勾选要拉取的设备');
  const label = type === 'switch' ? '交换机' : 'Linux 主机';
  if (!confirm(`确认拉取勾选的 ${checked.length} 台${label}？`)) return;
  try {
    const r = await api(`/api/actions/pull_selected/${type}`, {
      method: 'POST',
      body: JSON.stringify({ids: checked})
    });
    alert(`已提交 ${r.count} 台${label}的拉取任务，结果可在运行日志查看。`);
  } catch (e) {
    alert('提交失败：' + e.message);
  }
}

// ======= 下发专属逻辑 =======
async function loadDeployDevices() {
  try {
    const rows = await api('/api/devices/switch');
    $('#deployBody').innerHTML = rows.map(d => `
      <tr>
        <td><input type="checkbox" class="deploy-checkbox" value="${d.id}"></td>
        <td>SW-${d.id}</td>
        <td>${esc(d.name)}</td>
        <td>${esc(d.host)}</td>
        <td>${esc(d.vendor || '-')}</td>
      </tr>
    `).join('') || '<tr><td colspan="5" class="muted" style="text-align:center; padding:20px;">暂无交换机资产</td></tr>';
    $('#checkAllDeploy').checked = false;
  } catch(e) { alert(e.message); }
}

function toggleAllDeploy(cb) {
  document.querySelectorAll('.deploy-checkbox').forEach(c => c.checked = cb.checked);
}

async function doDeploy() {
  const checked = Array.from(document.querySelectorAll('.deploy-checkbox:checked')).map(c => parseInt(c.value));
  const configText = document.getElementById('deployConfigText').value;

  if (checked.length === 0) return alert('请先勾选需要下发的交换机');
  if (!configText.trim()) return alert('请输入配置命令');

  const confirmMsg = `⚠️ 警告 ⚠️\n\n您确定要将配置下发到选中的 ${checked.length} 台交换机吗？\n【是否保存由您输入的命令决定，如需永久生效请在配置中加入 save 命令】`;

  if (!confirm(confirmMsg)) return;

  try {
    document.getElementById('btnDeploy').disabled = true;
    document.getElementById('deployResultBody').innerHTML = '<tr><td colspan="4" style="text-align:center;">准备下发，正在建立任务...</td></tr>';

    const res = await api('/api/switch/deploy', {
      method: 'POST',
      body: JSON.stringify({ device_ids: checked, config_text: configText })
    });

    const taskId = res.task_id;
    if (deployTimer) clearInterval(deployTimer);

    deployTimer = setInterval(async () => {
      try {
        const task = await api(`/api/switch/deploy/status/${taskId}`);
        renderDeployResults(task.results);
        if (task.status === 'completed') {
          clearInterval(deployTimer);
          document.getElementById('btnDeploy').disabled = false;
        }
      } catch(e) { console.error(e); }
    }, 1000);

  } catch(e) {
    alert('提交失败: ' + e.message);
    document.getElementById('btnDeploy').disabled = false;
  }
}

function renderDeployResults(results) {
  const tbody = document.getElementById('deployResultBody');
  tbody.innerHTML = results.map(r => {
    let color = '#6b7280';
    let text = r.status;
    if (r.status === 'running') { color = '#2563eb'; text = '执行中...'; }
    if (r.status === 'success') { color = '#10b981'; text = '✅ 成功'; }
    if (r.status === 'error') { color = '#dc2626'; text = '❌ 失败'; }
    return `<tr><td><strong>${esc(r.name)}</strong></td><td>${esc(r.ip)}</td><td style="color:${color}; font-weight:bold;">${text}</td><td style="font-size:12px; color:#4b5563;">${esc(r.msg)}</td></tr>`;
  }).join('');
}

// ======= 设置与日志 =======

async function loadSettings() {
  try {
    const s = await api('/api/settings');
    if (!s || !s.ftp_port) return; // 如果返回的数据是空的，直接跳过，绝不让页面崩溃
    
    $('#s_ftp_port').value = s.ftp_port;
    $('#s_ftp_user').value = s.ftp_user;
    // 密码属于敏感信息，不回填明文
    $('#s_ftp_pass').value = '';
    $('#s_ftp_root').value = s.ftp_root_dir;
    $('#s_ftp_enabled').checked = s.ftp_enabled === '1';
    $('#s_sftp_port').value = s.sftp_port;
    $('#s_sftp_user').value = s.sftp_user;
    $('#s_sftp_pass').value = '';
    $('#s_sftp_enabled').checked = s.sftp_enabled === '1';
    
    $('#s_fw_store').value = s.fw_store_dir;
    $('#s_sw_store').value = s.sw_store_dir;
    $('#s_lx_store').value = s.linux_store_dir;
    $('#s_show_store').value = s.show_store_dir || 'data/show';
    $('#s_lx_paths').value = s.linux_default_paths;
    
    $('#s_pull_interval').value = s.pull_interval;
    $('#s_pull_concurrency').value = s.pull_concurrency;
    $('#s_min_age_sec').value = s.min_age_sec;
    $('#s_pull_enabled').checked = s.pull_enabled === '1';
  } catch (e) {
    console.error("加载设置失败", e);
  }
}

async function saveSettings() {
  const body = {
    ftp_port: $('#s_ftp_port').value, ftp_user: $('#s_ftp_user').value,
    ftp_root_dir: $('#s_ftp_root').value, ftp_enabled: $('#s_ftp_enabled').checked ? '1' : '0',
    sftp_port: $('#s_sftp_port').value, sftp_user: $('#s_sftp_user').value,
    sftp_enabled: $('#s_sftp_enabled').checked ? '1' : '0',
    fw_store_dir: $('#s_fw_store').value, sw_store_dir: $('#s_sw_store').value, linux_store_dir: $('#s_lx_store').value,
    show_store_dir: $('#s_show_store').value,
    linux_default_paths: $('#s_lx_paths').value,
    pull_interval: $('#s_pull_interval').value, pull_concurrency: $('#s_pull_concurrency').value,
    min_age_sec: $('#s_min_age_sec').value,
    pull_enabled: $('#s_pull_enabled').checked ? '1' : '0'
  };
  // 密码留空即不上送，后端保持原值不变
  const ftpPwd = $('#s_ftp_pass').value.trim();
  if (ftpPwd) body.ftp_pass = ftpPwd;
  const sftpPwd = $('#s_sftp_pass').value.trim();
  if (sftpPwd) body.sftp_pass = sftpPwd;
  await api('/api/settings', {method:'POST', body: JSON.stringify(body)});
  alert('参数已保存。');
  loadSettings();
}

// 日志着色规矩：以写入端的固定标识为准（行首时间戳之后紧跟 [错误] / [警告]），
// 没有标识的历史行才用强关键字兜底，避免设备名或回显里的普通词被误标
const LOG_ERR_MARK = /^\d{2}:\d{2}:\d{2} \[错误\]/;
const LOG_WARN_MARK = /^\d{2}:\d{2}:\d{2} \[警告\]/;
const LOG_ERR_FALLBACK = /(❌|Traceback|Exception)/;
const LOG_WARN_FALLBACK = /(⚠|警告)/;

function logHtml(lines, emptyText) {
  if (!Array.isArray(lines)) return '（日志读取异常）';
  if (!lines.length) return emptyText;
  return lines.map(l => {
    let cls = '';
    if (LOG_ERR_MARK.test(l) || LOG_ERR_FALLBACK.test(l)) cls = 'lg-err';
    else if (LOG_WARN_MARK.test(l) || LOG_WARN_FALLBACK.test(l)) cls = 'lg-warn';
    return `<span class="${cls}">${esc(l)}</span>`;
  }).join('\n');
}

// 拉取日志与下发日志分栏切换，同一时间只看一个，避免并排挤压难读
const LOG_TABS = [
  {key: 'pull',   box: 'pullLogBox',   tab: 'lgTabPull'},
  {key: 'deploy', box: 'deployLogBox', tab: 'lgTabDeploy'},
  {key: 'xfer',   box: 'xferLogBox',   tab: 'lgTabXfer'}
];

function switchLogTab(which) {
  LOG_TABS.forEach(t => {
    $('#' + t.box).classList.toggle('hidden', t.key !== which);
    $('#' + t.tab).classList.toggle('primary', t.key === which);
  });
  loadLogs();
}

async function loadLogs() {
  try {
    const [pullLines, deployLines, xferLines] = await Promise.all([
      api('/api/logs?channel=pull'),
      api('/api/logs?channel=deploy'),
      api('/api/logs?channel=xfer')
    ]);
    $('#pullLogBox').innerHTML = logHtml(pullLines, '（暂无拉取日志）');
    $('#deployLogBox').innerHTML = logHtml(deployLines, '（暂无下发日志）');
    $('#xferLogBox').innerHTML = logHtml(xferLines, '（暂无 FTP/SFTP 日志）');
    ['pullLogBox', 'deployLogBox', 'xferLogBox'].forEach(id => {
      const el = $('#' + id);
      el.scrollTop = el.scrollHeight;
    });
  } catch (e) {
    ['pullLogBox', 'deployLogBox', 'xferLogBox'].forEach(id => {
      $('#' + id).innerHTML = esc('获取日志失败：' + e.message);
    });
  }
}

/* PING_JS_PLACEHOLDER */
/* BATCH_JS_PLACEHOLDER */
loadDashboard();
setInterval(() => {
  if (!$('#logs').classList.contains('hidden')) loadLogs();
}, 3000);
</script>
</body></html>"""

# 配置查看模块的页面片段独立放在 web/show_ui.py，这里只做占位符替换，
# 不往主页面里堆逻辑（模块与配置下发相互独立）
from .show_ui import SHOW_NAV, SHOW_BODY
from .ping_ui import PING_JS
from .batchpwd_ui import BATCH_NAV, BATCH_BODY, BATCH_JS

STATIC_HTML = (STATIC_HTML.replace("<!--SHOW_NAV-->", SHOW_NAV)
               .replace("<!--SHOW_BODY-->", SHOW_BODY)
               .replace("<!--BATCH_NAV-->", BATCH_NAV)
               .replace("<!--BATCH_BODY-->", BATCH_BODY)
               .replace("/* BATCH_JS_PLACEHOLDER */", BATCH_JS)
               .replace("/* PING_JS_PLACEHOLDER */", PING_JS))