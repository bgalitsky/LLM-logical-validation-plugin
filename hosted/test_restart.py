"""Restart wrapper tests. No real systemd or network access is needed."""
import os, subprocess, tempfile, unittest
from pathlib import Path

class Restart(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        self.calls=self.d/'calls'
        self.stub('sudo','exec "$@"')
        self.stub('sleep',':')
        self.stub('systemctl','''echo "$*" >> calls
case "$1" in
 restart) test -z "${FAIL:-}" ;;
 is-active) exit 0 ;;
 is-failed) exit 1 ;;
esac''')
    def stub(self,name,cmd):
        file=self.d/name
        file.write_text('#!/bin/bash\n'+cmd+'\n')
        file.chmod(0o755)
    def invoke(self,**overrides):
        env=dict(os.environ,PATH=str(self.d)+':'+os.environ['PATH'])
        env.update(overrides)
        return subprocess.run(['bash',str(Path(__file__).resolve().parents[1]/'restart')],
                              cwd=self.d,env=env,capture_output=True,text=True,timeout=10)
    def test_delayed_start(self):
        self.stub('curl',"""if [[ ! -e tried ]]; then touch tried; exit 7; fi
echo '{"status":"ok","version":"2.0.0","live_configured":true}'""")
        r=self.invoke()
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn('2.0.0 ready',r.stdout)
        self.assertEqual(self.calls.read_text().count('restart validllp.service'),1)
    def test_failure(self):
        self.stub('curl','exit 0')
        r=self.invoke(FAIL='1')
        self.assertNotEqual(r.returncode,0)
        self.assertIn('journalctl',r.stderr)
    def test_wrong_service(self):
        self.stub('curl','echo "<html>Streamlit</html>"')
        self.assertNotEqual(self.invoke().returncode,0)
