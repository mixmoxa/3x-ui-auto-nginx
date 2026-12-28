"""Supplied cover resources and scoped one-time publication; no live services."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'assets/cover-sites'

def helper():
    spec=importlib.util.spec_from_file_location('covers',SOURCE/'managed.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

class CoverResources(unittest.TestCase):
    def test_all_supplied_variants_and_local_resources(self):
        result=subprocess.run(['python3',str(SOURCE/'tools/test_variants.py')],capture_output=True,text=True,timeout=572)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout.count('432 combinations'),6)

    def test_fixed_variants_of_every_template(self):
        content=subprocess.run(['python3',str(SOURCE/'tools/test_content.py')],capture_output=True,text=True,timeout=120)
        self.assertEqual(content.returncode,0,content.stderr)
        self.assertIn('PASS: 12 builds',content.stdout)
        tracked=subprocess.check_output(['git','-c','safe.directory='+str(ROOT),'ls-files','assets/cover-sites'],cwd=ROOT,text=True)
        self.assertNotIn('__pycache__',tracked);self.assertNotIn('.pyc',tracked)
        self.assertEqual(set(p.name for p in (SOURCE/'templates').iterdir()),{'A1','A2','A3','B1','B2','B3'})

    def test_vision_accepts_only_legacy_and_new_static_roots(self):
        from test_integrated_features import helper as feature
        vision=feature('vision')
        with tempfile.TemporaryDirectory() as directory:
            site=Path(directory)/'vision.conf';acme=Path(directory)/'vision-acme.conf'
            acme.write_text(vision.acme_config('vision.example',False))
            for root in ('/var/www/html','/var/www/html/cover-vision'):
                site.write_text(vision.fallback_config('vision.example',12345,root))
                self.assertEqual(vision.nginx_artifact_domain(site,acme),'vision.example')
                if root == '/var/www/html':
                    self.assertNotIn('absolute_redirect',site.read_text())
                else:
                    # Backups made before relative redirects keep their exact known layout.
                    site.write_text(site.read_text().replace('    absolute_redirect off;\n',''))
                    self.assertEqual(vision.nginx_artifact_domain(site,acme),'vision.example')
            site.write_text(vision.fallback_config('vision.example',12345,'/var/www/html/cover-vision').replace(
                'absolute_redirect off;','absolute_redirect on;'))
            with self.assertRaises(ValueError):vision.nginx_artifact_domain(site,acme)
            site.write_text(vision.fallback_config('vision.example',12345,'/srv/foreign'))
            with self.assertRaises(ValueError):vision.nginx_artifact_domain(site,acme)

    def test_archive_delivery_is_pinned_and_rejects_links_and_wrong_tree(self):
        from test_personal_xhttp import function
        import io, tarfile
        sha='a'*40
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);archive=root/'source.tar.gz';log=root/'urls';marker=root/'executed'
            def bundle(kind):
                with tarfile.open(archive,'w:gz') as out:
                    prefix='3x-ui-auto-nginx-'+('b'*40 if kind=='wrong-tree' else sha)+'/assets/cover-sites/'
                    if kind != 'missing-core':
                        out.add(ROOT/'assets/inbounds/managed.py',arcname=prefix.replace('cover-sites/','inbounds/managed.py'))
                    for name in ('backup/x-ui-backup.sh','clash/clash.yaml','diagnostics/index.html',
                                 'diagnostics/librespeed/speedtest.js','diagnostics/librespeed/speedtest_worker.js',
                                 'diagnostics/mtr-backend.py','adguard/managed.sh'):
                        if kind == 'missing' and name.endswith('speedtest.js'): continue
                        if kind == 'no-entry' and name.endswith('mtr-backend.py'):
                            item=tarfile.TarInfo(prefix.replace('cover-sites/', name))
                            item.size=4
                            out.addfile(item,io.BytesIO(b'pass'))
                            continue
                        if name.startswith('adguard/') and kind != 'agh': continue
                        if name.endswith('mtr-backend.py') and kind == 'broken':
                            item=tarfile.TarInfo(prefix.replace('cover-sites/', name))
                            item.size=1
                            out.addfile(item, io.BytesIO(b'!'))
                            continue
                        out.add(ROOT/'assets'/name,arcname=prefix.replace('cover-sites/',name))
                    for relative in ('managed.py','tools/generate.py','tools/check.py','data/variants.json'):
                        name=prefix+relative
                        if kind=='escape' and relative=='managed.py':name=prefix+'../../outside'
                        item=tarfile.TarInfo(name)
                        data=("from pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode() if relative=='managed.py' else b'{}'
                        if kind=='symlink' and relative=='managed.py':
                            item.type=tarfile.SYMTYPE;item.linkname='/etc/passwd';out.addfile(item)
                        else:item.size=len(data);out.addfile(item,io.BytesIO(data))
            script=function('preflight_cover_sites')+'''
backup_helper_compatible() { bash -n "$1"; }
pin_project_source() { PROJECT_SOURCE_SHA=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa; PROJECT_REF=$PROJECT_SOURCE_SHA; }
curl() { printf '%s\n' "$*" > "$URL_LOG"; cp "$FIXTURE_ARCHIVE" "${@: -1}"; }
preflight_cover_sites
'''
            for kind in ('valid','agh','missing-agh','symlink','escape','wrong-tree','missing-core','missing','broken','no-entry'):
                stage=root/kind;stage.mkdir();bundle(kind);marker.unlink(missing_ok=True)
                result=subprocess.run(['bash','-c',script],capture_output=True,text=True,env={**os.environ,
                    'INSTALL_AGH':'y' if 'agh' in kind else 'n','PANEL_STAGE':str(stage),'PROJECT_REF':'main','FIXTURE_ARCHIVE':str(archive),'URL_LOG':str(log)})
                self.assertEqual(result.returncode==0,kind in ('valid','agh'),result.stderr)
                self.assertEqual(marker.exists(),kind in ('valid','agh'))
                self.assertIn('/tar.gz/'+sha,log.read_text())
            self.assertFalse((root/'outside').exists())

    def test_source_pin_and_preflight_order(self):
        text=(ROOT/'x-ui-latest.sh').read_text();main=text[text.index('\nmain() {'):]
        self.assertLess(main.index('preflight_cover_sites'),main.index('clean_previous_install'))
        self.assertLess(main.index('install_fake_site'),main.index('configure_nginx'))
        self.assertIn('/tar.gz/$PROJECT_SOURCE_SHA',text)
        self.assertIn('|| pin_project_source || return 1',text)
        self.assertNotIn('assets/fake-sites/',text)

class CoverPublication(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.web=self.root/'web';self.state=self.root/'private/cover-sites.json'
        self.m=helper()

    def prepare(self,name,roles):
        path=self.root/name;self.m.prepare(path,self.state,roles);return path

    def test_role_selection_deferred_vision_idempotence_and_verified_cleanup(self):
        stage=self.prepare('base',['panel','reality']);self.m.publish(stage,self.web,self.state,['panel','reality'])
        base=self.m.read_state(self.state);before={r:self.m.tree(self.web/('cover-'+r)) for r in base}
        self.assertTrue(base['panel']['template'].startswith('A'));self.assertTrue(base['reality']['template'].startswith('B'))
        self.assertEqual(self.state.stat().st_mode&0o777,0o600);self.assertEqual(self.state.stat().st_uid,0)
        self.assertFalse((self.web/'cover-vision').exists())
        with patch.object(self.m,'module',side_effect=AssertionError('unexpected regeneration')):
            # Existing public sites are not part of Restore/Change Domains rendering.
            self.assertEqual({r:self.m.tree(self.web/('cover-'+r)) for r in base},before)
        later=self.prepare('later',['panel','reality','vision'])
        self.assertFalse((later/'cover-panel').exists());self.assertFalse((later/'cover-reality').exists())
        self.m.publish(later,self.web,self.state,['vision'])
        state=self.m.read_state(self.state);self.assertNotEqual(state['vision']['template'],state['reality']['template'])
        self.assertEqual({r:self.m.tree(self.web/('cover-'+r)) for r in base},before)
        self.m.publish(later,self.web,self.state,['vision'])
        extra=self.web/'cover-vision/independent';extra.write_text('preserve')
        with self.assertRaises(ValueError):self.m.rollback_vision(later,self.web,self.state)
        self.assertEqual(extra.read_text(),'preserve');extra.unlink()
        self.m.rollback_vision(later,self.web,self.state)
        self.assertEqual(self.m.read_state(self.state),base);self.assertFalse((self.web/'cover-vision').exists())
        for role in base:
            files=self.m.tree(self.web/('cover-'+role))
            self.assertFalse(any(name.endswith(('.py','.json')) for name in files))
            self.assertEqual(files,before[role])

    def test_interrupted_publication_recovers_core_and_vision(self):
        import signal
        for roles in (['panel','reality'], ['vision']):
            stage=self.prepare(roles[0], roles)
            def kill(*args):
                os.kill(os.getpid(),signal.SIGKILL)
            pid=os.fork()
            if not pid:
                try:
                    writer=self.m.write_state
                    def save(path, data):
                        if path == self.state: kill()
                        writer(path, data)
                    with patch.object(self.m,'write_state',save):
                        self.m.publish(stage,self.web,self.state,roles)
                finally:
                    os._exit(2)
            self.assertEqual(os.waitpid(pid,0)[1],signal.SIGKILL)
            self.m.check_paths(self.web,self.state)
            self.m.publish(stage,self.web,self.state,roles)
            for role in roles:
                self.assertEqual(self.m.tree(self.web/('cover-'+role)), self.m.tree(stage/('cover-'+role)))
        edited=self.web/'cover-vision/index.html'
        edited.write_text('independent')
        with self.assertRaises(ValueError):
            self.m.clean(self.web,self.state)
        self.assertEqual(edited.read_text(),'independent')

    def test_sigkill_between_role_renames_and_during_cleanup(self):
        import signal
        stage = self.prepare('core',['panel','reality'])
        for removing in (False,True):
            rename = Path.rename
            def interrupt(path, target):
                result = rename(path, target)
                if path.name == 'cover-panel':
                    os.kill(os.getpid(), signal.SIGKILL)
                return result
            pid = os.fork()
            if not pid:
                try:
                    with patch.object(Path, 'rename', interrupt):
                        if removing:
                            self.m.clean(self.web,self.state)
                        else:
                            self.m.publish(stage,self.web,self.state,['panel','reality'])
                finally:
                    os._exit(2)
            self.assertEqual(os.waitpid(pid,0)[1],signal.SIGKILL)
            self.m.check_paths(self.web,self.state)
            if not removing:
                self.m.publish(stage,self.web,self.state,['panel','reality'])
        self.m.clean(self.web,self.state)
        self.assertFalse(self.state.exists())
        self.assertEqual(list(self.web.iterdir()),[])

    def test_legacy_cover_sites_saved_before_removal(self):
        roles=['panel','reality','vision']
        stage=self.prepare('historical', roles)
        self.m.publish(stage,self.web,self.state,roles)
        old={role:{k:value[k] for k in ('template','variants')}
             for role,value in self.m.read_state(self.state).items()}
        self.m.write_state(self.state,old)
        extra=self.web/'cover-panel/notes'
        extra.write_text('operator')
        before={name:self.m.tree(self.web/('cover-'+name)) for name in roles}
        self.m.check_paths(self.web,self.state)
        with patch.object(self.m.shutil,'copytree',side_effect=OSError('no space')):
            with self.assertRaisesRegex(ValueError,'Cannot save'): self.m.clean(self.web,self.state)
        self.assertEqual(extra.read_text(),'operator')
        self.assertEqual(self.m.read_state(self.state),old)
        record=self.root/'cover-preserved'
        self.m.preserve_legacy(self.web,self.state,old,record)
        extra.write_text('late')
        with self.assertRaisesRegex(ValueError,'Cover changed'): self.m.clean(self.web,self.state,record)
        self.assertEqual(extra.read_text(),'late')
        extra.write_text('operator')
        import signal
        pid=os.fork()
        if not pid:
            try:
                rename=Path.rename
                def interrupt(path,destination):
                    rename(path,destination)
                    os.kill(os.getpid(),signal.SIGKILL)
                with patch.object(Path,'rename',interrupt):
                    self.m.clean(self.web,self.state,record)
            finally: os._exit(3)
        self.assertEqual(os.waitpid(pid,0)[1],signal.SIGKILL)
        saved=Path(record.read_text())
        self.assertEqual(self.m.read_state(self.state),old)
        self.assertEqual(self.m.read_state(saved/self.state.name),old)
        for name in roles:
            self.assertTrue(self.m.tree(saved/('cover-'+name))==before[name])
        self.m.clean(self.web,self.state,record)
        saved,=[p for p in self.web.parent.glob('.xui-cover-saved-*') if (p/'cover-panel').exists()]
        self.assertEqual(saved.stat().st_mode&0o777,0o700)
        for name in roles:
            self.assertEqual(self.m.tree(saved/('cover-'+name)),before[name])
        self.assertFalse(self.state.exists())
        self.assertEqual(list(self.web.iterdir()),[])
        self.m.publish(stage,self.web,self.state,roles)

    def test_mixed_roles_survive_copy_damage_and_partial_removal(self):
        roles=['panel','reality','vision']
        stage=self.prepare('mixed',roles)
        self.m.publish(stage,self.web,self.state,roles)
        data=self.m.read_state(self.state)
        for role in ('panel','vision'):
            data[role]={k:data[role][k] for k in ('template','variants')}
            (self.web/('cover-'+role)/'custom').write_text(role)
        self.m.write_state(self.state,data)
        record=self.root/'record'
        self.m.preserve_legacy(self.web,self.state,data,record)
        saved=Path(record.read_text())
        self.assertFalse((saved/'cover-reality').exists())
        before=self.m.tree(self.web)
        state=self.state.read_bytes()
        rename=Path.rename
        def damage(path, destination):
            result=rename(path,destination)
            if path==self.web/'cover-panel':
                (saved/'cover-vision/custom').unlink()
            return result
        with patch.object(Path,'rename',damage):
            with self.assertRaises(ValueError): self.m.clean(self.web,self.state,record)
        self.assertTrue(self.m.tree(self.web)==before and self.state.read_bytes()==state)
        (saved/'cover-vision/custom').write_text('vision')
        remove=shutil.rmtree
        def partial(path,*args,**kwargs):
            if (Path(path)/'cover-panel/custom').exists():
                (path/'cover-panel/custom').unlink()
                remove(path/'cover-reality')
                raise OSError('partial')
            return remove(path,*args,**kwargs)
        with patch.object(shutil,'rmtree',partial):
            with self.assertRaisesRegex(OSError,'partial'): self.m.clean(self.web,self.state,record)
        self.assertTrue(self.m.tree(self.web)==before and self.state.read_bytes()==state)
        self.m.clean(self.web,self.state,record)
        self.assertFalse(self.state.exists() or any(self.web.iterdir()))
        self.assertEqual((saved/'cover-vision/custom').read_text(),'vision')

    def test_installer_rechecks_historical_sites_before_destructive_cleanup(self):
        from certificate_fixtures import function, relocate
        from test_adguard_backup import AdGuardBackup
        from test_adguard import HELPER
        # Keep main, both stop paths, site handling, deletion and DNS EXIT
        # cleanup. Stub network operations and stop at the next install step.
        stubs = 'validate_domains select_security select_additional_connections confirm_destructive_reinstall ' \
                'select_warp_ru select_adguard select_client preflight_base_os make_port preflight_amneziawg ' \
                'preflight_integrated_features setup_swap prepare_base_os'
        shell='\n'.join(n+'() { :; }' for n in stubs.split())+r'''
msg_warn() { echo "$*" >&2; }
msg_err() { echo "$*" >&2; }
preflight_panel_release() { trap release_panel_preflight EXIT; }
ui_text() { local format=$1; shift 2; printf "$format" "$@"; }
preflight_cover_sites() { cleanup_adguard check && manage_cover_sites check; }
preflight_xhttp_cdn() {
    if [[ -e "$CDN" ]]; then
        XHTTP_CDN_PREVIOUS_SHA=$(sha256sum "$CDN" | cut -d ' ' -f1)
        VISION_PREVIOUS_DOMAIN=vision.example
        VISION_CERTIFICATE_TO_DELETE=$VISION_PREVIOUS_DOMAIN
    fi
}
prepare_system_dns() {
    cp "$ROOT/etc/resolv.conf" "$PANEL_STAGE/dns-checkpoint"
    echo prepared > "$ROOT/etc/resolv.conf"
    DNS_PREPARED=y
    case $FAULT in
        early) echo edit > "$SITE" ;;
        lost) rm -f "$(cat "$PANEL_STAGE/cover-preserved")/cover-panel/notes" ;;
        damaged) echo corrupt > "$(cat "$PANEL_STAGE/cover-preserved")/cover-panel/notes" ;;
        no-record) rm "$PANEL_STAGE/cover-preserved" ;;
        substituted) mv "$PANEL_STAGE/cover-preserved" "$PANEL_STAGE/other"
                     ln -s other "$PANEL_STAGE/cover-preserved" ;;
        new-site) mkdir -p "${SITE%/*}"; echo edit > "$SITE" ;;
    esac
}
rollback_system_dns() {
    cp "$PANEL_STAGE/dns-checkpoint" "$ROOT/etc/resolv.conf" && touch "$ROOT/rolled-back"
}
python3() {
    if [[ $1 == -I && $2 == */cover-source/managed.py ]]; then
        [[ $3 != clean || $FAULT != late ]] || echo edit > "$SITE"
        set -- "$@" --web "$ROOT/var/www/html" --state "$ROOT/etc/x-ui/cover-sites.json"
        if [[ $FAULT == space ]]; then
            shift
            command python3 -I -c 'import runpy, sys, unittest.mock
with unittest.mock.patch("shutil.copytree", side_effect=OSError(28,"no space")):
    sys.argv=sys.argv[1:]
    runpy.run_path(sys.argv[0],run_name="__main__")' "$@"
        elif [[ $3 == clean && $FAULT =~ ^(between|selection|copy-.*|delete-.*|occupied)$ ]]; then
            shift
            command python3 -I -c 'import json, os, pathlib, runpy, shutil, sys
fault=os.environ["FAULT"]
move=pathlib.Path.rename
remove=shutil.rmtree
def discard(path,*args,**kwargs):
    if fault.startswith("delete-") and (pathlib.Path(path)/"cover-panel").is_dir():
        if fault=="delete-partial":
            (path/"cover-panel"/"notes").unlink()
            remove(path/"cover-reality")
        raise OSError(5,"injected removal failure")
    return remove(path,*args,**kwargs)
shutil.rmtree=discard
def rename(path,dest):
    result=move(path,dest)
    if path.name=="cover-panel" and path.parent.name=="html":
        saved=pathlib.Path((pathlib.Path(os.environ["PANEL_STAGE"])/"cover-preserved").read_text())
        if fault=="selection":
            state=pathlib.Path(sys.argv[-1])
            data=json.loads(state.read_text())
            data["panel"]["variants"]=None
            state.write_text(json.dumps(data))
        elif fault=="between":
            (path.parent/"cover-vision"/"notes").write_text("edit")
        elif fault=="copy-selection":
            (saved/"cover-sites.json").unlink()
        elif fault=="copy-delete":
            (saved/"cover-vision"/"notes").unlink()
        elif fault in ("copy-edit","occupied"):
            (saved/"cover-panel"/"notes").write_text("changed")
            if fault=="occupied":
                path.mkdir()
                (path/"notes").write_text("independent")
    return result
pathlib.Path.rename=rename
sys.argv=sys.argv[1:]
runpy.run_path(sys.argv[0],run_name="__main__")' "$@"
        else
            command python3 "$@"
        fi
    else
        command python3 "$@"
    fi
}
systemctl() {
    if [[ $* == 'stop x-ui' && $FAULT == panel ]]; then return 1; fi
    if [[ $* == 'disable AdGuardHome' && $FAULT == agh ]]; then return 1; fi
    command systemctl "$@" || return 1
    if [[ $* == 'stop x-ui' && $FAULT == unit-late ]]; then
        cp "$ROOT/override" "$DROP"
    fi
}
certbot() { touch "$ROOT/deleted-cert"; }
install_packages() { touch "$ROOT/installing"; return 73; }
INSTALL_AGH=n INSTALL_AWG=n INSTALL_VISION=n INSTALL_XHTTP_CDN=n
main
'''
        for fault, active, optional in (('early',True,True),('late',True,True),('late',False,True),
                                        ('late',True,False),('lost',True,True),('damaged',True,True),
                                        ('no-record',True,True),('substituted',True,True),
                                        ('space',True,True),('new-site',True,False),('between',True,True),('selection',True,True),
                                        ('unit',True,True),('unit-late',True,True),
                                        ('copy-edit',True,True),('copy-delete',True,True),('copy-selection',True,True),
                                        ('occupied',True,True),('delete-before',True,True),('delete-partial',True,True),
                                        ('delete-partial',False,True),('panel',True,True),('agh',True,True),('ok',True,True)):
            with self.subTest(fault=fault,active=active,optional=optional):
                host=AdGuardBackup('runTest')
                host.setUp()
                self.addCleanup(host.doCleanups)
                f=host.fixture
                f.write('/etc/resolv.conf','original DNS')
                stage=f.root/'stage'
                web=f.path('/var/www/html')
                state=f.path('/etc/x-ui/cover-sites.json')
                roles=['panel','reality']
                cdn='/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf'
                if optional:
                    roles.append('vision')
                    host.install_fixture(active=active)
                    f.write(cdn,'old route',0o600)
                    f.write('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision','previous')
                drop=f.path('/etc/systemd/system/AdGuardHome.service.d/local.conf')
                if fault in ('unit','unit-late'):
                    host.install_override()
                    if fault=='unit-late': drop.rename(f.root/'override')
                if not active:
                    (f.root/'services.json').write_text(json.dumps({'AdGuardHome':'inactive','x-ui':'inactive'}))
                    (f.root/'enabled.json').write_text(json.dumps({'AdGuardHome':False,'x-ui':False}))
                if fault!='new-site':
                    self.m.write_state(state,{role:dict(template=code,variants=[0,0,0,0])
                                              for role,code in zip(roles,['A1','B1','B2'])})
                    for role in roles:
                        f.write('/var/www/html/cover-'+role+'/notes','admin-'+role)
                        f.write('/var/www/html/cover-'+role+'/index.html',role)
                site=web/'cover-panel/notes'
                def snapshot():
                    return {path:path.read_bytes() for name in ('etc','usr','opt','var/www/html')
                            for path in (f.root/name).rglob('*') if path.is_file() and not path.is_symlink()}
                before=snapshot()
                policies=[(f.root/name).read_bytes() for name in ('services.json','enabled.json')]
                code='\n'.join(relocate(function(name),f.root) for name in (
                    'manage_cover_sites','main','prepare_awg_reinstall','cleanup_adguard','clean_previous_install',
                    'has_managed_awg_inbound','release_panel_preflight'))
                def attempt(failure):
                    stage.mkdir()
                    (stage/'cover-source').symlink_to(SOURCE,target_is_directory=True)
                    if optional:
                        (stage/'managed-adguard.sh').write_text(relocate(HELPER,f.root))
                    return subprocess.run(['bash','-eu','-c',code+'\n'+shell],capture_output=True,text=True,timeout=18,
                        env={**f.env,'FAULT':failure,'PANEL_STAGE':str(stage),'CDN':str(f.path(cdn)),'SITE':str(site),'DROP':str(drop)})
                result=attempt(fault)
                self.assertNotEqual(result.returncode,0)
                if fault not in ('space','new-site','unit'):
                    saved,=web.parent.glob('.xui-cover-saved-*')
                    if fault=='copy-selection':
                        self.assertFalse((saved/state.name).exists())
                    else:
                        self.assertTrue((saved/state.name).read_bytes()==before[state])
                    for role in roles:
                        note=saved/('cover-'+role)/'notes'
                        if (fault,role) in (('lost','panel'),('copy-delete','vision')):
                            self.assertFalse(note.exists())
                        elif fault in ('damaged','copy-edit','occupied') and role=='panel':
                            self.assertEqual(note.read_text().strip(),'corrupt' if fault=='damaged' else 'changed')
                        else:
                            self.assertEqual(note.read_text(),'admin-'+role)
                if fault in ('unit','unit-late'):
                    self.assertIn('ExecStart',result.stderr)
                    self.assertNotIn('/bin/sleep',result.stdout+result.stderr)
                    if fault=='unit-late':
                        before[drop]=(f.root/'override').read_bytes()
                self.assertEqual((f.root/'rolled-back').exists(),fault not in ('space','unit'),result.stderr)
                self.assertEqual((f.root/'installing').exists(),fault=='ok',result.stderr)
                if fault=='ok':
                    self.assertTrue((f.root/'deleted-cert').exists())
                    self.assertFalse(site.exists() or state.exists() or f.path(cdn).exists() or f.path('/opt/AdGuardHome').exists())
                    continue
                if fault in ('early','late','new-site'): before[site]=b'edit\n'
                if fault=='between': before[web/'cover-vision/notes']=b'edit'
                if fault=='selection':
                    changed=json.loads(before[state])
                    changed['panel']['variants']=None
                    before[state]=json.dumps(changed).encode()
                if fault=='occupied':
                    retired,=[p for p in web.parent.glob('.xui-cover-*') if 'saved' not in p.name]
                    self.assertIn(str(retired),result.stderr)
                    self.assertIn(str(web/'cover-panel'),result.stderr)
                    self.assertEqual((retired/'cover-panel/notes').read_bytes(),before[site])
                    before[site]=b'independent'
                    del before[site.parent/'index.html']
                if fault in ('unit','early','lost','damaged','space','substituted','no-record','new-site'):
                    self.assertFalse(any(c[0]=='systemctl' and c[1] in ('stop','disable') for c in f.commands()))
                if not active:
                    self.assertFalse(any(c[:2]==['systemctl','start'] for c in f.commands()))
                self.assertFalse((f.root/'deleted-cert').exists())
                self.assertTrue(before==snapshot(),'Old deployment files changed')
                self.assertEqual([json.loads((f.root/name).read_text()) for name in ('services.json','enabled.json')],
                                 [json.loads(value) for value in policies])
                if fault.startswith('delete-'):
                    self.assertIn('injected removal failure',result.stderr)
                    if fault=='delete-partial':
                        self.assertIn('Retained files:',result.stderr)
                if active and fault in ('copy-delete','delete-partial'):
                    # A new staging directory must leave the original evidence in place.
                    evidence=self.m.tree(saved)
                    self.assertTrue(any(c[:3]==['systemctl','start','x-ui'] for c in f.commands()))
                    retry=attempt('ok')
                    self.assertTrue((f.root/'installing').exists(),retry.stderr)
                    self.assertTrue(self.m.tree(saved)==evidence)
                    self.assertFalse(state.exists() or site.exists() or f.path(cdn).exists())

    def test_saved_selection_reproduces_every_public_file(self):
        roles = ['panel', 'reality']
        original = self.prepare('first', roles)
        self.m.publish(original, self.web, self.state, roles)
        selection = self.state.read_bytes()
        with patch.object(self.m, 'choose_selection', side_effect=AssertionError('new choice')):
            replay = self.root/'replay'
            self.m.prepare(replay, self.state, roles, from_saved=True)
        self.assertEqual(self.state.read_bytes(), selection)
        for role in roles:
            self.assertEqual(self.m.tree(replay/('cover-'+role)), self.m.tree(original/('cover-'+role)))

    def test_public_root_is_searchable_with_private_caller_umask(self):
        stage=self.prepare('private-umask',['panel','reality'])
        previous=os.umask(0o077)
        try:self.m.publish(stage,self.web,self.state,['panel','reality'])
        finally:os.umask(previous)
        self.assertEqual(self.web.stat().st_mode&0o777,0o755)
        self.assertEqual(self.state.stat().st_mode&0o777,0o600)
        for role in ('panel','reality'):
            site=self.web/('cover-'+role)
            self.assertEqual(site.stat().st_mode&0o777,0o755)
            self.assertEqual((site/'index.html').stat().st_mode&0o777,0o644)

    def test_foreign_paths_symlinks_and_failed_publication_preserve_data(self):
        stage=self.prepare('base',['panel','reality'])
        self.web.mkdir();outside=self.root/'foreign';outside.mkdir();(outside/'important').write_text('keep')
        (self.web/'cover-panel').symlink_to(outside,target_is_directory=True)
        with self.assertRaises(ValueError):self.m.publish(stage,self.web,self.state,['panel','reality'])
        (self.web/'cover-panel').unlink();(self.web/'cover-panel').mkdir();(self.web/'cover-panel/foreign').write_text('keep')
        with self.assertRaises(ValueError):self.m.check_paths(self.web,self.state)
        self.assertEqual((self.web/'cover-panel/foreign').read_text(),'keep')
        shutil.rmtree(self.web/'cover-panel')
        with patch.object(self.m,'write_state',side_effect=OSError('injected state failure')):
            with self.assertRaises(OSError):self.m.publish(stage,self.web,self.state,['panel','reality'])
        self.assertFalse((self.web/'cover-panel').exists());self.assertFalse((self.web/'cover-reality').exists())
        self.assertEqual((outside/'important').read_text(),'keep')
        generator=self.m.module('generate');checker=self.m.module('check')
        with patch.object(generator,'generate',side_effect=OSError('injected generator failure')), patch.object(self.m,'module',side_effect=[generator,checker]):
            with self.assertRaises(OSError):self.prepare('failed',['panel','reality'])
        self.assertFalse(self.state.exists())

    def test_new_sites_backup_restore_preserves_bytes_and_selection(self):
        from test_personal_backup import PersonalBackup, relocated
        for vision,rate_limit in ((False,True),(True,True),(True,False)):
            with self.subTest(vision=vision,rate_limit=rate_limit):
                fixture=PersonalBackup('runTest');fixture.setUp()
                try:
                    if vision:fixture.seed_vision()
                    stage=self.root/('stage-'+str(vision)+'-'+str(rate_limit));web=fixture.path('/var/www/html');state=fixture.path('/etc/x-ui/cover-sites.json')
                    roles=['panel','reality']+(['vision'] if vision else [])
                    self.m.prepare(stage,state,roles);self.m.publish(stage,web,state,roles)
                    if rate_limit:
                        fixture.seed_cover_rate(vision=vision)
                    else:
                        from test_integrated_features import helper as feature
                        site=feature('vision').fallback_config('vision.example.com',12001,root='/var/www/html/cover-vision').replace(
                            '    absolute_redirect off;\n','')
                        fixture.write('/etc/nginx/sites-available/vision.conf',relocated(site,fixture.root))
                        for role in roles:(web/('cover-'+role)/'429.html').unlink()
                    if not rate_limit:
                        # v2.9 stored only template and variant indices.
                        self.m.write_state(state,{r:{k:v[k] for k in ('template','variants')}
                                                  for r,v in self.m.read_state(state).items()})
                    rate_path=fixture.path('/etc/nginx/snippets/xui-cover-limit.conf')
                    saved_policy=rate_path.read_bytes() if rate_limit else None
                    before={r:self.m.tree(web/('cover-'+r)) for r in roles};selection=state.read_bytes()
                    archive=fixture.backup();original=archive.read_bytes()
                    if rate_limit:rate_path.write_bytes(saved_policy+b'# local edit before Restore\n')
                    for r in roles:shutil.rmtree(web/('cover-'+r))
                    state.unlink()
                    result=fixture.run_tool('restore',str(archive))
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertTrue(state.read_bytes()==selection,'Selection changed on Restore')
                    self.assertEqual({r:self.m.tree(web/('cover-'+r)) for r in roles},before)
                    self.assertEqual(rate_path.read_bytes() if rate_path.exists() else None,saved_policy)
                    self.assertTrue(archive.read_bytes()==original,'Source archive changed')
                    if not rate_limit:
                        self.m.clean(web,state)
                        retained,=web.parent.glob('.xui-cover-saved-*')
                        self.assertEqual({r:self.m.tree(retained/('cover-'+r)) for r in roles},before)
                        self.m.publish(stage,web,state,roles)
                        self.assertEqual(set(self.m.read_state(state)),set(roles))
                finally:fixture.doCleanups()
