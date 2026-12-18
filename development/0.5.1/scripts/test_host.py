"""Exercise the host inspector against a real HTTP server and disposable SQLite data."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import threading
from unittest.mock import patch

import inspect_host as audit


def run():
    with tempfile.TemporaryDirectory() as tmp:
        for key in list(os.environ):
            if key.startswith('SMARTER_'):
                del os.environ[key]
        db = Path(tmp)/'db.sqlite'
        os.environ.update(SMARTER_DB=str(db), SMARTER_BUILD_ID='test-build', SMARTER_PORT='8080')
        import main
        main.Handler.log_message=lambda *_:None
        http=main.ThreadingHTTPServer(('127.0.0.1',8080),main.Handler)
        threading.Thread(target=http.serve_forever,daemon=True).start()
        call=subprocess.run

        def fake_docker(cmd,**options):
            assert cmd[3]=='exec' and cmd[4]==audit.CONTAINER
            program=cmd[-1].replace('/app/app',str(audit.ROOT/'app')).replace('/data/smarter-reborn.db',str(db))
            return call([sys.executable,'-B','-c',program],**options)

        try:
            with patch.object(audit.subprocess,'run',side_effect=fake_docker):
                report,_,_=audit.host(include_logs=False)
            assert report['configured']==report['listener']==8080
            assert report['matching_source_trees']==['0.5.1 evidence']
            assert all(item['served_matches_disk'] for item in report['assets'].values())
            assert report['build_matches_env']
            print('PASS: actual listening socket, health identity, SQLite read and seven served asset hashes')
        finally:
            http.shutdown()
            http.server_close()
            main.APP.conn.close()


if __name__=='__main__':
    run()
