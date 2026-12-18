"""Synthetic data only. No monitor thread, broker, LAN or cloud operations."""
import json
import os
from pathlib import Path
import subprocess
import runpy
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'app/backend'))
tmp = tempfile.TemporaryDirectory()
for key in list(os.environ):
    if key.startswith("SMARTER_"):
        del os.environ[key]
os.environ['SMARTER_DB'] = tmp.name + '/test.db'
import main
from kitchen import inventory, simulate
from mqtt_client import MqttManager


class Candidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = main.ThreadingHTTPServer(("127.0.0.1", 0), main.Handler)
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        main.APP.conn.close()
        tmp.cleanup()

    def api(self, path, body=None, status=200):
        req = urllib.request.Request(self.url+'/api/'+path,
            None if body is None else json.dumps(body).encode(), {'Content-Type':'application/json'})
        try:
            response = urllib.request.urlopen(req, timeout=4)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            self.assertEqual(response.status,status)
            return json.load(response)

    def test_validation(self):
        for data in ({}, {'model':'fridgecam','url':'example'}, {'model':'ikettle','target':101,'warm':0},
                     {'model':'ikettle','target':90,'warm':False}, {'model':'coffee','cups':-1}):
            self.api('simulate',data,400)
        self.assertIn('100 °C',simulate(dict(model='ikettle',target=100,warm=15))['finish'])
        self.assertIn('Brew complete',simulate(dict(model='coffee',cups=4,strength='Mild',source='Beans',warm=5))['finish'])

    def test_isolation(self):
        before = self.api('kitchen')
        with patch.object(main.APP,'run_scan',side_effect=AssertionError), patch.object(main.APP,'queue_publish',side_effect=AssertionError):
            self.assertEqual(self.api('simulate',{'model':'fridgecam'})['state'],'Simulation mode')
            self.assertEqual(before,self.api('kitchen'))
            for route in ['boil','brew','control','cloud/command']:
                self.api(route,{},404)
        self.assertFalse(self.api('blinkup/compatibility',{})['registered'])
        self.api('blinkup/pairing/start',{},403)

    def test_identity(self):
        row = dict(adapter_type='ikettle_v3',ip='example',mac=('02'+'00'*4+'01'))
        probe = dict(ip='example',mac=('02'+'00'*4+'02'),ping={'reachable':True})
        scan = dict(known_ip_results=[probe])
        self.assertEqual(inventory([row],scan)['ikettle']['state'],'Unsupported')
        probe['mac']=':'.join(['02']+['00']*4+['01'])
        self.assertEqual(inventory([row],scan)['ikettle']['state'],'Discovered')
        self.assertEqual(inventory([row],scan,90)['ikettle']['confidence'],'UNIDENTIFIED')

    def test_confidence_and_history(self):
        from evidence import confidence, correlate
        from discovery import confidence_for_evidence
        key=('02'+'00'*4+'01')
        self.assertEqual(confidence_for_evidence(reachable=True,mac=key)[0],'UNIDENTIFIED')
        self.assertEqual(confidence(reply=False)[0],'UNIDENTIFIED')
        self.assertEqual(confidence(reply=False,observed=key,expected=key,offline=True)[0],'OFFLINE')
        self.assertEqual(confidence(observed=('0C2A69'+'00'*3))[0],'POSSIBLE')
        self.assertEqual(confidence(observed=key,labels=['coffee'])[0],'PROBABLE')
        rows=[dict(source='ha',mac=key,name='SMC01'),dict(source='dhcp',mac=key,name='Coffee')]
        result=correlate(rows,{'coffee':key})
        self.assertEqual(result['counts'],{'CONFIRMED':1})
        self.assertNotIn(key,str(result))
        rows.append(dict(source='history',mac=key,name='SFC01'))
        self.assertEqual(correlate(rows,{'coffee':key})['counts'],{'UNIDENTIFIED':1})

    def test_evidence_api(self):
        with patch.object(main,'listen',return_value=([dict(source='mdns',name='smc01')],['mdns'])), \
             patch.object(main,'read_arp_table',return_value=[]):
            result=self.api('evidence',{})
            self.assertEqual(result['candidates'][0]['confidence'],'POSSIBLE')
            self.assertFalse(result['neighbours'])
        self.assertEqual(self.api('health')['listener'],self.server.server_port)

    def test_status_payloads(self):
        from datetime import datetime, timezone
        from services import summary
        row={'name':'Production Imp Servers','status':'operational'}
        data=dict(components=[row],page=dict(updated_at=datetime.now(timezone.utc).isoformat()))
        self.assertIn('operational',summary(data))
        data['page']['updated_at']='2001-01-01T00:00:00+00:00'
        self.assertIn('unknown',summary(data))
        self.assertNotIn('operational',summary({'html':'operational'}))

    def test_probe_error(self):
        import discovery
        with patch.object(discovery,'_run',return_value=(-1,'','PermissionError')):
            self.assertIsNone(discovery.ping('synthetic')['reachable'])

    def test_settings(self):
        self.api('settings',{'mqtt_topic_prefix':'local-test'})
        db=main.connect(main.DB_PATH)
        main.init_db(db)
        self.assertEqual(main.get_setting(db,'mqtt_topic_prefix'),'local-test')
        self.assertEqual(len(main.list_devices(db)),3)
        self.assertEqual(db.execute('pragma integrity_check').fetchone()[0],'ok')
        db.close()
        for item in self.api('devices')['devices']:
            self.api('devices/'+item['device_id'])
        self.assertTrue(self.api('health')['ok'])
        self.api('cloud',status=404)

    def test_backup(self):
        updater = runpy.run_path(str(root/'scripts/update-existing.py'))
        dest = Path(tmp.name)/'snapshot.db'
        main.set_setting(main.APP.conn,'test_marker','retained')
        updater['snapshot_database'](Path(main.DB_PATH),dest)
        db = main.connect(str(dest))
        self.assertEqual(main.get_setting(db,'test_marker'),'retained')
        db.close()
        with self.assertRaises(RuntimeError):
            updater['snapshot_database'](Path(main.DB_PATH),dest)
        self.assertEqual(updater['digest'](),updater['SOURCE'])

    def test_monitor(self):
        self.api('monitor',dict(model='coffee',address='example.org'),400)
        with patch.object(main, 'local_address',return_value=True):
            payload = dict(model='coffee',address='synthetic')
            self.assertFalse(self.api('monitor',payload)['registered'])
            self.api('monitor',payload,409)
            self.assertNotIn('synthetic',str(self.api('devices')))

    def test_mqtt(self):
        manager=MqttManager()
        manager.configure('localhost')
        data=dict(device_id='private-test',name='private-test',ip='private-test',mac='private-test',last_reachable=1)
        with patch.object(manager,'publish',return_value=True) as pub:
            self.assertTrue(manager.publish_ha_discovery(data))
            self.assertTrue(manager.publish_device_state(data))
            self.assertNotIn('private-test',str(pub.call_args_list))
            self.assertIn('expire_after',str(pub.call_args_list))
            self.assertFalse(manager.publish_device_state({}))
        self.assertNotIn('private-test',str(main.public_result(data)))

    @unittest.skipUnless(os.getenv('BROWSER_TEST'), 'Set BROWSER_TEST=1 to run Chromium')
    def test_browser(self):
        subprocess.run(['node',str(root/'scripts/kitchen-test.cjs'),self.url],check=True,timeout=100)


if __name__ == '__main__':
    unittest.main()
