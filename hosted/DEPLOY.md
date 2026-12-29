# ValidLLP4LLM 2.1.0 · Knowledge Trail hosted edition

Target origin is https://app.knowledge-trail.com. The existing Complaint Warrior site keeps its root and upstream. This release adds the /validllp/ prefix only. No DNS changes, new TLS certificate, public Python port or extra browser service are needed if the existing host already serves HTTPS. This package assumes systemd and an existing host-based Nginx on Debian 12+ or Ubuntu 22.04+, Python 3.10+ and SWI-Prolog. It does not assume access to your production machine.

## Restart from your working directory

Run `./restart` or `bash restart` from the extracted server folder or repository root. A standalone copy also works from your old 2.0.0 directory. The wrapper uses sudo when required, waits for validllp.service and checks the JSON response at http://127.0.0.1:18765/validllp/health. It reports the **installed** version. It does not run a paid API request or change Nginx, accounts, environment or source files.

If you want a bare `restart` command, first check `type restart` in Bash to avoid shadowing another command. From the chosen working directory, run `alias restart="bash '$PWD/restart'"` for the current shell. Add an alias with the absolute path to ~/.bashrc to keep it across sessions.

## Upgrade an existing 2.0.0 installation

Back up local customizations in /opt/validllp first. From the new source directory run `sudo bash hosted/deploy/install.sh` once. It updates installed application files, the unit, and the Nginx snippet and restarts the backend. It reuses the existing virtual environment, credentials and account database. The existing /validllp/ HTTPS route can stay in place. Verify the health version and reload the new unpacked browser extension. The server bundles the multi-site extension, identifier conversion and diagnostic logging. Older standalone fixes are unnecessary.

## 1. Install on the Nginx host

Use the repository root directly if cloned, or transfer the server ZIP to your Linux server. Run these commands from the directory containing the ZIP. Keep the extracted project outside every public web root.

```bash
sudo apt-get update
sudo apt-get install -y python3-venv swi-prolog-nox unzip curl
unzip ValidLLP4LLM_Server_2.1.0.zip
cd ValidLLP4LLM_Server_2.1.0
sudo bash hosted/deploy/install.sh
```

On an existing Amazon Linux host with Python 3.11, SWI-Prolog and Nginx installed, skip the Debian package commands. The installer prefers Python 3.11. To select another interpreter, use `sudo env LLP_PYTHON=/usr/bin/python3.12 bash hosted/deploy/install.sh`.

Enter your OpenAI project API key at the hidden prompt or press Enter to enable only the server demo. The script installs an isolated Python environment, a dedicated system user, a systemd service and an inactive Nginx include. It checks the backend before you touch the existing site. It never edits or reloads the Complaint Warrior configuration. Reserve port 18765 on loopback for this service. The default model is gpt-6.2-sol. Re-running the installer preserves the key and accounts.

Use the following commands to issue a separate credential per person. Save the displayed token privately. It is shown once. Never use the OpenAI key in the extension.

```bash
sudo -u validllp /opt/validllp/venv/bin/python /opt/validllp/hosted/accounts.py issue boris --daily 20
python3 hosted/deploy/smoke.py --local
```

The smoke test prompts for the new token. Expect refuted, supported, supported. A false live_configured value means no server key was set. A true value does not verify provider access.

## 2. Add one Nginx include

Locate the existing HTTPS server block for app.knowledge-trail.com. Confirm there is no existing /validllp/ route. Check for any server-level redirects or regex rules that may supersede the location.

```bash
sudo nginx -T 2>&1 | grep -nE 'configuration file|server_name.*app[.]knowledge-trail[.]com|validllp'
```

Back up the active site file outside the Nginx include directories. Edit the actual site file with sudoedit. Add this one line directly inside its existing TLS server block, alongside the existing location / block. Leave all Complaint Warrior directives intact. Do not add a second server with the same hostname.

```nginx
include /etc/nginx/snippets/validllp.location;
```

The installed snippet passes the URI unchanged, including /validllp/. The upstream proxy_pass intentionally has no trailing slash. Test before reloading.

```bash
sudo nginx -t && sudo systemctl reload nginx
curl -fsS https://app.knowledge-trail.com/validllp/health
python3 hosted/deploy/smoke.py
```

Verify Complaint Warrior at the root and its existing sign-in flow. Confirm the validator landing page at https://app.knowledge-trail.com/validllp/ and download at https://app.knowledge-trail.com/validllp/extension.zip. If an upstream CDN has a short timeout or caching, bypass its caching on this prefix and allow long requests. Only enable this routing after the local smoke test passes.

## 3. Browser setup

1. Send each authorized user the extension ZIP and their own token using a private channel. Do not distribute the server ZIP as the plugin.
2. Extract the browser ZIP. Open chrome://extensions or edge://extensions, disable the local edition, enable Developer mode, click Load unpacked and choose the folder containing manifest.json.
3. Select an answer on a normal page and click ValidLLP4LLM. Enter the access token. Choose Server demo. This sends only a demo flag and the token to the server. The server runs the bundled HSE proof without an OpenAI request.
4. For a live check, inspect the captured text and suggested URLs, edit or remove unrelated data, then click Validate. The token is kept in extension session storage. Forget token removes it from that storage. Close other open audit tabs as well. Users need no Python, SWI-Prolog or local server.

## Operating the service

```bash
sudo systemctl status validllp --no-pager
sudo journalctl -u validllp -n 50 --no-pager
sudo -u validllp /opt/validllp/venv/bin/python /opt/validllp/hosted/accounts.py list
sudo -u validllp /opt/validllp/venv/bin/python /opt/validllp/hosted/accounts.py revoke boris
sudoedit /etc/validllp/server.env
sudo systemctl restart validllp
```

The revoke command is an example for disabling that user. To replace a token, revoke the old name and issue a new name. The account DB is /var/lib/validllp/accounts.db. Back it up privately. The service stores token digests, names and daily usage. Live attempts consume quota before provider calls, including failures. Demo calls skip the daily quota. The quota resets at midnight UTC. Two simultaneous validations are allowed by default, controlled by LLP_CONCURRENCY for a single Uvicorn worker. A 401 means invalid access, 429 means daily quota exhausted, 503 means busy or live key missing. For 502 check the server's provider access, model, quota and network. Avoid automatic retries of paid requests.

The service uses temporary proof files. It does not intentionally persist prompts or model responses in the account DB. Submitted material goes to the server and live text goes to OpenAI. Optional retrieval can contact HSE or use web search. Validate consent before processing sensitive data. The extension sends no Complaint Warrior cookies. Both apps share a hostname, so keep the token inside the extension. This is a pilot with administrator-issued credentials, not public registration. Before opening to unrestricted traffic, add edge rate controls, provider budget alerts and review privacy obligations. The logical proof is conditional on source selection and formalization.

## Tests and rollback

From the unpacked directory use a separate test environment. Optional live HSE test downloads the council page and PDF and simulates the model.

```bash
python3 -m venv .testenv
.testenv/bin/python -m pip install -r hosted/requirements.txt httpx
TEST_HSE=1 .testenv/bin/python -m unittest -v
```

To roll back, remove only the added include line, run sudo nginx -t and reload Nginx if successful. Then run sudo systemctl disable --now validllp. Leave credentials and the accounts DB protected for recovery. Complaint Warrior needs no restart.
