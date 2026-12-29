#!/usr/bin/env bash
# Run as root from the unpacked bundle. No existing virtual host is edited.
set -euo pipefail
cd "$(dirname "$0")/../.."
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
select_python() {
  local candidate tmp
  local -a candidates=(python3.11 python3.12 python3.13 python3.10 python3.14 python3)
  if [[ -n ${LLP_PYTHON:-} ]]; then candidates=("$LLP_PYTHON"); fi
  for candidate in "${candidates[@]}"; do
    command -v "$candidate" >/dev/null 2>&1 || continue
    "$candidate" -c 'import sys; sys.exit(sys.version_info < (3,10))' 2>/dev/null || continue
    tmp=$(mktemp -d) || return 1
    if "$candidate" -m venv "$tmp/check" >/dev/null 2>&1 &&
       "$tmp/check/bin/python" -m pip --version >/dev/null 2>&1; then
      rm -rf -- "$tmp"
      PYTHON=$(command -v "$candidate")
      return 0
    fi
    rm -rf -- "$tmp"
    echo "$candidate cannot create a virtual environment with pip." >&2
  done
  return 1
}
if ! select_python; then
  echo "Install Python 3.10+ and its matching venv support. No system Python change is needed." >&2
  grep '^PRETTY_NAME=' /etc/os-release || true
  python3 --version || true
  exit 1
fi
echo "Selected $PYTHON ($("$PYTHON" --version))"
for tool in swipl python3 systemctl nginx curl runuser; do command -v "$tool" >/dev/null || { echo "Missing $tool"; exit 1; }; done
if ! systemctl is-active --quiet validllp && curl -sS --connect-timeout 1 http://127.0.0.1:18765/ -o /dev/null 2>/dev/null; then
  echo 'Port 18765 already in use. Choose a free port in the service and proxy first.'; exit 1
fi
if ! id validllp >/dev/null 2>&1; then
  useradd --system --user-group --home-dir /var/lib/validllp --shell /usr/sbin/nologin validllp
fi
install -d -m 0755 /opt/validllp/{hosted,hosted/extension}
install -d -m 0700 -o validllp -g validllp /var/lib/validllp
install -d -m 0700 /etc/validllp
install -m 0644 validator.py retrieval.py example.json engine.pl /opt/validllp/
install -m 0644 hosted/{__init__.py,api.py,accounts.py,index.html} /opt/validllp/hosted/
install -m 0644 hosted/extension/{manifest.json,capture.js,audit.js,audit.html,style.css} /opt/validllp/hosted/extension/
if [[ ! -x /opt/validllp/venv/bin/python ]]; then
  "$PYTHON" -m venv /opt/validllp/venv
fi
/opt/validllp/venv/bin/python -m pip install -r hosted/requirements.txt
if [[ ! -e /etc/validllp/server.env ]]; then
  read -r -s -p 'Server OpenAI API key (Enter for demo only): ' key
  echo
  [[ $key =~ ^[A-Za-z0-9_.-]*$ ]] || { echo 'Invalid key format'; exit 1; }
  (umask 077; printf 'OPENAI_API_KEY=%s\nOPENAI_MODEL=gpt-6.2-sol\nLLP_CONCURRENCY=2\n' "$key" >/etc/validllp/server.env)
  unset key
fi
install -m 0644 hosted/deploy/validllp.service /etc/systemd/system/validllp.service
install -d -m 0755 /etc/nginx/snippets
install -m 0644 hosted/deploy/validllp.location /etc/nginx/snippets/validllp.location
systemctl daemon-reload
systemctl enable validllp
bash ./restart
echo
echo 'Backend ready. Add include /etc/nginx/snippets/validllp.location; inside the existing HTTPS server and test Nginx before reloading.'
