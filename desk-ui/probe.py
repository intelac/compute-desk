"""The only network peer of the backend: the local demo fixprobe MCP."""
import http.client
import json


class ProbeError(Exception):
    pass


class ToolFailure(ProbeError):
    """The endpoint explicitly refused the call (e.g. HarnessRig.on: logged off)."""


def call(name, arguments):
    # Direct HTTP: never follow redirects, consult proxy env vars, or retry a POST.
    conn = http.client.HTTPConnection('127.0.0.1', 18199, timeout=3)
    try:
        body = {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                'params': {'name': name, 'arguments': arguments}}
        conn.request('POST', '/mcp', json.dumps(body, allow_nan=False),
                     {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'})
        response = conn.getresponse()
        if response.status != 200:
            raise ProbeError(f'fixprobe HTTP {response.status}')
        payload = json.load(response)
        result = payload.get('result')
        if 'error' in payload or not isinstance(result, dict):
            raise ProbeError(f'fixprobe RPC error: {payload.get("error")}')
        if result.get('isError') is True:
            raise ToolFailure(result.get('content', [{}])[0].get('text', 'Tool failed.'))
        if result.get('isError') is not False:
            raise ProbeError('Missing tool outcome.')
        if not isinstance(result.get('structuredContent', {}), dict):
            raise ProbeError('Invalid structuredContent.')
        return result
    except (OSError, http.client.HTTPException, ValueError, KeyError, IndexError, TypeError, AttributeError) as e:
        raise ProbeError(f'fixprobe unavailable or invalid reply: {e}') from e
    finally:
        conn.close()


def traffic(request, side):
    result = request('harness_traffic', {'side': side})
    data = result.get('structuredContent', {})
    if not data and result.get('content') == [{'type': 'text', 'text': f'nothing on the {side} side yet'}]:
        return []
    if data.get('side') != side or not isinstance(data.get('messages'), list):
        raise ProbeError(f'missing {side} traffic')
    rows = data['messages']
    if any(not isinstance(r, dict) or not isinstance(r.get('at'), int)
           or not isinstance(r.get('raw'), str) or not r['raw'].endswith('\x01')
           or r.get('direction') not in ('out', 'in')
           for r in rows):
        raise ProbeError(f'invalid {side} traffic')
    return rows
