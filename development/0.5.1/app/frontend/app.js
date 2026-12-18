'use strict';
function applyDisplay() {
  try {
    const theme = localStorage.getItem('kitchen.theme');
    const size = localStorage.getItem('kitchen.size');
    document.documentElement.dataset.theme = ['light','dark','contrast'].includes(theme) ? theme :
      matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    if(['100','125','150','200'].includes(size)) document.documentElement.style.fontSize=size+'%';
  } catch {}
}
applyDisplay();
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',applyDisplay);
const $ = id => document.getElementById(id);
const text = (id, value) => { $(id).textContent = value ?? 'Unknown'; };
const time = iso => iso ? new Date(iso).toLocaleString() : 'Never';
const ping = ok => ok == null ? 'Unknown' : ok ? 'Ping replied' : 'No ping reply';
const nav = [...document.querySelectorAll('nav [data-view]')];
const fields = ['mqtt_host', 'mqtt_port', 'mqtt_topic_prefix'];
let view = 'overview', dirty = false, refreshing = null, retry = false;
let logs = [], clearedAt = 0;

function message(value, kind = 'warn') {
  $('banner').className = value ? `banner ${kind}` : 'hidden';
  text('banner', value);
}

async function api(path, body, timeout = 6000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const response = await fetch('/api/' + path, {
      signal: controller.signal, cache: 'no-store',
      ...(body === undefined ? {} : {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(body)
      })
    });
    if (response.redirected || [401,403].includes(response.status))
      throw Error('Sign in again through Umbrel.');
    if (!response.headers.get('content-type')?.includes('application/json'))
      throw Error(`Expected JSON from ${path} (HTTP ${response.status}). Check the Umbrel gateway.`);
    const result = await response.json();
    if (!response.ok) throw Error(`${path} (${response.status}): ${result.error || 'Request failed'}`);
    return result;
  } catch (error) {
    if (controller.signal.aborted) throw Error(`${path} timed out.`);
    if (error instanceof TypeError) throw Error('Cannot reach the local service.');
    throw error;
  } finally { clearTimeout(timer); }
}

function renderDevices(devices, scan) {
  const find = type => devices.find(d => d.adapter_type === type && d.ip) ||
    devices.find(d => d.adapter_type === type);
  const kettle = find('ikettle_v3');
  for (const [id, device] of Object.entries({
    coffee: find('smarter_coffee_v2'), fridgecam: find('fridgecam'), kettle
  })) {
    text(`${id}-ip`, device?.ip ? 'Saved privately' : 'Unknown');
    text(`${id}-mac`, device?.mac ? 'Saved privately' : 'Unknown');
    text(`stat-${id}`, device?.ip ? ping(device.last_reachable) : 'Unidentified');
    text(`stat-${id}-meta`, device?.ip ? 'Address saved' : 'No confirmed LAN address');
    if (id !== 'kettle') {
      $(`${id}-led`).value = 'No observation';
      text(`${id}-provisioning`, 'Unknown');
      $(`view-${id}`).querySelector('.panel-header p').textContent =
        device?.ip ? 'Saved address • enrollment unknown' : 'No confirmed LAN address';
    }
  }
  text('hero-name', kettle?.name || 'iKettle');
  text('hero-model', [kettle?.model].filter(Boolean).join(' · '));
  text('hero-last-seen', time(kettle?.last_seen));
  text('hero-latency', kettle?.last_latency_ms == null ? '—' : `${kettle.last_latency_ms.toFixed(1)} ms`);
  for (const id of ['hero-status','kettle-ping']) {
    text(id, ping(kettle?.last_reachable));
    $(id).className = kettle?.last_reachable == null ? 'muted' : kettle.last_reachable ? 'good' : 'bad';
  }
  const results = [...(scan.known_ip_results || [])];
  for (const service of scan.services || []) {
    if (!results.some(r => r.ip === service.ip)) results.push(service);
  }
  const probe = (ip, port) => results.find(r => r.ip === ip)?.port_probes?.find(p => p.port === port);
  const state = p => !p ? 'Not checked' : p.open ? 'TCP connected' : 'No TCP connection';
  for (const port of [80,443,2081,8080]) text(`kettle-${port}`, state(probe(kettle?.ip, port)));
  text('bridge-status', 'No service configured');
  text('ha-status', 'No service configured');
  if (scan.scanned_at) text('scan-results', [time(scan.scanned_at), ...results.map(r =>
    `Host ${r.confidence || 'UNIDENTIFIED'} · ${r.classification_reason || ''} · ${ping(r.ping?.reachable)} · ${r.mac ? 'Hardware address seen' : 'Unknown hardware'} · ` +
    (r.port_probes || []).map(p => `${p.port}: ${state(p)}`).join(', '))].join('\n'));
}

function renderSubnet(scan) {
  if (!scan.scanned_at) return;
  text('subnet-scan-results', [
    `Local subnet · ${time(scan.scanned_at)} · ${scan.alive_count} replies`,
    ...scan.alive_hosts.map(h => `Host ${h.confidence || 'UNIDENTIFIED'} · ${h.classification_reason || ''}`),
    ...scan.open_port_findings.map(f => `Port ${f.port} · ${f.hint || 'Open'}`)
  ].join('\n'));
}

async function loadLogs(devices) {
  const details = await Promise.all(devices.map(d => api('devices/' + encodeURIComponent(d.device_id))));
  logs = details.flatMap(d => d.observations.map(o => ({
    time:o.observed_at,  reachable:o.reachable, latency:o.latency_ms
  }))).filter(o => Date.parse(o.time) > clearedAt).sort((a,b) => b.time.localeCompare(a.time));
  text('logs-content', logs.map(o =>
    `${time(o.time)} · ${ping(o.reachable)} · ${o.latency ?? '—'} ms`
  ).join('\n') || 'No new observations.');
}

async function refresh() {
  if (refreshing) await refreshing;
  if (!refreshing) refreshing = load().finally(() => { refreshing = null; });
  return refreshing;
}

async function load() {
  try {
    const status = await api('status');
    if(status.service!=='smarter-reborn' || !status.version) throw Error('Unexpected service response.');
    text('service-pill','Service online');
    $('service-pill').className = 'pill good';
    text('stat-service','Online');
    text('stat-service-meta',`Poll every ${status.poll_seconds}s`);
    text('stat-devices',status.device_count);
    text('stat-scan',time(status.last_scan_at));
    text('stat-mqtt',status.mqtt.enabled ? status.mqtt.connected ? 'Connected' : 'Disconnected' : 'Off');
     text('version',status.version);
     text('build-id',status.build_id);
    if (['overview','ikettle','coffee','fridgecam','discovery','live-logs'].includes(view)) {
      try {
        const [inventory,scans]=await Promise.all([api('devices'),api('scan')]);
        renderDevices(inventory.devices,scans.last_scan);
        if(view==='live-logs') await loadLogs(inventory.devices);
      } catch(e) {
        message(`Device records unavailable. Previous results may be stale. ${e.message}`,'bad');
        retry=true;
        return;
      }
    }
    if (view === 'discovery') renderSubnet((await api('scan/subnet')).last_subnet_scan);
    if (view === 'settings' && !dirty) {
      const {settings} = await api('settings');
      if (!dirty) {
        text('settings-mqtt',settings.host_configured ? 'Configured privately' : 'Off');
        text('settings-mqtt-port',settings.mqtt_port);
        for (const key of fields) {
          $(key).value = settings[key];
          $(key).disabled = settings.env_overrides[key] || (key !== 'mqtt_topic_prefix' && settings.broker_locked);
        }
        $('mqtt-fields').disabled = false;
      }
    }
    if (['recovery-centre','openblinkup','electric-imp'].includes(view)) {
      const info = await api('blinkup/info');
      text('led-reference',info.led_diagnostics.map(l => `${l.pattern}: ${l.meaning}`).join('\n'));
      text('imp-model','Module revision unknown');
    }
    if (retry) message('');
    retry = false;
  } catch (e) {
    retry = true;
    text('service-pill','Refresh failed');
    $('service-pill').className = 'pill bad';
    text('stat-service','Unavailable');
    message(`${e.message} Previous results may be stale. Retrying automatically.`, 'bad');
  }
}

function select(name) {
  view = name;
  for (const button of nav) {
    const selected = button.dataset.view === name;
    button.classList.toggle('active',selected);
    button.setAttribute('aria-pressed',String(selected));
    if (selected) text('view-title',button.textContent);
  }
  document.querySelectorAll('.view').forEach(panel => panel.classList.toggle('active',panel.id === `view-${name}`));
  text('view-subtitle','Smarter Reborn · Read-only appliance monitoring');
  message('');
  refresh();
}
for (const button of nav) button.onclick = () => {
  select(button.dataset.view);
  history.replaceState(null,'','#'+button.dataset.view);
  $('view-title').focus({preventScroll:true});
};

function action(id, task) {
  $(id).onclick = async event => {
    event.preventDefault();
    $(id).disabled = true;
    message('Working…');
    try { message(await task(), 'good'); }
    catch (e) { message(e.message, 'bad'); }
    finally { $(id).disabled = false; }
  };
}

$('refresh-btn').onclick = refresh;
for (const id of ['scan-btn','scan-btn-2','recovery-diag-btn',
                  'coffee-scan-btn','fridgecam-scan-btn','kettle-scan-btn']) {
  action(id, async () => {
    const key=id.split('-')[0];
    const adapter={coffee:'smarter_coffee_v2',fridgecam:'fridgecam',kettle:'ikettle_v3'}[key];
    if(adapter && !(await api('devices')).devices.some(d=>d.adapter_type===adapter && d.ip))
      throw Error('No address saved for this appliance. Verify a current router lease in Device setup first.');
    const {scan} = await api('scan',{},25000);
    if(!scan.known_ip_results.length) throw Error('No saved addresses were checked. Review Device setup.');
    await refresh();
    return `Checked ${scan.known_ip_results.length} known addresses. See Network Discovery for results. Unidentified devices remain unknown.`;
  });
}
action('subnet-scan-btn', async () => {
  const {scan} = await api('scan/subnet',{},45000);
  renderSubnet(scan);
  return `${scan.alive_count} hosts replied. Confirm identities separately.`;
});
for (const id of ['coffee','fridgecam']) {
  $(`${id}-blinkup-btn`).onclick = () => select('recovery-centre');
}
action('blinkup-test-btn', async () => {
  const info = await api('blinkup/info');
  const adapters = await api('adapters');
  if (!info.led_diagnostics.length || info.can_generate_enrollment_tokens !== false ||
      !adapters.adapters.length || adapters.adapters.some(a => a.capabilities.local_control))
    throw Error('Check BlinkUp guidance and adapter permissions.');
  text('blinkup-tests','LED reference and read-only adapter checks passed');
  return 'Local software checks passed. Optical compatibility remains unknown.';
});
async function publicChecks() {
  const {checks} = await api('cloud',{},12000);
  for (const [id,result] of Object.entries(checks)) if($(`cloud-${id}`)) text(`cloud-${id}`,result);
  text('imp-cloud',checks['imp-status'] || 'Unknown');
  return 'Public endpoint checks finished.';
}
action('cloud-diag-btn',publicChecks);
action('imp-diag-btn',publicChecks);
action('ha-install-btn', () => 'Back up Home Assistant, then copy custom_components/smarter_reborn into its custom_components directory. Review the component before enabling it.');
action('ha-rollback-btn', () => 'Disable the integration in Home Assistant and restore your previous component backup. No changes were made here.');
$('logs-clear-btn').onclick = () => {
  clearedAt = Date.now(); logs = []; text('logs-content','Display cleared. Stored observations preserved.');
};
$('logs-export-btn').onclick = () => {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(logs,null,2)],{type:'application/json'}));
  a.download = 'smarter-observations.json'; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href),1000);
};
$('mqtt-form').oninput = () => { dirty = true; };
$('mqtt-form').onsubmit = async event => {
  event.preventDefault();
  const changes = Object.fromEntries(fields.filter(k => !$(k).disabled).map(k => [k,$(k).value]));
  if (!changes.mqtt_host) delete changes.mqtt_host;
  if (changes.mqtt_host === 'OFF') changes.mqtt_host = '';
  $('mqtt-fields').disabled = true;
  try {
    await api('settings',changes);
    dirty = false;
    await refresh();
    if (!retry) message('MQTT settings saved.', 'good');
  } catch (e) { message(e.message,'bad'); }
  finally { $('mqtt-fields').disabled = false; }
};
select(nav.some(b=>b.dataset.view===location.hash.slice(1))?location.hash.slice(1):'overview');
setInterval(refresh,10000);
