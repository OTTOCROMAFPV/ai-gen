// App per Mac: una finestra sola che apre la pagina già impacchettata, senza browser e senza internet.
const { app, BrowserWindow, Menu, protocol, session, shell } = require('electron'), fs = require('fs'), path = require('path');
const CASA = 'app://studio/';
protocol.registerSchemesAsPrivileged([{ scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true } }]); // indirizzo fisso: scene, foto e chiavi restano tra un avvio e l'altro
if (!app.requestSingleInstanceLock()) app.quit();
const misure = () => path.join(app.getPath('userData'), 'finestra.json');
let f = null;
function apri() {
  let m = { width: 1440, height: 900 }; try { m = { ...m, ...JSON.parse(fs.readFileSync(misure(), 'utf8')) }; } catch { }
  f = new BrowserWindow({ ...m, minWidth: 900, minHeight: 600, title: 'Studio AI copia', backgroundColor: '#000000', show: false, webPreferences: { sandbox: true, contextIsolation: true, nodeIntegration: false, spellcheck: false } });
  f.once('ready-to-show', () => f.show()); f.on('close', () => { try { fs.writeFileSync(misure(), JSON.stringify(f.getNormalBounds())); } catch { } }); f.on('closed', () => f = null);
  const fuori = u => { if (/^https:\/\//.test(u)) shell.openExternal(u); };
  f.webContents.setWindowOpenHandler(({ url }) => { fuori(url); return { action: 'deny' }; });
  f.webContents.on('will-navigate', (e, u) => { if (!u.startsWith(CASA)) { e.preventDefault(); fuori(u); } });
  f.loadURL(CASA);
}
app.whenReady().then(() => {
  protocol.handle('app', r => new URL(r.url).pathname === '/' ? new Response(fs.readFileSync(path.join(__dirname, 'index.html')), { headers: { 'content-type': 'text/html; charset=utf-8' } }) : new Response('', { status: 404 }));
  session.defaultSession.setPermissionRequestHandler((_, p, ok) => ok(p === 'clipboard-sanitized-write' || p === 'fullscreen'));
  Menu.setApplicationMenu(Menu.buildFromTemplate([
    { label: 'Studio AI copia', submenu: [{ role: 'about', label: 'Informazioni' }, { type: 'separator' }, { role: 'hide', label: 'Nascondi' }, { role: 'hideOthers', label: 'Nascondi altre' }, { type: 'separator' }, { role: 'quit', label: 'Esci' }] },
    { label: 'Modifica', submenu: [{ role: 'cut', label: 'Taglia' }, { role: 'copy', label: 'Copia' }, { role: 'paste', label: 'Incolla' }, { role: 'selectAll', label: 'Seleziona tutto' }] }, // Cmd+Z resta all'app: annulla le modifiche alla scena
    { label: 'Vista', submenu: [{ role: 'zoomIn', label: 'Ingrandisci' }, { role: 'zoomOut', label: 'Riduci' }, { role: 'resetZoom', label: 'Dimensione reale' }, { type: 'separator' }, { role: 'togglefullscreen', label: 'Schermo intero' }] },
    { role: 'windowMenu', label: 'Finestra' }
  ]));
  apri(); app.on('activate', () => { if (!f) apri(); });
});
app.on('second-instance', () => { if (f) { if (f.isMinimized()) f.restore(); f.focus(); } });
app.on('window-all-closed', () => app.quit());
