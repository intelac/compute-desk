#!/usr/bin/env python3
"""Serve the local-only Compute Desk screen. One polling worker, independent of tabs."""
import datetime
import json
import os
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import probe
from orders import Blotter, contracts, ticket
from venue import Venue
from stream import MessageStream

HOST, PORT = '127.0.0.1', 8282
AUTHORITY = f'{HOST}:{PORT}'
ORIGIN = 'http://' + AUTHORITY
STATIC = Path(__file__).resolve().parent
ASSETS = {'/': ('index.html', 'text/html'), '/desk.css': ('desk.css', 'text/css'),
          '/desk.js': ('desk.js', 'text/javascript'), '/stream.mjs': ('stream.mjs', 'text/javascript')}


class Desk:
    def __init__(self, request=probe.call):
        self.request = request
        self.venue = Venue(request)
        self.blotter = Blotter()
        self.stream = MessageStream()
        self.lock = threading.Lock()
        self.sessions = {}
        self.checked = 0
        self.last_market_count = None
        self.baselined = False
        self.warning = 'Connecting to fixprobe…'

    def poll(self):
        # Captures use the local fixprobe host's epoch milliseconds. Take a lower
        # bound on both traffic read times, not a cursor from the status call.
        read_start_ms = time.time_ns() // 1_000_000
        sessions = {}
        windows = {}
        counts = {}
        warnings = []
        try:
            result = self.request('harness_status', {})
            sides = result.get('structuredContent', {}).get('sides')
            if not isinstance(sides, list):
                raise probe.ProbeError('Missing probe status.')
            for row in sides:
                if not isinstance(row, dict) or row.get('endpoint') not in ('client', 'market'):
                    continue
                if type(row.get('loggedOn')) is bool:
                    sessions[row['endpoint']] = row['loggedOn']
                if type(row.get('messages')) is int:
                    counts[row['endpoint']] = row['messages']
            count = counts.get('market')
            checked = time.monotonic()
            if sessions.get('market') is True:
                if self.last_market_count is not None and count is not None and count < self.last_market_count:
                    self.venue.interrupt('Market counter reset: skipped retained traffic.')
                self.last_market_count = count
                windows['market'] = probe.traffic(self.request, 'market')
                self.venue.observe(windows['market'])
            else:
                self.venue.interrupt('Market session went offline; retained orders are not replayed.')
        except probe.ProbeError as e:
            self.venue.interrupt('Market observation interrupted; skipped traffic will not be executed.')
            warnings.append(str(e))
        if sessions.get('client') is True:
            try:
                windows['client'] = probe.traffic(self.request, 'client')
                with self.lock:
                    self.blotter.observe(windows['client'])
            except probe.ProbeError as e:
                # A broken blotter feed disables the ticket, not the market cursor.
                warnings.append(str(e))
        with self.lock:
            self.stream.observe(windows, counts, read_start_ms)
            self.sessions = sessions
            self.checked = checked if sessions else 0
            self.baselined = self.venue.previous is not None and not self.venue.reconciling and not warnings
            self.warning = ' '.join(filter(None, [*warnings, self.venue.notice]))

    def run(self):
        while True:
            self.poll()
            time.sleep(0.35)

    def state(self):
        with self.lock:
            fresh = time.monotonic() - self.checked < 5
            sides = {k: self.sessions.get(k) if fresh else None for k in ('client', 'market')}
            return dict(sides=sides, ready=self.baselined and all(v is True for v in sides.values()),
                        warning=self.warning, orders=self.blotter.newest(), messages=self.stream.newest(),
                        pid=os.getpid())


def local(headers, peer, mutation=False):
    return (peer == HOST and headers.get_all('Host') == [AUTHORITY] and
            (not mutation or (headers.get_all('Origin') == [ORIGIN] and
                              headers.get('Sec-Fetch-Site', 'same-origin') == 'same-origin')))


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def reply(self, code, body, mime='application/json'):
        if mime == 'application/json':
            body = json.dumps(body, allow_nan=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not local(self.headers, self.client_address[0]):
            return self.reply(403, {'error': 'Local UI only.'})
        if self.path in ASSETS:
            name, mime = ASSETS[self.path]
            return self.reply(200, (STATIC / name).read_bytes(), mime)
        state = self.server.desk.state()
        if self.path == '/ready':
            return self.reply(200 if state['ready'] else 503, state['pid'])
        if self.path == '/api/state':
            state['contracts'] = contracts(datetime.date.today())
            return self.reply(200, state)
        self.reply(404, {'error': 'Not found.'})

    def do_POST(self):
        if not local(self.headers, self.client_address[0], mutation=True):
            return self.reply(403, {'error': 'Submit through the local ticket.'})
        if self.path != '/api/orders':
            return self.reply(404, {'error': 'Not found.'})
        if self.headers.get_content_type() != 'application/json':
            return self.reply(415, {'error': 'Expected JSON.'})
        try:
            if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length', [])) != 1:
                raise ValueError('Expected one content length.')
            length = int(self.headers['Content-Length'])
            if not 0 < length <= 2048:
                raise ValueError('Invalid ticket size.')
            args = ticket(json.loads(self.rfile.read(length)))
        except (ValueError, RecursionError) as e:
            return self.reply(400, {'error': str(e)})
        desk = self.server.desk
        if not desk.state()['ready']:
            return self.reply(503, {'error': 'Ticket not sent: waiting for sessions and market baseline.'})
        cl = 'UI-' + uuid.uuid4().hex
        try:
            desk.request('harness_send_order', dict(args, clOrdId=cl))
        except probe.ProbeError as e:
            return self.reply(502, {'clOrdId': cl, 'error': f'Send unconfirmed; check blotter before resubmitting: {e}'})
        self.reply(202, {'clOrdId': cl})

    def log_request(self, code='-', size='-'):
        if self.command != 'GET' or code not in (200, 503):
            super().log_request(code, size)


if __name__ == '__main__':
    # Claim the port before starting any venue activity. A second worker must fail closed.
    with ThreadingHTTPServer((HOST, PORT), Handler) as server:
        server.desk = Desk()
        threading.Thread(target=server.desk.run, name='market-observer', daemon=True).start()
        server.serve_forever()
