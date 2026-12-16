"""Run python3 preview/test_desktop.py. No desktop session or player needed."""

from http.client import HTTPConnection
from threading import Thread
import unittest
from urllib.parse import urlsplit

from desktop import desktop_bpm, serve, Gio, GLib


class FakeBus:
    def __init__(self):
        self.status = 'Playing'
        self.tempo = 127
        self.player = 'org.mpris.MediaPlayer2.privatePlayer'

    def call_sync(self, name, path, interface, method, args, reply, flags, timeout, cancel):
        assert flags == Gio.DBusCallFlags.NO_AUTO_START
        if method == 'ListNames':
            return GLib.Variant('(as)', (['other.app', self.player],))
        assert method == 'Get' and name == self.player
        if args.unpack()[1] == 'PlaybackStatus':
            return GLib.Variant('(v)', (GLib.Variant('s', self.status),))
        metadata = {'xesam:title': GLib.Variant('s', 'Private track')}
        if self.tempo is not None:
            metadata['xesam:audioBPM'] = GLib.Variant('i', self.tempo)
        return GLib.Variant('(v)', (GLib.Variant('a{sv}', metadata),))


class DesktopTest(unittest.TestCase):
    def test_player(self):
        bus = FakeBus()
        self.assertEqual(desktop_bpm(bus), 127)
        for bus.tempo in (None, 0, 999):
            self.assertEqual(desktop_bpm(bus), 108)
        for bus.status in ('Paused', 'Stopped'):
            self.assertEqual(desktop_bpm(bus), 0)

    def test_local_routes(self):
        bus = FakeBus()
        server, url = serve(lambda: desktop_bpm(bus))
        target = urlsplit(url)
        self.addCleanup(server.server_close)
        Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        self.assertEqual(server.server_address[0], '127.0.0.1')
        self.assertGreaterEqual(len(target.path), 34)

        def get(path, status, **headers):
            client = HTTPConnection(target.netloc, timeout=2)
            self.addCleanup(client.close)
            client.request('GET', path, headers=headers)
            response = client.getresponse()
            self.assertEqual(response.status, status)
            return response.read()

        self.assertIn(b'desktop-sync', get(target.path, 200))
        self.assertEqual(get(target.path+'state', 200), b'127')
        bus.status = 'Paused'
        self.assertEqual(get(target.path+'state', 200), b'0')
        for path in ('/', '/state', target.path+'index.html', target.path+'../desktop.py'):
            get(path, 404)
        get(target.path+'state', 404, Host='example.org')


if __name__ == '__main__':
    unittest.main()
