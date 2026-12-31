"""Allowlisted public diagnostics; never return raw logs, names, URLs or packets."""
import ast
import json
from pathlib import Path
import re
import shlex
import socket
import struct
import subprocess
import time

INSTALL_UNITS = ('ssh', 'nginx', 'x-ui', 'mtr-backend', 'AdGuardHome', 'fail2ban',
                 'apt-daily.timer', 'apt-daily-upgrade.timer', 'certbot.timer')
AGH_DIAGNOSTIC_UNITS = ('AdGuardHome', 'nginx', 'x-ui')
UNIT_STATES = 'active|inactive|activating|deactivating|reloading|failed|maintenance|refreshing|unknown'


def check_reset_time(previous, current):
    """The panel records its traffic reset scheduler run at startup and every 15 minutes."""
    assert re.fullmatch(r'[1-9][0-9]{12}', previous) and re.fullmatch(r'[1-9][0-9]{12}', current), \
        'Expected trafficResetsRunAt in Unix milliseconds'
    assert int(previous) <= int(current) <= time.time_ns() // 1_000_000, 'Invalid trafficResetsRunAt progression'


def wait_awg_client(process, panel_log, tag, socks, timeout):
    # SOCKS can accept before the panel registers the embedded outbound.
    # The client's private log records registration after SetStack.
    deadline = time.monotonic()+timeout
    marker = f'started embedded outbound {tag} '.encode()
    while True:
        assert process.poll() is None, 'AWG consumer exited before readiness'
        registered = panel_log.is_file() and marker in panel_log.read_bytes()
        if registered:
            try:
                with socket.create_connection(('127.0.0.1',socks),timeout=.3):
                    return
            except OSError:
                pass
        if time.monotonic() >= deadline:
            raise AssertionError('AWG consumer SOCKS readiness deadline' if registered
                                 else 'AWG outbound registration deadline')
        time.sleep(.05)


def require_listener(listing, role, protocol, port, pid, address=None):
    """Only the fixed role and category may escape the private guest."""
    kind = 'Unix' if protocol == 'u_str' else protocol.upper()
    lines = [line for line in listing.splitlines() if line.startswith(protocol+' ') and
             (port in line.split() if kind == 'Unix' else
              len(line.split()) > 4 and line.split()[4].rsplit(':',1)[-1] == str(port))]
    assert lines, f'{role} {kind} listener missing'
    if role in ('WS', 'gRPC'):
        assert len(lines) == 1, f'{role} {kind} listener count'
    if address:
        lines = [line for line in lines if line.split()[4] == f'{address}:{port}']
        assert lines, f'{role} {kind} listener address'
    assert any(f'pid={pid},' in line for line in lines), f'{role} {kind} listener owner'


def agh_listener_diagnostics(metadata_path):
    try:
        metadata = json.loads(Path(metadata_path).read_text())
        web, dns = metadata['web_port'], metadata['dns_port']
        if all(type(port) is int and 0 < port <= 65535 for port in (web, dns)):
            yield f'Expected ports AdGuardHome web tcp/{web}, DNS udp/{dns}, nginx tcp/443'
    except (OSError, ValueError, KeyError, TypeError):
        pass
    for unit in AGH_DIAGNOSTIC_UNITS:
        try:
            result = subprocess.run(['systemctl', 'is-active', unit], capture_output=True, text=True, errors='replace', timeout=3)
            state = result.stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            state = 'unknown'
        yield f'{unit} is-active='+ (state if re.fullmatch(UNIT_STATES, state) else 'unknown')
    try:
        listeners = subprocess.check_output(['ss', '-H', '-lntu'], stderr=subprocess.DEVNULL, text=True, errors='replace', timeout=3)
    except (OSError, subprocess.SubprocessError):
        yield 'Listening ports unavailable'
        return
    ports = set()
    for line in listeners.splitlines():
        fields = line.split()
        if len(fields) >= 5 and fields[0] in ('tcp', 'udp'):
            port = fields[4].rsplit(':', 1)[-1]
            if re.fullmatch('[0-9]{1,5}', port) and 0 < int(port) <= 65535:
                ports.add((fields[0], int(port)))
    yield 'Listening ports '+ (', '.join(f'{protocol}/{port}' for protocol, port in sorted(ports)) or 'none')


def public_service_diagnostics(output):
    """Accept only fixed unit names/states and protocol/port pairs from guest output."""
    units = '|'.join(map(re.escape, INSTALL_UNITS))
    agh_units = '|'.join(AGH_DIAGNOSTIC_UNITS)
    port = r'(?:tcp|udp)/[0-9]{1,5}'
    readiness = (r'(?:x-ui process|Xray child process|TCP/UDP listener enumeration|'
                 r'AdGuard Home (?:process|listener metadata)|XHTTP Unix socket missing or wrong type|'
                 r'(?:WS|gRPC|AWG|Hysteria2|REALITY|AGH HTTP|AGH DNS|XHTTP) (?:TCP|UDP|Unix) '
                 r'listener (?:missing|owner|count|address|enumeration))')
    pattern = (rf'CI service: (readiness {readiness}|is-active check failed for (?:{units})|'
               rf'(?:{agh_units}) is-active=(?:{UNIT_STATES})|'
               rf'Listening ports (?:unavailable|none|{port}(?:, {port})*)|'
               r'Expected ports AdGuardHome web tcp/[0-9]{1,5}, DNS udp/[0-9]{1,5}, nginx tcp/443)')
    for line in output.decode(errors='replace').splitlines():
        match = re.fullmatch(pattern, line)
        if match:
            yield match[1]


def agh_operation_failure(output):
    match = re.search(
        rb'^CI AGH operation failure: '
        rb'(enable-stopped|enable-first|enable-repeat|restore-historical|enable-after-restore|signed-updated-health)'
        rb' (-?[0-9]{1,3}|timeout)\r?$', output, re.M,
    )
    if match:
        return match[1].decode(), None if match[2] == b'timeout' else int(match[2])
    return None


def awg_transfer_failure(output):
    match = re.search(
        rb'^CI AWG transfer failure: curl=(-?[0-9]{1,3}) bytes=([0-9]{1,8})'
        rb' expected=([0-9]{1,8}) client-alive=([01])\r?$', output, re.M,
    )
    if match:
        status, received, expected, running = map(int, match.groups())
        evidence = dict(curl_exit=status, body_bytes=received, expected_bytes=expected, client_alive=bool(running))
        context = re.search(
            rb'^CI AWG context: (standalone|before-domains|historical-agh|enabled-agh|signed-agh)'
            rb' socks=(connected|incomplete|unknown) http=(000|[1-5][0-9]{2})'
            rb' origin=(ok|failed) owner=(ok|failed|unknown) client-xray=(running|missing|unknown)\r?$',
            output, re.M,
        )
        if context:
            restore, socks, http, origin, owner, client = (part.decode() for part in context.groups())
            evidence.update(restore=restore, socks=socks, http_status=int(http), origin=origin,
                            owner=owner, client_xray=client)
        return evidence
    return None


def update_recovery_evidence(output):
    faults = rb'(candidate|nginx|start|kill|certbot|idle-after-start)'
    phases = rb'before-journal|prepared|draining|switching|start_intent|compare_target|rollback|target_retained|old_ready|verified|committed'
    frame = rb'(?:managed|database|resources|update)\.py:[0-9]{1,6}'
    evidence = {}
    for kind, pattern in ((b'journal', rb'(?:'+phases+rb')'),
                          (b'trace', frame+rb'(?:,'+frame+rb'){0,5}'),
                          (b'exit', rb'-?[0-9]{1,3}'),
                          (b'reason', rb'(?:xray-rejected|sqlite-not-open|other)')):
        prefix = rb'^CI Update '+kind+b' '+faults+rb': ('+pattern+rb')\r?$'
        for fault, value in re.findall(prefix, output, re.M):
            evidence.setdefault(fault.decode(), {})[kind.decode()] = value.decode()
    return evidence


# Only these labels leave the guest. Backup diagnostics can contain paths
# and other private data, including in an otherwise useful error message.
BACKUP_FAILURES = {
    'lock': 'Another stack operation|existing Backup utility|Unsafe operation lock',
    'pending': 'Unfinished Change Domains|Resume client restore',
    'missing': 'Required managed path is missing',
    'agh-exec': 'AGH ExecStart|AGH unique ExecStart|AGH service',
    'agh-route': 'AdGuard Home nginx state',
    'agh-config': 'Partial AdGuard Home|AdGuard Home configuration/service',
    'policy': 'Unknown initial|Cannot determine whether|Cannot save initial service',
    'timer': 'Cannot .*certbot.timer|Certbot renewal is running',
    'journal': 'Cannot save .* state|Cannot record Backup service recovery',
    'space': 'Insufficient space|No space left',
    'sqlite': 'quick_check',
    'panel-stop': 'Cannot stop x-ui|x-ui is in a transitional',
    'panel-start': r'Cannot return x-ui|Cannot restore x-ui after Backup\.',
    'agh-stop': 'Cannot stop AdGuard|AdGuard Home service state is transitional',
    'agh-start': r'Cannot recover AdGuard|Cannot restore AdGuardHome after Backup\.',
    'snapshot': 'Collecting consistent runtime snapshot',
    'collect': 'Collecting managed configuration',
    'compress': 'Compressing and verifying',
    'preflight': 'Backup preflight',
}


def backup_failure_labels(error):
    return [label for label, pattern in BACKUP_FAILURES.items() if re.search(pattern, error)]


def restore_failure(text):
    stages = {
        'Restore preflight': 'preflight',
        'Установка нужных программ / Installing required packages': 'packages',
        'Проверка архива / Checking the archive': 'archive',
        'Stopping services and restoring managed state': 'replace',
        'Restoring saved service states': 'startup',
        'Final checks': 'health',
    }
    seen = re.findall(r'^==> (.+)$', text, re.M)
    stage = stages.get(seen[-1], 'unknown') if seen else 'manager'
    causes = (
        ('retained-lineage', 'Target Certbot lineage has no project ownership:'),
        ('live-hook', 'Unowned target project deploy-hook.'),
        ('certbot-account', 'Invalid/conflicting managed Certbot account metadata.'),
        ('certbot-renewal', 'Certbot renewal is running or its state is unknown.'),
        ('staged-core', 'Staged core validation failed;'),
        ('snapshot-copy', 'Cannot copy rollback state:'),
        ('snapshot-sync', 'Cannot synchronize the snapshot of the current installation.'),
        ('nginx-config', 'nginx -t failed; nginx was not started.'),
        ('panel-listener', 'Restored localhost panel listener is missing or has an unexpected owner'),
        ('service-health', 'Restore failed mandatory health checks;'),
    )
    reason = next((label for label, message in causes if message in text), 'unknown')
    return stage, reason


PANEL_RESTORE_EVENTS = {
    'panel-start': 'Started x-ui.service',
    'panel-stop': 'Stopping x-ui.service',
    'panel-exit': 'x-ui.service: Main process exited',
    'panel-start-limit': 'x-ui.service: Start request repeated too quickly',
    'panel-web-listener': 'Web server running HTTP',
    'sqlite-lock': 'database is locked',
    'panel-db-error': 'Error initializing database:',
    'panel-web-error': 'Error starting web server:',
    'panel-sub-error': 'Error starting sub server:',
    'certbot-start': 'Starting certbot.service',
}


def panel_restore_events(output):
    events = []
    first = None
    for line in output.splitlines():
        try:
            entry = json.loads(line)
            timestamp = int(entry['__MONOTONIC_TIMESTAMP'])
            message = entry['MESSAGE']
        except (ValueError, KeyError, TypeError):
            continue
        if not isinstance(message, str):
            continue
        for event, marker in PANEL_RESTORE_EVENTS.items():
            if marker in message:
                if first is None:
                    first = timestamp
                events.append((event, (timestamp - first) // 1000))
                break
    return events[-24:]


def update_base_failure(output):
    """Classify known installer messages without publishing the private log."""
    lines = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', output).splitlines()
    if any(re.fullmatch(r'Stable 3X-UI v[0-9]+\.[0-9]+\.[0-9]+ is unavailable\.', line) for line in lines):
        return 'upstream_release_metadata'
    for reason, message in (
        ('release_archive_download', 'Failed to download the 3X-UI release or checksum.'),
        ('release_archive_integrity', '3X-UI release checksum verification failed.'),
        ('project_source_mismatch', 'Installer differs from selected source revision; download a matching installer and retry.'),
        ('release_preflight', 'Release preflight failed; existing deployment was not removed.'),
        ('base_os', 'Base OS preflight failed; existing deployment was not removed.'),
    ):
        if message in lines:
            return reason
    return 'unknown'


# The guest and the public report share the same fixed names. The last
# pattern in each group handles failures with no recognised message.
EARLY_INSTALL_STAGES = {
    'stage_base_os': 'Base OS preflight failed',
    'stage_release': 'Release preflight failed',
    'stage_ports': 'Internal TCP port probe failed|No free distinct internal TCP port',
    'stage_cover': 'Cover site preparation failed',
    'stage_awg': 'AmneziaWG preflight failed',
    'stage_features': 'Feature preparation stopped',
    'stage_acme': 'Certbot is required to check|Cannot resolve the ACME account',
    'stage_cdn': 'XHTTP CDN preflight failed',
    'stage_os_upgrade': 'OS preparation failed',
    'stage_dns': 'DNS preparation failed',
    'stage_cleanup': 'Cannot clean AdGuard Home|Previous deployment cleanup failed',
    'stage_unknown': '',
}
EARLY_INSTALL_ERRORS = {
    'error_dns': r'Initial libc DNS resolution failed|curl: \([56]\)|Temporary failure resolving',
    'error_connect': r'curl: \(7\)',
    'error_tls': r'curl: \((35|60|77)\)',
    'error_timeout': r'curl: \(28\)|timed out',
    'error_http_5xx': r'curl: \(22\).*error: 5\d\d\b',
    'error_http_4xx': r'curl: \(22\).*error: 4\d\d\b',
    'error_transfer': r'curl: \(\d+\)|Failed to download the 3X-UI release',
    'error_source': 'Installer differs from selected source revision',
    'error_backup_helper': 'Backup helper protocol verification failed|Backup tool failed validation|Failed to install the backup tool',
    'error_archive': 'release checksum verification failed|Invalid 3X-UI release archive',
    'error_apt': 'APT list refresh failed|Failed to fetch|dpkg: error|no installation candidate',
    'error_unknown': '',
}


def early_install_flags(log):
    return {next(name for name, pattern in group.items() if re.search(pattern, log)): True
            for group in (EARLY_INSTALL_STAGES, EARLY_INSTALL_ERRORS)}


VISION_STAGES = {
    'rendering ACME configuration':'rendering_acme',
    'activating ACME configuration':'activating_acme',
    'validating ACME nginx configuration':'validating_nginx',
    'reloading ACME nginx':'reloading_nginx',
    'issuing/checking Vision certificate':'certificate',
    'installing Vision renewal hook':'renewal_hook',
    'configuring Vision inbound/nginx/HTTPS':'configuring_inbound',
}

DOT_RESTORE_PACKAGE_ERRORS = {
    'apt_404': r'\b404\s+Not Found\b',
    'apt_failed_to_fetch': r'\bFailed to fetch\b',
    'apt_unable_to_locate': r'\bUnable to locate package\b',
    'apt_lock_held': r'Could not get lock|Unable to acquire.*lock|lock.*held by process',
    'dpkg_error': r'dpkg: error|dpkg returned an error code|Errors were encountered while processing:',
    'timeout': r'\btimed out\b|\btime[- ]?out\b|\bdeadline exceeded\b',
}


def dot_restore_package_counts(log):
    """Count matching lines per class. A line can match more than one class."""
    lines = log.splitlines()
    counts = {}
    for key, regex in DOT_RESTORE_PACKAGE_ERRORS.items():
        pattern = re.compile(regex, re.I)
        counts[key] = sum(bool(pattern.search(line)) for line in lines)
    return counts


def dot_restore_package_report(output):
    keys = ('restore_exit_code', *DOT_RESTORE_PACKAGE_ERRORS)
    match = re.search(rb'^DoT Restore package diagnostics: (-?[0-9]{1,3})' +
                      rb' ([0-9]{1,9})' * (len(keys) - 1) + rb'\r?$', output, re.M)
    return dict(zip(keys, map(int, match.groups()))) if match else None


def api_restart_probe(root):
    """Observe the existing curl request; preserve its bytes, options and exit."""
    directory = root/'api-probe'; directory.mkdir(mode=0o700, exist_ok=True)
    metrics = '%output{>>'+str(root/'api-restarts.metrics')+'}%{exitcode} %{http_code} %{time_total} %{time_connect} %{time_appconnect} %{time_starttransfer}\n'
    wrapper = directory/'curl'
    wrapper.write_text('#!/bin/bash\nif [[ ${!#} == */panel/api/server/restartXrayService ]]; then\n'
                       '  exec /usr/bin/curl "$@" --write-out '+shlex.quote(metrics)+'\nfi\nexec /usr/bin/curl "$@"\n')
    wrapper.chmod(0o700)
    return directory


def api_restart_metrics(text):
    result = []
    for line in text.splitlines():
        if not re.fullmatch(r'[0-9]{1,3} [0-9]{3}(?: [0-9]{1,3}\.[0-9]{6}){4}', line): continue
        code, status, *times = line.split()
        if int(code) > 99 or (int(status) != 0 and not 100 <= int(status) <= 599): continue
        result.append(dict(zip(('curl_exit','http_status','seconds','connect_seconds','tls_seconds','first_byte_seconds'),
                               (int(code),int(status),*map(float,times)))))
    return result


def api_restart_nginx_errors(text):
    categories = {'limiting requests':'rate_limit', 'connect() failed':'backend_connect',
                  'upstream timed out':'backend_timeout', 'upstream prematurely closed connection':'backend_closed',
                  'recv() failed':'backend_receive', 'access forbidden by rule':'access_rule'}
    return sorted({category for line in text.splitlines() if '/panel/api/server/restartXrayService' in line
                   for phrase, category in categories.items() if phrase in line})


def vision_failure(log):
    matches = re.findall(r'Vision failed during ([^\n]+?) \(exit ([0-9]{1,3})\): rollback=([^\s]+)', log)
    if not matches: return None
    stage, code, rollback = matches[-1]
    return {'stage':VISION_STAGES.get(stage, 'unknown'), 'exit_code':int(code),
            'rollback':rollback if rollback in ('failed_rolled_back','failed_unverified') else 'unknown'}


def vision_detail(log, source):
    """Preserve the helper's public failure category, never its API/command data."""
    public={node.value for node in ast.walk(ast.parse(source)) if isinstance(node,ast.Constant) and isinstance(node.value,str)}
    matches=re.findall(r'^Vision failed during ([^:\r\n]+): ([^\r\n]+?); rollback=(failed_rolled_back|failed_unverified)(?:;|\r?$)',log,re.M)
    for stage,reason,rollback in reversed(matches):
        if stage not in public:continue
        safe=reason in public or reason in ('ValueError','TypeError','KeyError','JSONDecodeError','TimeoutError','RuntimeError') or bool(re.fullmatch(
            r'(?:(?:curl|nginx|systemctl|command) exited with -?[0-9]{1,3}(?: \((?:connection refused/unavailable|HTTP error response|request timed out|TLS handshake failed|empty response|connection receive failed|certificate verification failed)\))?|command timed out|OS error \(errno (?:[0-9]{1,3}|None)\))',reason))
        return dict(stage=stage,reason=reason if safe else 'unknown',rollback=rollback)
    return None


def domain_failure_log(output):
    match = re.search(rb'^CI Change Domains failure log: (domains-[123]\.private\.log)\r?$', output, re.M)
    return match[1].decode() if match else None


def domain_failure(log, source):
    matches=re.findall(r'Change Domains failed during ([^\r\n:]+): ([^\r\n]+)',log)
    if not matches:
        # The manager can exit before it launches the Python helper.
        if ('Cannot prepare trusted Change Domains helpers' in log or
                'Не удалось подготовить доверенные компоненты смены доменов' in log):
            reason=next(name for name,pattern in EARLY_INSTALL_ERRORS.items() if re.search(pattern,log))
            return {'stage':'preparing_helpers','reason':reason}
        return None
    stage,reason=matches[-1]
    stages=('preflight','validating installed layout','recognizing managed configuration','checking target domains',
            'planning scoped changes','checking original stack','checking original nginx','checking original certificates','checking stack after Backup',
            'creating full Backup v3','preparing certificates','validating complete candidate nginx',
            'switching','verifying new stack','recovering prepared operation','recovering switching operation','recovering committed operation')
    # Only exact messages already public in the checked-out helper may leave
    # the private guest; arbitrary command/API bodies never become diagnostics.
    public={node.value for node in ast.walk(ast.parse(source)) if isinstance(node,ast.Constant) and isinstance(node.value,str)}
    formats=(r'Managed (?:hook|lineage|health|adguard|amneziawg|render-hook) check failed \(exit -?[0-9]{1,3}\)\.',
             r'command failed \(exit -?[0-9]{1,3}\)',
             r'Required local component is missing/inaccessible \(errno (?:[0-9]{1,3}|None)\)\.')
    safe=reason in public or any(re.fullmatch(pattern,reason) for pattern in formats)
    return {'stage':stage.replace(' ','_') if stage in stages else 'unknown','reason':reason if safe else 'unknown'}


def dns_metrics(data, ident):
    metrics = {'response_length':len(data), 'rcode':None, 'transaction_id_match':data[:2] == ident,
               'answer_records':0, 'expected_a':False, 'parse_valid':False}
    try:
        if len(data) < 12: return metrics
        _, flags, qd, an, ns, ar = struct.unpack('!6H', data[:12])
        metrics.update(rcode=flags & 15, answer_records=an)
        def name(offset):
            seen = set()
            end = None
            while True:
                if offset in seen or offset >= len(data): raise ValueError('Invalid DNS name')
                seen.add(offset)
                size = data[offset]
                if size & 0xc0 == 0xc0:
                    if offset+1 >= len(data): raise ValueError('Truncated DNS pointer')
                    pointer = ((size & 63) << 8) | data[offset+1]
                    if pointer >= offset: raise ValueError('Invalid DNS pointer')
                    if end is None: end = offset+2
                    offset = pointer
                elif size & 0xc0 or size > 63: raise ValueError('Invalid label')
                elif size == 0: return end if end is not None else offset+1
                else:
                    offset += size+1
        offset = 12
        for _ in range(qd): offset = name(offset)+4
        for index in range(an+ns+ar):
            offset = name(offset)
            kind, cls, _, length = struct.unpack('!HHIH', data[offset:offset+10])
            offset += 10
            if offset+length > len(data): raise ValueError('Truncated record')
            if index < an and kind == 1 and cls == 1 and length == 4 and data[offset:offset+4] == bytes([203,0,113,7]):
                metrics['expected_a'] = True
            offset += length
        metrics['parse_valid'] = offset == len(data) and bool(flags & 0x8000) and not bool(flags & 0x0200)
    except (ValueError, IndexError, struct.error): pass
    return metrics


def validate_dns(data, ident, probe, elapsed):
    if probe not in ('native_udp','doh_get','doh_post','dot'): raise ValueError('Unknown DNS probe')
    metrics = {'probe':probe, **dns_metrics(data, ident), 'elapsed_seconds':round(elapsed, 3)}
    if not (metrics['parse_valid'] and metrics['transaction_id_match'] and metrics['rcode'] == 0
            and metrics['answer_records'] >= 1 and metrics['expected_a']):
        raise AssertionError(json.dumps(metrics, sort_keys=True))
    return metrics


def probe_dns(probe, ident, fetch, publish):
    if probe not in ('native_udp','doh_get','doh_post'): raise ValueError('Unknown DNS probe')
    started = time.monotonic()
    try:
        data = fetch()
    except Exception:
        metrics = {'probe':probe, **dns_metrics(b'', ident),
                   'elapsed_seconds':round(time.monotonic()-started, 3), 'transport_error':True}
        publish(metrics)
        raise AssertionError(json.dumps(metrics, sort_keys=True)) from None
    try:
        metrics = validate_dns(data, ident, probe, time.monotonic()-started)
    except AssertionError as error:
        publish(json.loads(str(error)))
        raise
    publish(metrics)
    return metrics
