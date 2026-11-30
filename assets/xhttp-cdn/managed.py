# 3X-UI AUTO NGINX - https://github.com/xPROMSx/3x-ui-auto-nginx
# Copyright (C) 2026 xPROMSx contributors
# Material added by xPROMSx contributors is licensed GPL-3.0-only; inherited material keeps its authors' rights (see THIRD_PARTY_NOTICES.md).
# Additional attribution terms (GPL-3.0 section 7) apply to material added by xPROMSx contributors: see docs/NOTICE.md

"""Fresh-install-only, disabled packet-up profile; CDN services remain user-owned."""
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


PARAMETERS = {
    'mode': 'packet-up', 'xPaddingBytes': '100-1000', 'xPaddingObfsMode': True,
    'xPaddingKey': '_dc', 'xPaddingHeader': 'X-Cache',
    'xPaddingPlacement': 'queryInHeader', 'xPaddingMethod': 'tokenish',
    'uplinkDataPlacement': 'cookie', 'uplinkDataKey': 'edge_data',
    'scMaxEachPostBytes': '2048', 'uplinkHTTPMethod': 'GET',
    'scMaxBufferedPosts': 30, 'scStreamUpServerSecs': '20-80',
    'serverMaxHeaderBytes': 0, 'noSSEHeader': False, 'noGRPCHeader': False,
    'enableXmux': False,
    'sessionIDPlacement': '', 'sessionIDKey': '', 'sessionIDTable': '',
    'sessionIDLength': '', 'seqPlacement': '', 'seqKey': '',
    'scMinPostsIntervalMs': '', 'uplinkChunkSize': 0,
}


def validate_endpoint(port, path):
    if not 1024 <= port <= 65535 or not re.fullmatch(r'/[A-Za-z0-9]{10,64}/cookie', path):
        raise ValueError('Invalid XHTTP CDN endpoint')


def inbound(port, path, flag, keys):
    validate_endpoint(port, path)
    return dict(enable=False, listen='127.0.0.1', port=port, protocol='vless',
                remark=flag+' xhttp CDN', tag=f'inbound-{port}',
                settings=dict(clients=[], encryption=keys['encryption'], decryption=keys['decryption']),
                streamSettings=dict(network='xhttp', security='none',
                                    xhttpSettings=dict(path=path, host='', headers={}, **PARAMETERS)),
                sniffing=dict(enabled=True, destOverride=['http', 'tls', 'quic', 'fakedns'], routeOnly=False))


def nginx(port, path):
    validate_endpoint(port, path)
    # Xray normalizes its base path with a terminal slash before session URLs.
    # Preserve that slash and the entire URI, query and Cookie upstream.
    return f'''# Managed by 3x-ui Auto Nginx: XHTTP CDN
location = {path} {{
    access_log off;
    return 307 {path}/$is_args$args;
}}
location ^~ {path}/ {{
    access_log off;
    proxy_pass http://127.0.0.1:{port};
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header Connection "";
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_buffering off;
    proxy_request_buffering off;
    proxy_cache off;
    proxy_read_timeout 3600s;
    proxy_send_timeout 3600s;
    add_header Cache-Control "no-store, no-transform" always;
}}
'''


def run(*args):
    subprocess.run(args, check=True, capture_output=True, timeout=30)


def new_vless_keys(panel):
    auths = panel.request('panel/api/server/getNewVlessEnc')['obj']['auths']
    matches = [item for item in auths if isinstance(item, dict) and item.get('id') == 'mlkem768']
    if len(matches) != 1 or any(
            not isinstance(matches[0].get(key), str) or
            not re.fullmatch(r'mlkem768x25519plus\.native\.[^.]+\.[^.]+', matches[0][key])
            for key in ('encryption', 'decryption')):
        raise ValueError('VLESS encryption key generation failed')
    return {key: matches[0][key] for key in ('encryption', 'decryption')}


def configure(panel, domain, port, path, flag, snippet):
    snippet = Path(snippet)
    if snippet.exists() or snippet.is_symlink():
        raise ValueError('Existing XHTTP CDN snippet; preserved')
    tag = f'inbound-{port}'
    try:
        validate_endpoint(port, path)
        previous = panel.request('panel/api/inbounds/list')['obj']
    except Exception:
        return 'failed_unchanged'
    if any(r['tag'] == tag or r['port'] == port for r in previous):
        raise ValueError('Conflicting XHTTP CDN endpoint')
    iid = None
    try:
        expected = inbound(port, path, flag, new_vless_keys(panel))
        row = panel.request('panel/api/inbounds/add', expected)['obj']; iid = row['id']
        if any(row.get(k) != expected[k] for k in ('enable', 'listen', 'port', 'protocol', 'tag', 'streamSettings')):
            raise ValueError('Unexpected XHTTP CDN API configuration')
        hosts = panel.request('panel/api/hosts/add', dict(inboundIds=[iid], remark='xhttp CDN',
                      hosts=[domain], port=443, security='tls', fingerprint='firefox',
                      alpn=[], sni=domain, hostHeader=''))['obj']
        expected_host = dict(inboundId=iid, address=domain, port=443, security='tls',
                             fingerprint='firefox', alpn=[], sni=domain, hostHeader='')
        if (len(hosts) != 1 or any(hosts[0].get(k) != value for k, value in expected_host.items()) or
                not re.fullmatch(r'[a-z0-9]{16}', hosts[0].get('groupId', ''))):
            raise ValueError('Unexpected XHTTP CDN Host configuration')
        with snippet.open('x') as output:
            os.chmod(snippet, 0o600)
            output.write(nginx(port, path))
        run('nginx', '-t'); run('systemctl', 'reload', 'nginx')
        # Disabled inbound does not require an Xray restart or become a client target.
        return 'configured'
    except Exception:
        try:
            rows = panel.request('panel/api/inbounds/list')['obj']
            owned = [r for r in rows if r['tag'] == tag and r['id'] not in {p['id'] for p in previous}]
            if len(owned) > 1: raise ValueError('Ambiguous XHTTP CDN creation')
            for row in owned:
                if any(row.get(k) != expected[k] for k in ('enable', 'listen', 'port', 'protocol', 'tag', 'settings', 'streamSettings')):
                    raise ValueError('XHTTP CDN ownership changed')
                panel.request('panel/api/inbounds/del/'+str(row['id']), {})
            if snippet.exists():
                if snippet.is_symlink() or snippet.read_text() != nginx(port, path):
                    raise ValueError('XHTTP CDN snippet ownership changed')
                snippet.unlink()
            run('nginx', '-t'); run('systemctl', 'reload', 'nginx')
            run('systemctl', 'is-active', '--quiet', 'x-ui')
            if any(r['tag'] == tag for r in panel.request('panel/api/inbounds/list')['obj']):
                raise ValueError('XHTTP CDN rollback did not remove inbound')
            return 'failed_rolled_back'
        except Exception:
            return 'failed_unverified'


def main():
    helper, domain, panel_path, port, path, flag = sys.argv[1:]
    spec = importlib.util.spec_from_file_location('panel_api', helper)
    api = importlib.util.module_from_spec(spec); spec.loader.exec_module(api)
    username, password = sys.stdin.read().split('\0', 1)
    with tempfile.TemporaryDirectory(prefix='xui-cdn-') as directory:
        os.chmod(directory, 0o700)
        try:
            panel = api.Panel(f'https://{domain}/{panel_path}/', username, password, directory,
                              ['--resolve', f'{domain}:443:127.0.0.1'])
        except Exception:
            print('failed_unchanged')
            return 1
        status = configure(panel, domain, int(port), path, flag,
                           '/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf')
        print(status)
        return 0 if status == 'configured' else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        print('failed_unverified')
        sys.exit(1)
