<div align="center">
  <pre>
@@@@@@@    @@@@@@    @@@@@@   @@@@@@@@  @@@  @@@@@@@    @@@@@@   @@@  @@@  
@@@@@@@@  @@@@@@@@  @@@@@@@   @@@@@@@@  @@@  @@@@@@@@  @@@@@@@@  @@@@ @@@  
@@!  @@@  @@!  @@@  !@@       @@!       @@!  @@!  @@@  @@!  @@@  @@!@!@@@  
!@!  @!@  !@!  @!@  !@!       !@!       !@!  !@!  @!@  !@!  @!@  !@!!@!@!  
@!@@!@!   @!@  !@!  !!@@!!    @!!!:!    !!@  @!@  !@!  @!@  !@!  @!@ !!@!  
!!@!!!    !@!  !!!   !!@!!!   !!!!!:    !!!  !@!  !!!  !@!  !!!  !@!  !!!  
!!:       !!:  !!!       !:!  !!:       !!:  !!:  !!!  !!:  !!!  !!:  !!!  
:!:       :!:  !:!      !:!   :!:       :!:  :!:  !:!  :!:  !:!  :!:  !:!  
 ::       ::::: ::  :::: ::    :: ::::   ::   :::: ::  ::::: ::   ::   ::  
  :         : :  :   :: : :    : :: ::   :    :: :  :    : :  :   ::    :   
  </pre>
  <h1>Poseidon Framework</h1>
  <p><strong>Modular Pentesting Framework — 212 plugins, SQLite-backed, built for the grind.</strong></p>
  <p>
    <img src="https://img.shields.io/badge/plugins-212-blue">
    <img src="https://img.shields.io/badge/language-python-yellow">
    <img src="https://img.shields.io/badge/database-sqlite-green">
    <img src="https://img.shields.io/badge/license-MIT-red">
  </p>
  <br>
</div>

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Command Reference](#command-reference)
- [Plugin System](#plugin-system)
- [Plugin Categories](#plugin-categories)
- [Creating Custom Plugins](#creating-custom-plugins)
- [Workspace Management](#workspace-management)
- [Database & Logging](#database--logging)
- [Target Management](#target-management)
- [Aliases](#aliases)
- [Proxy Configuration](#proxy-configuration)
- [Resource Scripts](#resource-scripts)
- [Report Generation](#report-generation)
- [Project Structure](#project-structure)
- [FAQ](#faq)

---

## Overview

**Poseidon Framework** is a modular command-line pentesting framework built in Python. It provides a unified interface to 212 security tools organised into 22 categories — from reconnaissance and scanning to exploitation, forensics, and reporting.

Instead of remembering a hundred different tool flags and syntax, you define them once in YAML plugins and run everything from a single shell. Every action is logged to a per-workspace SQLite database. Workspaces keep your targets, output, and settings completely isolated.

It is designed for:

- Penetration testers who want a structured workspace per engagement
- Bug bounty hunters running the same recon pipeline across targets
- CTF players who need quick access to tools without alt-tabbing
- Security students learning how tools fit into an engagement workflow

---

## Features

| Feature | Description |
|---|---|
| **212 YAML Plugins** | Pre-configured tools across 22 categories |
| **Per-Workspace SQLite** | Every workspace gets its own database — targets, logs, aliases, module history, output files |
| **Smart Installation** | Detects missing tools and offers to install via apt/go/pip/brew |
| **Dynamic Prompt** | Shows active module: `[poseidon][nmap]>` |
| **Target Management** | Save, list, clear, and batch-run across all targets |
| **Massive Scanning** | Bulk-import thousands of targets and scan them all at once via native list-file mode (`mass` / `module run mass`) |
| **Alias System** | Create custom shortcuts per workspace |
| **Proxy Support** | Global HTTP/HTTPS proxy with env injection |
| **Resource Scripts** | Batch-run commands from a file |
| **Workspace Reports** | Generate summary reports per workspace |
| **Session Logging** | Log all commands to file and database |
| **Command History** | Built-in history with recall |
| **Contextual Search** | `search xss` finds all XSS-related plugins |
| **Custom Plugin Creator** | `module create <name>` generates a YAML template |
| **Coloured Output** | ANSI-coloured prompts, status icons, and error messages |
| **Fun Exit Messages** | Random relatable messages on exit ( ~sadboy edition~ ) |
| **Update Check** | Check GitHub for newer releases |

---

## Installation

```bash
# Clone the repository
git clone https://github.com/lyxsec/poseidon-framework.git
cd poseidon-framework

# Install Python dependencies
pip install -r requirements.txt

# Run the framework
python3 main.py
```

### Dependencies

- Python 3.8+
- PyYAML
- halo (for the loading spinner)

```txt
# requirements.txt
pyyaml
halo
```

No root required to run the framework itself. Some tools (nmap, tcpdump, etc.) may need sudo when executed.

---

## Quick Start

```bash
python3 main.py
```

```
  Poseidon loaded. 212 plugins. Go break stuff.
```

```
[poseidon][]> module list
[poseidon][]> module set nmap
[poseidon][]> module run scanme.nmap.org quick
[poseidon][]> set target example.com
[poseidon][]> module run *               # run against all targets
[poseidon][]> workspace create eng02
[poseidon][]> switch eng02
[poseidon][]> show options
[poseidon][]> exit
  Exiting. She left too, but I'm still here writing exploits.
```

---

## Command Reference

### Core Commands

| Command | Description |
|---|---|
| `help` / `?` | Show full command reference |
| `banner` | Display the Poseidon banner |
| `clear` / `cls` | Clear the screen |
| `exit` / `quit` | Exit the framework |
| `history` | Show command history |
| `shell <cmd>` / `!<cmd>` | Run a system command directly |

### Module System

| Command | Description |
|---|---|
| `module list` | List all 212 plugins grouped by category |
| `module set <name>` | Activate a plugin (nmap, nuclei, etc.) |
| `module unset` | Deactivate the current plugin |
| `module run <target> [sub]` | Run the active plugin against a target |
| `module run * [sub]` | Run against all saved targets (uses mass list-file mode when the plugin supports it) |
| `module run mass [sub]` | MASSIVE scan — run the active plugin against ALL saved targets in a single command |
| `mass [sub]` | Shortcut for `module run mass` |
| `module info` | Show active module details + tool status |
| `module show <name>` | Show the raw YAML content of a plugin |
| `module create <name>` | Generate a custom plugin YAML template |
| `module help` | Show module subcommand help |

### Framework Commands

| Command | Description |
|---|---|
| `search <keyword>` | Search plugins by name, description, or command content |
| `show options` | Display all current settings (workspace, targets, proxy, module, aliases) |
| `save` | Persist current workspace state to SQLite |
| `report` | Generate a workspace summary report |
| `resource <file>` | Execute commands from a batch script |
| `update` | Check GitHub for framework updates |
| `back` | Unset the current module (context-aware) |

### Installation

| Command | Description |
|---|---|
| `install <plugin>` | Check & install missing tools for a plugin |
| `install <plugin> --yes` | Install without confirmation prompt |
| `install --all` | Scan all plugins and install missing tools |

### Target & Proxy Management

| Command | Description |
|---|---|
| `set target <value>` | Save a target (domain, IP, URL, CIDR) |
| `set target @<file>` | Bulk-import many targets from a file |
| `set targets <file>` | Alias for bulk-importing targets from a file |
| `targets` | List all saved targets |
| `targets import <file> [--clear]` | Bulk-import targets (one per line, `#` = comment); `--clear` wipes existing first |
| `targets clear` | Clear all saved targets |
| `set proxy <url>` | Set global proxy (e.g. `http://127.0.0.1:8080`) |
| `set proxy off` | Disable proxy |

### Workspace Management

| Command | Description |
|---|---|
| `workspace list` | List all workspaces |
| `workspace create <name>` | Create a new workspace |
| `workspace switch <name>` | Switch to a different workspace |
| `workspace delete <name>` | Delete a workspace |
| `workspace info` | Show workspace details + DB statistics |

### Aliases

| Command | Description |
|---|---|
| `alias <name>='<cmd>'` | Create a command alias |
| `alias list` | List all aliases |
| `unalias <name>` | Remove an alias |

### Logging

| Command | Description |
|---|---|
| `log on` | Enable session logging to file |
| `log off` | Disable session logging |

---

## Plugin System

### Anatomy of a Plugin YAML

Every plugin is a single YAML file in `plugins/`. Here is a real example:

```yaml
name: nmap
description: Network discovery and security scanning
author: nmap
category: scanning
tools:
  - nmap
install:
  apt: apt install -y nmap
  brew: brew install nmap
default_cmd: nmap -sV -sC -oN {output} {target}
commands:
  quick: nmap -T4 -F -oN {output} {target}
  full: nmap -p- -sV -sC -oN {output} {target}
  top1000: nmap --top-ports 1000 -sV -oN {output} {target}
  udp: nmap -sU --top-ports 100 -oN {output} {target}
  os: nmap -O --osscan-guess -oN {output} {target}
  scripts: nmap -sC -sV --script vuln -oN {output} {target}
  all: nmap -p- -sV -sC -O -oN {output} {target}
```

### Fields

| Field | Required | Description |
|---|---|---|
| `name` | Yes | Plugin identifier (must match filename) |
| `description` | Yes | Short description shown in `module list` |
| `author` | No | Original tool author |
| `category` | Yes | Grouping category (recon, scanning, web, etc.) |
| `tools` | Yes | Binary names to check for install status |
| `install` | Yes | Installation commands per package manager |
| `default_cmd` | Yes | Default command — run when no subcommand given |
| `commands` | No | Subcommands — `module run <target> <subcommand>` |

### Variables in Commands

| Variable | Description |
|---|---|
| `{target}` | The target you specify in `module run <target>` |
| `{output}` | Auto-generated path: `workspaces/<name>/output/<tool>_<target>_<ts>.txt` |
| `{workspace}` | Current workspace name |
| `{proxy}` | Current proxy URL (if set) |
| `{extra}` | Extra argument from `module run <target> <subcmd> <extra>` |

### How Plugin Execution Works

```
[poseidon][]> module set nmap
  Module set to 'nmap' (Network discovery and security scanning)

[poseidon][nmap]> module run scanme.nmap.org quick
  [nmap] Running: nmap -T4 -F -oN workspaces/default/output/nmap_scanme.nmap.org_20260325_143114.txt scanme.nmap.org
```

1. Plugin YAML is loaded from `plugins/nmap.yaml`
2. `tools` are checked against `shutil.which()` — missing tools trigger a warning + install prompt
3. The command template is selected (`quick` → `nmap -T4 -F -oN {output} {target}`)
4. Variables are interpolated: `{target}` → `scanme.nmap.org`, `{output}` → auto-generated path
5. The command is executed via `subprocess.run()` with proxy env vars if set
6. On completion, the module run is logged to the database and output file is tracked

---

## Plugin Categories

| Category | Count | Description |
|---|---|---|
| **RECON** | 23 | Passive & active reconnaissance, DNS, subdomain, ASN |
| **WEB** | 35 | Web scanning, crawling, screenshot, fuzzing, tech detection |
| **SCANNING** | 8 | Port scanning (nmap, masscan, naabu, rustscan, zmap, zgrab) |
| **VULN** | 14 | Vulnerability scanning (nuclei, nikto, sqlmap, semgrep, trivy) |
| **EXPLOIT** | 16 | Exploitation (metasploit, impacket, crackmapexec, bettercap) |
| **NETWORK** | 14 | Networking tools (curl, netcat, tcpdump, socat, iperf3, mtr) |
| **FUZZING** | 5 | Web fuzzing (ffuf, gobuster, dirsearch, feroxbuster, wfuzz) |
| **PASSWORD** | 8 | Password attacks (hydra, john, hashcat, crunch, cewl) |
| **OSINT** | 15 | OSINT (theHarvester, sherlock, phoneinfoga, spiderfoot) |
| **CLOUD** | 15 | Cloud security (s3scanner, prowler, trivy, kubectl, cloudfox) |
| **FORENSICS** | 12 | Forensics (volatility, binwalk, sleuthkit, autopsy, bulk_extractor) |
| **WIRELESS** | 6 | Wireless (aircrack-ng, kismet, wifite, reaver, pixiewps) |
| **CRYPTO** | 5 | Cryptography (openssl, sslscan, testssl, gpg, hash-identifier) |
| **MOBILE** | 3 | Mobile (apktool, jadx, mobsf) |
| **CONTAINER** | 3 | Container (docker, docker-compose, docker-bench) |
| **DATABASE** | 5 | Database clients (mysql, psql, mongo, redis, sqlite3) |
| **API** | 4 | API testing (httpie, graphqlmap, wuzz, postman-cli) |
| **SOCIAL** | 3 | Social engineering (setoolkit, gophish, evilginx2) |
| **C2** | 2 | C2 frameworks (havoc, sliver) |
| **RE** | 4 | Reverse engineering (radare2, ghidra, rizin, strings) |
| **UTILITY** | 11 | General utilities (jq, yq, bat, fzf, tmux, ripgrep, pandoc) |
| **OTHER** | 1 | Uncategorised |

### Plugin Examples by Category

<details>
<summary><b>Reconnaissance (23 plugins)</b></summary>

| Plugin | Description |
|---|---|
| `subfinder` | Passive subdomain discovery |
| `amass` | Attack surface mapping |
| `assetfinder` | Related domain finder |
| `findomain` | Cross-platform subdomain enumeration |
| `sublist3r` | Fast subdomain enumeration |
| `dnsx` | Multi-purpose DNS toolkit |
| `shodan` | Internet device search engine |
| `chaos` | Chaos DNS dataset enumeration |
| `puredns` | Domain resolver and bruteforcer |
| `massdns` | High-performance DNS resolver |
| `dnsgen` | DNS wordlist generator |
| `alterx` | Subdomain permutation engine |
| `enum4linux` | Windows/Samba enumeration |
| `ldapsearch` | LDAP directory search |
| `smbclient` | SMB file share access |
| `fierce` | DNS reconnaissance |
| `dnsmap` | DNS mapping and bruteforce |
| `interlace` | Multi-threaded command tool |
| `dig` | DNS lookup utility |
| `nslookup` | Name server lookup |
| `whois` | Domain ownership lookup |
| `dnsrecon` | DNS enumeration |
| `dnsenum` | DNS enumeration |
</details>

<details>
<summary><b>Web (35 plugins)</b></summary>

| Plugin | Description |
|---|---|
| `httpx` | HTTP probe toolkit |
| `nuclei` | YAML-based vulnerability scanner |
| `katana` | Web crawler |
| `gau` | Get all URLs |
| `waybackurls` | Archived URL fetcher |
| `gospider` | Web spider |
| `hakrawler` | Simple web crawler |
| `photon` | OSINT web crawler |
| `cariddi` | Endpoint and secret discovery |
| `paramspider` | URL parameter discovery |
| `whatweb` | Technology detection |
| `wafw00f` | WAF detection |
| `httprobe` | HTTP/HTTPS probing |
| `aquatone` | Web screenshot |
| `gowitness` | Web screenshot |
| `dalfox` | XSS scanner |
| `arjun` | HTTP parameter discovery |
| `x8` | Hidden parameter fuzzer |
| `linkfinder` | JS endpoint extractor |
| `meg` | Multi-path fetcher |
| `unfurl` | URL extractor |
| `qsreplace` | Param value replacer |
| `gf` | Pattern matcher |
| `crlfuzz` | CRLF injection scanner |
| `uncover` | Exposed endpoint search |
| `asnmap` | ASN mapping |
| `mapcidr` | CIDR expansion |
| `ppmap` | Prototype pollution scanner |
| `corsy` | CORS misconfiguration scanner |
| `openredirex` | Open redirect scanner |
| `blc` | Broken link checker |
| `wappalyzer` | Tech stack detection |
| `notify` | Notification service |
| `gospider` | Web spider |
| `rush` | Parallel execution |
</details>

<details>
<summary><b>Scanning (8 plugins)</b></summary>

| Plugin | Description |
|---|---|
| `nmap` | Network discovery scanner |
| `masscan` | Mass IP port scanner |
| `naabu` | Fast port scanner |
| `rustscan` | Rust port scanner |
| `zmap` | Single-packet network scanner |
| `zgrab` | Application layer scanner |
| `arp-scan` | ARP host discovery |
| `hping3` | TCP/IP packet crafting |
</details>

<details>
<summary><b>Vulnerability (14 plugins)</b></summary>

| Plugin | Description |
|---|---|
| `nuclei` | Fast vulnerability scanner |
| `nikto` | Web server scanner |
| `sqlmap` | SQL injection automation |
| `wpscan` | WordPress security scanner |
| `xsstrike` | XSS detection suite |
| `commix` | Command injection exploitation |
| `jwt_tool` | JWT security toolkit |
| `osmedeus` | Automated security framework |
| `trufflehog` | Secret scanning |
| `gitleaks` | Git secret scanner |
| `semgrep` | Static analysis |
| `wapiti` | Web vulnerability scanner |
| `arachni` | Web security scanner |
| `zap` | OWASP ZAP scanner |
</details>

<details>
<summary><b>Exploitation (16 plugins)</b></summary>

| Plugin | Description |
|---|---|
| `metasploit` | Exploitation framework |
| `msfvenom` | Payload generator |
| `searchsploit` | Exploit database search |
| `bettercap` | MITM framework |
| `responder` | LLMNR/NBT-NS poisoner |
| `impacket` | Windows protocol toolkit |
| `crackmapexec` | Windows post-exploitation |
| `bloodhound` | AD enumeration |
| `evil-winrm` | WinRM shell |
| `chisel` | TCP/UDP tunnel |
| `ligolo` | Reverse proxy |
| `pwncat` | Reverse shell |
| `nishang` | PowerShell toolkit |
| `certipy` | AD CS exploitation |
| `mimikatz` | Credential extraction |
| `ghostpack` | AD exploitation toolkit |
</details>

<details>
<summary><b>Network (14 plugins)</b></summary>

| Plugin | Description |
|---|---|
| `netcat` | TCP/UDP swiss army knife |
| `ncat` | Enhanced netcat |
| `tcpdump` | Packet capture |
| `traceroute` | Path tracing |
| `ping` | ICMP host discovery |
| `curl` | HTTP client |
| `iperf3` | Bandwidth measurement |
| `mtr` | Network diagnostic |
| `socat` | Multipurpose relay |
| `socat` | Bulk data relay |
| `nbtscan` | NetBIOS scanner |
| `onesixtyone` | SNMP scanner |
| `snmpwalk` | SNMP MIB query |
| `netdiscover` | ARP network discovery |
</details>

<details>
<summary><b>Cloud (15 plugins)</b></summary>

| Plugin | Description |
|---|---|
| `s3scanner` | S3 bucket enumeration |
| `cloudlist` | Multi-cloud enumeration |
| `prowler` | AWS security auditing |
| `scoutsuite` | Multi-cloud audit |
| `pacu` | AWS exploitation framework |
| `cloudfox` | Cloud enumeration |
| `enumerate-iam` | IAM permission enumeration |
| `gcp-scanner` | GCP resource enumeration |
| `kubectl` | Kubernetes CLI |
| `kube-hunter` | K8s security assessment |
| `kubeletctl` | Kubelet API scanner |
| `kubescape` | K8s compliance scanner |
| `trivy` | Container vulnerability scanner |
| `grype` | Container vulnerability scanner |
| `syft` | SBOM generator |
</details>

[Full plugin list available via `module list` inside the framework]

---

## Creating Custom Plugins

```bash
[poseidon][]> module create myrecon
  Plugin 'myrecon' created at plugins/myrecon.yaml
  Edit it to customize commands, then use 'module set myrecon'
```

Generated template:

```yaml
name: myrecon
description: Description for myrecon
author: anonymous
category: other
tools:
  - myrecon
install:
  apt: apt install -y myrecon
default_cmd: myrecon {target}
commands:
  scan: myrecon --scan {target}
```

Edit the file to match your actual tool, then:

```bash
[poseidon][]> module set myrecon
[poseidon][myrecon]> module run example.com scan
```

---

## Workspace Management

Workspaces keep your engagements completely isolated — separate folders, separate databases, separate targets and logs.

```bash
[poseidon][]> workspace create acme-corp
  Workspace 'acme-corp' created.

[poseidon][]> workspace list

  ==================================================
  Workspaces
  ==================================================
    acme-corp       (created: 2026-07-25 09:24:18, used: 2026-07-25 09:24:18)
    default        * (created: 2026-07-25 09:24:18, used: 2026-07-25 09:30:00)

[poseidon][]> workspace switch acme-corp
  Switched to workspace 'acme-corp'.

[poseidon][acme-corp]> set target 10.10.10.10
[poseidon][acme-corp]> set target api.acme.com
[poseidon][acme-corp]> workspace info

  =============================================
  Workspace: acme-corp
  =============================================
  Path:         workspaces/acme-corp/
  Database:     database/acme-corp.db
  Targets:      2 (10.10.10.10, api.acme.com)
  Commands:     3
  Module runs:  0
  Errors:       0
  Aliases:      0

[poseidon][acme-corp]> report
  # generates workspaces/acme-corp/report.txt
```

### What gets isolated per workspace

| Data | File |
|---|---|
| Targets | SQLite `targets` table |
| Aliases | SQLite `aliases` table |
| Proxy setting | SQLite `settings` table |
| Active module state | SQLite `settings` table |
| Command history | SQLite `logs` table |
| Module run history | SQLite `module_history` table |
| Output files | `workspaces/<name>/output/` |

---

## Database & Logging

### Per-Workspace SQLite

Every workspace has its own SQLite database at `database/<workspace>.db`.

```bash
sqlite3 database/acme-corp.db ".tables"
# aliases       logs              output_files   targets
# module_history  settings         workspaces
```

### Tables

| Table | Records |
|---|---|
| `settings` | Key-value config (proxy, active module) |
| `targets` | All targets added via `set target` |
| `aliases` | Per-workspace aliases |
| `logs` | Every command executed + system events |
| `module_history` | Every `module run` execution |
| `output_files` | Files generated by tool runs |
| `workspaces` | Workspace metadata (created, last used) |

### Query Your Activity

```bash
# Last 10 commands in the workspace
sqlite3 database/default.db "SELECT timestamp, message FROM logs WHERE type='command' ORDER BY id DESC LIMIT 10;"

# Module runs with status
sqlite3 database/default.db "SELECT timestamp, module, target, status FROM module_history ORDER BY id DESC LIMIT 10;"

# Error log
sqlite3 database/default.db "SELECT timestamp, message FROM logs WHERE level='ERROR';"

# Count by type
sqlite3 database/default.db "SELECT type, COUNT(*) FROM logs GROUP BY type;"
```

### Session Logging (File)

Session logging writes all commands to a timestamped file in `logs/`:

```bash
[poseidon][]> log on
  Session logging enabled.
[poseidon][]> log off
  Session logging disabled.

# Log written to logs/session_20260725_093000.log
```

---

## Target Management

```bash
# Add targets
[poseidon][]> set target example.com
[poseidon][]> set target scanme.org
[poseidon][]> set target 10.10.10.0/24

# List targets
[poseidon][]> targets
  Saved targets:
    1. example.com
    2. scanme.org
    3. 10.10.10.0/24

# Clear targets
[poseidon][]> targets clear
  All targets cleared.

# Run module against all targets
[poseidon][nmap]> module run *
  # Runs nmap against every saved target sequentially

# Run without arguments (auto-uses last target)
[poseidon][nmap]> module run
  Using last target: scanme.org
```

---

## Massive Scanning

Scan a huge number of targets at once without running the tool once per target.

### 1. Bulk-import targets from a file

```bash
# domains.txt — one target per line, '#' lines are ignored
example.com
scanme.org
gov.go.id
10.10.10.0/24

[poseidon][]> targets import domains.txt
  Imported 4 targets from domains.txt (appended to existing).

[poseidon][]> set target @domains.txt    # same thing, shorthand
[poseidon][]> set targets domains.txt    # also works

# Replace existing targets instead of appending
[poseidon][]> targets import domains.txt --clear
```

### 2. Run a MASSIVE scan

```bash
[poseidon][]> module set subfinder
[poseidon][subfinder]> module run mass
  =======================================================
  MASSIVE SCAN [subfinder] — 4 targets
  Targets file: workspaces/default/targets.txt
  =======================================================
  [subfinder] Running: subfinder -dL workspaces/default/targets.txt -o workspaces/default/output/subfinder_mass_20260811_201259.txt
```

Plugins with native mass support declare a `mass_cmd` that reads the targets file:

```yaml
# plugins/subfinder.yaml
mass_cmd: subfinder -dL {targets_file} -o {output}
```

| Plugin | mass command |
|---|---|
| subfinder | `subfinder -dL {targets_file} -o {output}` |
| dnsx | `dnsx -l {targets_file} -a -o {output}` |
| amass | `amass enum -df {targets_file} -o {output}` |
| findomain | `findomain -f {targets_file} -u {output}` |
| httpx | `httpx -l {targets_file} -sc -cl -title -o {output}` |
| nuclei | `nuclei -l {targets_file} -o {output}` |
| masscan | `masscan -iL {targets_file} -p1-65535 --rate 1000 -oJ {output}` |
| nmap | `nmap -sV -sC -iL {targets_file} -oN {output}` |
| naabu | `naabu -list {targets_file} -o {output}` |
| massdns | `cat {targets_file} \| massdns -r /etc/resolv.conf -t A -o S -w {output}` |
| puredns | `puredns resolve {targets_file} -o {output}` |
| katana | `katana -list {targets_file} -o {output}` |
| gau | `cat {targets_file} \| gau -o {output}` |
| waybackurls | `cat {targets_file} \| waybackurls -o {output}` |
| httprobe | `cat {targets_file} \| httprobe -o {output}` |
| hakrawler | `cat {targets_file} \| hakrawler -o {output}` |
| dalfox | `dalfox file {targets_file} -o {output}` |
| wafw00f | `wafw00f -i {targets_file} -o {output}` |
| whatweb | `whatweb -i {targets_file} --log-json={output}` |
| dirsearch | `dirsearch -l {targets_file} -o {output}` |
| mapcidr | `mapcidr -cl {targets_file} -o {output}` |
| asnmap | `asnmap -i {targets_file} -o {output}` |
| rustscan | `rustscan -a {targets} -o {output}` |
| zmap | `sudo zmap {targets} -p 80 -o {output}` |
| aquatone | `aquatone -urls {targets_file} -out {output}` |
| gowitness | `gowitness file -f {targets_file} --destination {output}` |
| crlfuzz | `crlfuzz -l {targets_file} -o {output}` |
| openredirex | `openredirex -l {targets_file} -o {output}` |

### 3. Fallback behaviour

Plugins without a `mass_cmd` automatically fall back to sequential per-target runs:

```bash
[poseidon][wpscan]> module run mass
  Plugin 'wpscan' has no native mass support.
  Falling back to sequential runs against 4 targets...
```

`module run *` also prefers mass mode automatically whenever the active plugin has a `mass_cmd`.

### New command variables

| Variable | Description |
|---|---|
| `{targets_file}` | Path to `workspaces/<ws>/targets.txt` containing all saved targets (one per line) |
| `{targets}` | All saved targets joined with spaces |

Mass scan output is written to `workspaces/<ws>/output/<tool>_mass_<timestamp>.txt`.

---

## Aliases

Create custom shortcuts per workspace:

```bash
[poseidon][]> alias fullscan='module set nmap && module run {target} full'
[poseidon][]> alias list
  fullscan         -> module set nmap && module run {target} full

[poseidon][]> fullscan scanme.org
  # Expands to: module set nmap && module run scanme.org full

[poseidon][]> unalias fullscan
  Alias 'fullscan' removed.
```

---

## Proxy Configuration

```bash
# Set proxy
[poseidon][]> set proxy http://127.0.0.1:8080
  Proxy set to http://127.0.0.1:8080

# The proxy is injected into the environment when running tools
# HTTP_PROXY and HTTPS_PROXY are set automatically

# Disable proxy
[poseidon][]> set proxy off
  Proxy disabled.
```

---

## Resource Scripts

Write a text file with commands, then execute them in sequence:

```bash
# recon.txt
module set subfinder
module run example.com
module set httpx
module run example.com
show options
workspace info
```

```bash
[poseidon][]> resource recon.txt
  Loading resource file: recon.txt

  [resource] > module set subfinder
  Module set to 'subfinder' ...

  [resource] > module run example.com
  ...
```

Lines starting with `#` are treated as comments and skipped.

---

## Report Generation

Generate a summary report for the current workspace:

```bash
[poseidon][]> report
=======================================================
  Poseidon Framework — Workspace Report
  Workspace: default
  Database:  default.db
  Generated: 2026-07-25 16:11:32
=======================================================

  Targets:        2
    - example.com
    - test.org
  Active module:  nmap
  Proxy:          http://proxy:8080

  Database Statistics:
    Commands logged:  42
    Module runs:      7
    Errors:           2
    Output files:     15
    Aliases:          3

  Output files:   15
    - nmap_example.com_20260725_140352.txt (613 bytes)
    - nuclei_example.com_20260725_141002.txt (1284 bytes)
    ...

=======================================================

  Report saved to: workspaces/default/report.txt
```

---

## Project Structure

```
poseidon-framework/
├── main.py                    # Entry point — loads framework
├── plugins/                   # YAML plugin definitions (212 files)
│   ├── nmap.yaml
│   ├── nuclei.yaml
│   ├── subfinder.yaml
│   └── ...
├── system/                    # Core framework engine
│   ├── __init__.py            # Public API exports
│   ├── input.py               # CLI input loop, command dispatch
│   ├── modular.py             # Module system, workspaces, aliases, state
│   └── output.py              # Error message formatting
├── utils/                     # Utility modules
│   ├── __init__.py
│   ├── database.py            # SQLite manager (schema, CRUD)
│   ├── banner.py              # ASCII banners
│   ├── spin.py                # Loading spinner
│   ├── clear.py               # Screen clear
│   └── messages.py            # Colors, exit/Ctrl+C messages
├── module/                    # Reserved for future module types
│   ├── __init__.py
│   └── main.py
├── function/                  # Reserved for future expansion
├── database/                  # SQLite databases (auto-created)
│   ├── default.db
│   ├── acme-corp.db
│   └── ...
├── workspaces/                # Workspace folders (auto-created)
│   ├── default/
│   │   ├── output/            # Tool output files
│   │   └── report.txt         # Workspace report
│   ├── acme-corp/
│   │   ├── output/
│   │   └── report.txt
│   └── ...
├── logs/                      # Session log files (optional)
│   └── session_*.log
└── README.md
```

---

## FAQ

**Q: Do I need to install all 212 tools?**
No. Tools are checked at runtime — if a tool is missing, you'll be prompted to install it (or you can use `install <plugin>`). Only install what you actually use.

**Q: Can I use this without root?**
Yes. The framework itself runs as a regular user. Some tools (nmap SYN scan, tcpdump, aircrack-ng) require sudo — you'll be prompted when needed.

**Q: How do I add my own tool?**
Use `module create <name>` to generate a YAML template, then edit it. Drop it in `plugins/` and it's immediately available.

**Q: Does this replace individual tools?**
No. Poseidon is a wrapper — it calls the actual tools via subprocess. You still need the tools installed. What Poseidon provides is a unified interface, workspace isolation, activity logging, and a streamlined workflow.

**Q: Can I use this for CTFs?**
Yes. Quick module switching, target persistence, and workspace isolation make it great for CTF environments where you're juggling multiple challenges.

**Q: Where is my data stored?**
- Database: `database/<workspace>.db`
- Tool output: `workspaces/<workspace>/output/`
- Session logs: `logs/session_*.log` (optional, `log on`)
- Reports: `workspaces/<workspace>/report.txt`

**Q: Can I run commands in parallel?**
Not natively. Use `module run *` for sequential runs. For parallel execution, use the `rush` plugin or shell multitasking (`!` prefix).

---

<div align="center">
  <br>
  <p><strong>Poseidon Framework</strong> — Made with ❤️ and a broken heart by lyxsec</p>
  <p>
    <a href="https://github.com/lyxsec/poseidon-framework/issues">Report Issue</a>
    ·
    <a href="https://github.com/lyxsec/poseidon-framework">GitHub</a>
  </p>
  <br>
</div>
