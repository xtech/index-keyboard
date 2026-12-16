"""Run with python3 preview/desktop.py. Open the printed URL and stop with Ctrl+C."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets

from gi.repository import Gio, GLib


def desktop_bpm(bus):
    """Return one playing MPRIS player's tempo, or zero when none is playing."""
    def call(name, path, interface, method, args=None):
        return bus.call_sync(name, path, interface, method, args, None,
                             Gio.DBusCallFlags.NO_AUTO_START, 350, None).get_child_value(0)

    def prop(name, key):
        args = GLib.Variant('(ss)', ('org.mpris.MediaPlayer2.Player', key))
        return call(name, '/org/mpris/MediaPlayer2', 'org.freedesktop.DBus.Properties',
                    'Get', args).get_variant()

    try:
        names = call('org.freedesktop.DBus', '/org/freedesktop/DBus',
                     'org.freedesktop.DBus', 'ListNames').unpack()
    except GLib.Error:
        return 0
    for name in sorted(names):
        if not name.startswith('org.mpris.MediaPlayer2.'):
            continue
        try:
            if prop(name, 'PlaybackStatus').unpack() != 'Playing':
                continue
        except GLib.Error:
            continue  # The player may have quit since ListNames.
        try:
            metadata = prop(name, 'Metadata')
            if metadata.get_type_string() == 'a{sv}':
                value = metadata.lookup_value('xesam:audioBPM', None)
                if value is not None:
                    bpm = float(value.unpack())
                    if 40 <= bpm <= 240:
                        return round(bpm)
        except (GLib.Error, TypeError, ValueError, OverflowError):
            pass
        return 108
    return 0


# This control exists only on the opt-in page. Manual playback takes priority.
BRIDGE = """
<label style="display:flex;align-items:center;gap:6px;margin-top:12px;font-size:13px">
  <input type="checkbox" id="desktop-sync" checked> Follow desktop music
</label>
<script>
window.addEventListener('DOMContentLoaded',()=>{
  const sync=document.getElementById('desktop-sync');
  function detach(){
    sync.checked=false;
    if(Pip.state().source==='host') Pip.music(false);
  }
  sync.onchange=()=>{if(!sync.checked)detach()};
  sync.onkeydown=e=>{if(e.key===' ')e.stopPropagation()};
  for(const id of ['play','demo','file','nap','pause']){
    document.getElementById(id).addEventListener(id==='file'?'change':'click',()=>sync.checked=false);
  }
  async function poll(){
    if(sync.checked){
      try{
        const response=await fetch('state',{cache:'no-store',redirect:'error'});
        if(!response.ok)throw Error();
        const bpm=await response.json();
        if(sync.checked){
          const {source,bpm:current}=Pip.state();
          if(bpm && (source!=='host'||current!==bpm))Pip.music(true,bpm);
          if(!bpm && source==='host')Pip.music(false);
        }
      }catch{
        detach();
        sync.disabled=true;
        sync.parentElement.lastChild.textContent=' Desktop bridge disconnected';
        return;
      }
    }
    setTimeout(poll,800);
  }
  poll();
});
</script>
"""


def serve(read_bpm):
    route = '/' + secrets.token_urlsafe(24) + '/'
    html = Path(__file__).with_name('index.html').read_text(encoding='utf-8')
    page = html.replace('</section>', BRIDGE + '</section>', 1).encode()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Never log the private URL or client-supplied paths.

        def do_GET(self):
            if self.headers.get('Host') != host:
                return self.send_error(404)
            if self.path == route:
                kind, body = 'text/html; charset=utf-8', page
            elif self.path == route + 'state':
                kind, body = 'application/json', json.dumps(read_bpm()).encode()
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
            self.send_header('Content-Security-Policy',
                             "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                             "connect-src 'self'; media-src blob:; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    host = f'127.0.0.1:{server.server_port}'
    return server, 'http://' + host + route


if __name__ == '__main__':
    try:
        connection = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    except GLib.Error:
        raise SystemExit('Pip needs a Linux desktop session with D-Bus.') from None
    httpd, url = serve(lambda: desktop_bpm(connection))
    with httpd:
        print(f'Open {url} in a browser. Press Ctrl+C to stop.', flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
