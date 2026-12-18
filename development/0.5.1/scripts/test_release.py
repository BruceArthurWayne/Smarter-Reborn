"""Mock Docker only; all file edits and SQLite work use a temporary directory."""
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import release as r


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.folder = base/'saved'
        self.folder.mkdir()
        app = base/'app'
        app.mkdir()
        self.files = [app/'canonical.yml',app/'generated.yml']
        self.original = 'services:\n  server:\n    image: "smarter-reborn:v0.4.1" # keep\n'
        for f in self.files:
            f.write_text(self.original)
            (self.folder/f.name).write_text(self.original)
        self.db = app/'smarter-reborn.db'
        db = sqlite3.connect(self.db)
        db.execute('CREATE TABLE sample(id)')
        db.commit()
        db.close()
        self.state = dict(container='old-container',old='sha256:old',
                          original=[r.digest(f) for f in self.files],
                          updated=[hashlib.sha256(r.image_patch(self.original,'new').encode()).hexdigest()]*2)
        (self.folder/'state.json').write_text(json.dumps(self.state))
        stat = self.db.stat()
        override = patch.multiple(r,FILES=self.files,DB=self.db,IDENTITY=(stat.st_dev,stat.st_ino))
        override.start()
        self.addCleanup(override.stop)

    def test_rollback_partial_and_full_switch(self):
        for count in (1,2):
            for f in self.files[:count]:
                f.write_text(r.image_patch(self.original,'new'))
            with patch.object(r,'run',side_effect=['sha256:old','new-container']), \
                    patch.object(r,'recreate') as recreate, patch.object(r,'verify') as verify:
                r.restore(self.folder)
                r.restore(self.folder)
                recreate.assert_called_once()
                verify.assert_called_once_with(self.state,False)
                self.assertEqual([f.read_text() for f in self.files],[self.original]*2)
            (self.folder/'restored').unlink()

    def test_stopped_before_replacement(self):
        with patch.object(r,'run',side_effect=['sha256:old','old-container','']) as run, \
                patch.object(r,'verify'):
            r.restore(self.folder)
            run.assert_called_with('docker','start','old-container')

    def test_committed_guard(self):
        (self.folder/'committed').touch()
        with patch.object(r,'run') as run:
            r.restore(self.folder)
            run.assert_not_called()

    def test_protect_concurrent_edits(self):
        self.files[0].write_text('external change')
        with self.assertRaises(RuntimeError):
            r.restore(self.folder)

    def test_routing_fails_closed(self):
        correct = dict(APP_HOST=r.NAME,APP_PORT='8080')
        r.target(correct)
        for edits in [dict(PROXY_AUTH_ADD='false'),dict(APP_PORT='18080'),dict(APP_HOST='unknown')]:
            with self.assertRaises(RuntimeError):
                r.target({**correct,**edits})
        with self.assertRaises(RuntimeError):
            r.image_patch(self.original*2,'duplicate')

    def test_proof(self):
        with patch.object(r.select,'select',return_value=([True],[],[])):
            with patch.object(sys,'stdin',io.StringIO('correct\n')):
                r.confirm({'release':'correct'})
            with patch.object(sys,'stdin',io.StringIO('wrong\n')),self.assertRaises(RuntimeError):
                r.confirm({'release':'correct'})

    def test_image_archive(self):
        def save(*args,**kwargs):
            with tarfile.open(self.folder/'original-image.tar','w') as archive:
                for name,data in parts.items():
                    entry = tarfile.TarInfo(name)
                    entry.size = len(data)
                    archive.addfile(entry,io.BytesIO(data))
        sha = lambda data:'sha256:'+hashlib.sha256(data).hexdigest()
        config = json.dumps({'rootfs':{'diff_ids':[sha(b'test')]}}).encode()
        parts = {'manifest.json':b'[{"Config":"metadata","Layers":["layer"]}]',
                 'layer':b'test','metadata':config}
        with patch.object(r,'run',side_effect=save),patch.object(r,'COMMON',self.files[0]):
            r.backup({'old':sha(config)},self.folder)
            parts['layer']=b'corrupt'
            with self.assertRaisesRegex(RuntimeError,'layer'):
                r.backup({'old':sha(config)},self.folder)


if __name__=='__main__':
    unittest.main()
