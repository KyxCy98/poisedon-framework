import os
import sys
import subprocess
import shutil
import yaml
from datetime import datetime
from utils.messages import color, c
from utils.database import (
    setting_set, setting_get,
    targets_list, target_add, targets_import, target_clear,
    aliases_all, alias_set_db, alias_remove,
    module_log, output_log, log, log_error, log_command, log_workspace,
    workspace_register, workspace_list_db, workspace_delete_db,
    workspace_stats, get_db, close_all,
)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
PLUGIN_DIR = os.path.join(BASE_DIR, "plugins")
WORKSPACE_DIR = os.path.join(BASE_DIR, "workspaces")

_loaded_module = None
_current_workspace = "default"

def get_active_workspace():
    return _current_workspace

def _ensure_workspace():
    ws = os.path.join(WORKSPACE_DIR, _current_workspace)
    os.makedirs(ws, exist_ok=True)
    os.makedirs(os.path.join(ws, "output"), exist_ok=True)
    return ws

def _output_path(tool_name, target):
    ws_path = _ensure_workspace()
    out_dir = os.path.join(ws_path, "output")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_target = target.replace("/", "_").replace(":", "_")
    path = os.path.join(out_dir, f"{tool_name}_{safe_target}_{ts}.txt")
    return path

def _mass_output_path(tool_name):
    ws_path = _ensure_workspace()
    out_dir = os.path.join(ws_path, "output")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(out_dir, f"{tool_name}_mass_{ts}.txt")

def _targets_file():
    ws_path = _ensure_workspace()
    path = os.path.join(ws_path, "targets.txt")
    with open(path, "w") as f:
        for t in get_targets():
            f.write(t.strip() + "\n")
    return path

# ── Workspace ──
def workspace_create(name):
    global _current_workspace
    if not name:
        print("  Usage: workspace create <name>")
        return
    path = os.path.join(WORKSPACE_DIR, name)
    if os.path.isdir(path):
        print(f"  Workspace '{name}' already exists.")
        return
    os.makedirs(path)
    os.makedirs(os.path.join(path, "output"))
    get_db(name)  # create database file
    workspace_register(name)
    log_workspace(_current_workspace, f"Workspace created: {name}")
    print(f"  Workspace '{name}' created.")

def workspace_switch(name):
    global _current_workspace
    if not name:
        print("  Usage: workspace switch <name>")
        return
    path = os.path.join(WORKSPACE_DIR, name)
    if not os.path.isdir(path):
        print(f"  Error: Workspace '{name}' does not exist. Create it first.")
        return
    log_workspace(_current_workspace, f"Workspace switched: {name}")
    _current_workspace = name
    get_db(name)  # ensure database file exists
    workspace_register(name)
    load_state()
    print(f"  Switched to workspace '{name}'.")

def workspace_list():
    rows = workspace_list_db()
    if not rows:
        # fallback: scan filesystem
        if not os.path.isdir(WORKSPACE_DIR):
            print("  No workspaces found.")
            return
        dirs = sorted(d for d in os.listdir(WORKSPACE_DIR) if os.path.isdir(os.path.join(WORKSPACE_DIR, d)))
        if not dirs:
            print("  No workspaces found.")
            return
        print("\n  Workspaces:")
        for d in dirs:
            marker = " *" if d == _current_workspace else ""
            print(f"    {d}{marker}")
        print()
        return

    print(f"\n  {'='*50}")
    print(f"  Workspaces")
    print(f"  {'='*50}")
    for r in rows:
        marker = " *" if r["name"] == _current_workspace else ""
        print(f"    {r['name']:15s}{marker}  (created: {r['created']}, used: {r['last_used']})")
    print()

def workspace_delete(name):
    global _current_workspace
    if not name:
        print("  Usage: workspace delete <name>")
        return
    if name == "default":
        print("  Cannot delete the default workspace.")
        return
    path = os.path.join(WORKSPACE_DIR, name)
    if not os.path.isdir(path):
        print(f"  Error: Workspace '{name}' does not exist.")
        return
    shutil.rmtree(path)
    workspace_delete_db(name)
    if _current_workspace == name:
        _current_workspace = "default"
        load_state()
    log_workspace(_current_workspace, f"Workspace deleted: {name}")
    print(f"  Workspace '{name}' deleted.")

def workspace_info():
    ws_path = _ensure_workspace()
    out_dir = os.path.join(ws_path, "output")
    out_count = len([f for f in os.listdir(out_dir) if os.path.isfile(os.path.join(out_dir, f))]) if os.path.isdir(out_dir) else 0
    stats = workspace_stats(_current_workspace)
    targets = get_targets()

    print(f"\n  {'='*45}")
    print(f"  Workspace: {_current_workspace}")
    print(f"  {'='*45}")
    print(f"  Path:         {ws_path}")
    print(f"  Database:     {os.path.join(BASE_DIR, 'database', _current_workspace)}.db")
    print(f"  Targets:      {len(targets)} ({', '.join(targets) if targets else 'none'})")
    print(f"  Output files:  {out_count}")
    print(f"  Commands:     {stats.get('commands', 0)}")
    print(f"  Module runs:  {stats.get('modules', 0)}")
    print(f"  Errors:       {stats.get('errors', 0)}")
    print(f"  Aliases:      {stats.get('aliases', 0)}")
    print()

# ── Plugins ──
def _list_plugins():
    if not os.path.isdir(PLUGIN_DIR):
        return []
    res = []
    for f in sorted(os.listdir(PLUGIN_DIR)):
        if f.endswith(".yaml") or f.endswith(".yml"):
            res.append(f.rsplit(".", 1)[0])
    return res

def _load_plugin(name):
    for ext in (".yaml", ".yml"):
        path = os.path.join(PLUGIN_DIR, name + ext)
        if os.path.isfile(path):
            with open(path) as f:
                return yaml.safe_load(f)
    return None

def _detect_pkg_manager():
    for cmd in ["apt-get", "apt", "brew", "pacman", "dnf", "yum", "zypper"]:
        if shutil.which(cmd):
            return cmd
    return None

def _check_tools(data):
    tools = data.get("tools", [])
    return [t for t in tools if not shutil.which(t)]

def _prompt_install(data):
    name = data.get("name", "?")
    install = data.get("install", {})
    if not install:
        print(f"  No install instructions for '{name}'.")
        return

    print(f"\n  Tool(s) missing for plugin '{name}'.")
    for method, cmd in install.items():
        print(f"    [{method}] {cmd}")

    try:
        resp = input("  Install now? [y/N] ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return

    if resp not in ("y", "yes"):
        print("  Skipped installation.")
        return

    pkg = _detect_pkg_manager()
    sudo_prefix = ""
    if pkg in ("apt-get", "apt", "pacman", "dnf", "yum", "zypper"):
        if os.geteuid() != 0:
            sudo_prefix = "sudo "
        method = "apt" if pkg == "apt-get" else pkg
        cmd = install.get(method, install.get("apt", list(install.values())[0]))
        full_cmd = f"{sudo_prefix}{cmd}"
    else:
        method = list(install.keys())[0]
        cmd = install[method]
        full_cmd = cmd

    print(f"  Installing via [{method}]: {full_cmd}")
    try:
        subprocess.run(full_cmd, shell=True)
    except Exception as e:
        log_error(_current_workspace, f"Install failed for {name}: {e}")
        print(f"  Installation failed: {e}")

def module_install(name, skip_confirm=False):
    data = _load_plugin(name)
    if data is None:
        print(f"  Error: Plugin '{name}' not found.")
        return
    missing = _check_tools(data)
    if not missing:
        print(f"  All tools for '{name}' are already installed.")
        return
    print(f"  Missing tools for '{name}': {', '.join(missing)}")
    if skip_confirm:
        _prompt_install(data)
    else:
        _prompt_install(data)

def get_active_module():
    global _loaded_module
    if _loaded_module is None:
        return None
    return _loaded_module.get("name")

def get_targets():
    return targets_list(_current_workspace)

def set_target(value):
    if value.startswith("@") and os.path.isfile(value[1:]):
        import_targets(value[1:])
        return
    target_add(_current_workspace, value)
    print(f"  Target set: {value}")

def import_targets(filepath, clear=False):
    if not os.path.isfile(filepath):
        print(f"  Error: Target file '{filepath}' not found.")
        return
    if clear:
        target_clear(_current_workspace)
    values = []
    with open(filepath) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                values.append(line)
    if not values:
        print(f"  No targets found in '{filepath}'.")
        return
    targets_import(_current_workspace, values)
    print(f"  Imported {len(values)} targets from {filepath} ({'cleared existing targets' if clear else 'appended to existing'}).")

def clear_targets():
    target_clear(_current_workspace)
    print("  All targets cleared.")

def set_proxy(url):
    if not url or url == "off":
        setting_set(_current_workspace, "proxy", "")
        print("  Proxy disabled.")
    else:
        setting_set(_current_workspace, "proxy", url)
        print(f"  Proxy set to {url}")

def get_proxy():
    val = setting_get(_current_workspace, "proxy", "")
    return val or None

# ── Aliases ──
def alias_set(name, cmd):
    alias_set_db(_current_workspace, name, cmd)

def alias_list():
    aliases = aliases_all(_current_workspace)
    if not aliases:
        print("  No aliases defined.")
        return
    print("  Aliases:")
    for k, v in aliases.items():
        print(f"    {k:15s} -> {v}")

def alias_unset(name):
    aliases = aliases_all(_current_workspace)
    if name in aliases:
        alias_remove(_current_workspace, name)
        print(f"  Alias '{name}' removed.")
    else:
        print(f"  Error: Alias '{name}' not found.")

def get_aliases():
    return aliases_all(_current_workspace)

# ── Module commands ──
def module_list():
    plugins = _list_plugins()
    if not plugins:
        print("\n  No plugins found in plugins/ directory.\n")
        return

    cats = {}
    for p in plugins:
        data = _load_plugin(p)
        cat = data.get("category", "other") if data else "other"
        cats.setdefault(cat, []).append((p, data))

    print(f"\n  {'='*50}")
    print(f"  Available plugins ({len(plugins)} total)")
    print(f"  {'='*50}")
    for cat in sorted(cats):
        print(f"\n  [{cat.upper()}]")
        for name, data in cats[cat]:
            desc = data.get("description", "") if data else ""
            print(f"    {name:15s} {desc}")
    print()

def module_set(name):
    global _loaded_module
    if not name:
        print("  Usage: module set <plugin_name>")
        return None
    data = _load_plugin(name)
    if data is None:
        print(f"  Error: Plugin '{name}' not found.")
        print("  Use 'module list' to see available plugins.")
        return None
    _loaded_module = data
    setting_set(_current_workspace, "active_module", name)
    log(_current_workspace, "INFO", "module", f"Module set: {name}")
    print(f"  Module set to '{name}' ({data.get('description', '')})")
    return name

def module_unset():
    global _loaded_module
    if _loaded_module is None:
        print("  No module is currently set.")
        return
    name = _loaded_module.get("name")
    _loaded_module = None
    setting_set(_current_workspace, "active_module", "")
    log(_current_workspace, "INFO", "module", f"Module unset: {name}")
    print(f"  Module '{name}' unset.")

def module_run(target=None, subcmd=None):
    global _loaded_module
    if _loaded_module is None:
        print("  Error: No module set. Use 'module set <name>' first.")
        return

    if not target:
        targets = get_targets()
        if targets:
            target = targets[-1]
            print(f"  Using last target: {target}")
        else:
            print("  Usage: module run <target> [subcommand]")
            print("  Or set a target first with: set target <value>")
            return

    missing = _check_tools(_loaded_module)
    if missing:
        print(f"  Warning: Tools not found: {', '.join(missing)}")
        print("  Use 'install' command to install missing tools.")
        try:
            resp = input("  Try running anyway? [y/N] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if resp not in ("y", "yes"):
            return

    cmd_template = None
    if subcmd:
        cmds = _loaded_module.get("commands", {})
        if subcmd in cmds:
            cmd_template = cmds[subcmd]
        else:
            print(f"  Error: Subcommand '{subcmd}' not found in module '{_loaded_module.get('name', '?')}'.")
            available = ', '.join(cmds.keys()) if cmds else '(none)'
            print(f"  Available subcommands: {available}")
            return
    else:
        cmd_template = _loaded_module.get("default_cmd")
        if not cmd_template:
            print(f"  Error: No default command and no subcommand specified.")
            return

    tool_name = _loaded_module.get("name", "tool")
    output_file = _output_path(tool_name, target)
    proxy = get_proxy()
    tlist = get_targets()

    vars_map = {
        "target": target,
        "targets": " ".join(tlist) if tlist else target,
        "targets_file": _targets_file(),
        "output": output_file,
        "workspace": _current_workspace,
        "proxy": proxy or "",
        "extra": subcmd or "",
    }
    try:
        full_cmd = cmd_template.format(**vars_map)
    except KeyError as e:
        print(f"  Error: Unknown variable {e} in command template.")
        return

    full_cmd = full_cmd.strip()
    print(f"  [{tool_name}] Running: {full_cmd}")

    env = os.environ.copy()
    if proxy:
        env["HTTP_PROXY"] = proxy
        env["HTTPS_PROXY"] = proxy

    try:
        subprocess.run(full_cmd, shell=True, env=env)
        status = "success"
    except Exception as e:
        status = "error"
        log_error(_current_workspace, f"Command failed [{tool_name}]: {e}")
        print(f"  Error executing command: {e}")

    module_log(_current_workspace, tool_name, subcmd or "", target, status)
    if os.path.isfile(output_file):
        size = os.path.getsize(output_file)
        output_log(_current_workspace, output_file, tool_name, target, size)

def module_run_mass(subcmd=None):
    """Run the active module in MASSIVE mode against all saved targets at once.

    Uses the plugin's `mass_cmd` (or the `mass` subcommand) which reads a
    targets file ({targets_file}), producing a single combined output file
    (like subfinder_jakarta.go.id_<ts>.txt). Falls back to sequential
    per-target runs when the plugin has no native mass support.
    """
    global _loaded_module
    if _loaded_module is None:
        print("  Error: No module set. Use 'module set <name>' first.")
        return

    targets = get_targets()
    if not targets:
        print("  No targets set. Use 'set target <value>' or 'targets import <file>' first.")
        return

    mass_cmd = _loaded_module.get("mass_cmd")
    if not mass_cmd:
        cmds = _loaded_module.get("commands", {})
        if "mass" in cmds:
            mass_cmd = cmds["mass"]

    if not mass_cmd:
        print(f"  Plugin '{_loaded_module.get('name', '?')}' has no native mass support.")
        print(f"  Falling back to sequential runs against {len(targets)} targets...")
        module_run_all(subcmd)
        return

    missing = _check_tools(_loaded_module)
    if missing:
        print(f"  Warning: Tools not found: {', '.join(missing)}")
        print("  Use 'install' command to install missing tools.")
        try:
            resp = input("  Try running anyway? [y/N] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if resp not in ("y", "yes"):
            return

    tool_name = _loaded_module.get("name", "tool")
    output_file = _mass_output_path(tool_name)
    targets_file = _targets_file()
    proxy = get_proxy()

    vars_map = {
        "target": " ".join(targets),
        "targets": " ".join(targets),
        "targets_file": targets_file,
        "output": output_file,
        "workspace": _current_workspace,
        "proxy": proxy or "",
        "extra": subcmd or "",
    }
    try:
        full_cmd = mass_cmd.format(**vars_map)
    except KeyError as e:
        print(f"  Error: Unknown variable {e} in mass command template.")
        return

    full_cmd = full_cmd.strip()
    print(f"\n  {'='*55}")
    print(f"  MASSIVE SCAN [{tool_name}] — {len(targets)} targets")
    print(f"  Targets file: {targets_file}")
    print(f"  {'='*55}")
    print(f"  [{tool_name}] Running: {full_cmd}")

    env = os.environ.copy()
    if proxy:
        env["HTTP_PROXY"] = proxy
        env["HTTPS_PROXY"] = proxy

    try:
        subprocess.run(full_cmd, shell=True, env=env)
        status = "success"
    except Exception as e:
        status = "error"
        log_error(_current_workspace, f"Mass command failed [{tool_name}]: {e}")
        print(f"  Error executing command: {e}")

    module_log(_current_workspace, tool_name, f"mass:{subcmd or 'default'}", ",".join(targets), status)
    if os.path.isfile(output_file):
        size = os.path.getsize(output_file)
        output_log(_current_workspace, output_file, tool_name, "mass", size)
        print(f"\n  [{tool_name}] Output ({size} bytes): {output_file}")

def module_run_all(subcmd=None):
    targets = get_targets()
    if not targets:
        print("  No targets set. Use 'set target <value>' first.")
        return
    if _loaded_module is not None and _loaded_module.get("mass_cmd"):
        module_run_mass(subcmd)
        return
    for t in targets:
        print(f"\n  {'='*50}")
        module_run(t, subcmd)

def _format_info(data):
    name = data.get("name", "?")
    desc = data.get("description", "")
    author = data.get("author", "?")
    cat = data.get("category", "?")
    cmds = data.get("commands", {})
    default = data.get("default_cmd", "")
    mass = data.get("mass_cmd", "")
    tools = data.get("tools", [])
    install = data.get("install", {})

    missing = [t for t in tools if not shutil.which(t)]
    installed = len(missing) == 0
    icon = color("✔", c.green) if installed else color("✘", c.red)

    lines = f"""
  {'='*45}
  {color('Module Info', c.bold)}
  {'='*45}
  Name        : {name}
  Category    : {cat.upper() if cat else '?'}
  Installed   : {icon} {'Yes' if installed else f'No ({len(missing)} missing)'}
  Author      : {author}
"""
    if desc:
        lines += f"  {'='*45}\n"
        lines += f"  {color('Description', c.bold)}\n"
        lines += f"  {desc}\n"
    if tools:
        lines += f"\n  {'='*45}\n"
        lines += f"  {color('Tools', c.bold)}\n"
        for t in tools:
            tok = color("✔", c.green) if shutil.which(t) else color("✘", c.red)
            lines += f"    {tok} {t}\n"
    if default or cmds or mass:
        lines += f"\n  {'='*45}\n"
        lines += f"  {color('Commands', c.bold)}\n"
        lines += f"  {'─'*45}\n"
        if default:
            lines += f"    default     {default}\n"
        for k, v in cmds.items():
            lines += f"    {k:12s} {v}\n"
        if mass:
            lines += f"    mass        {mass}\n"
    if install:
        lines += f"\n  {'='*45}\n"
        lines += f"  {color('Install', c.bold)}\n"
        for method, cmd in install.items():
            lines += f"    [{method}] {cmd}\n"
    lines += "\n"
    return lines

def module_info(name=None):
    if name:
        data = _load_plugin(name)
        if data is None:
            print(f"  Error: Plugin '{name}' not found.")
            return
        print(_format_info(data), end="")
        return
    global _loaded_module
    if _loaded_module is None:
        print("  No module is currently set. Use 'module info <name>' to view any plugin.")
        return
    print(_format_info(_loaded_module), end="")

def module_show(name):
    if not name:
        print("  Usage: module show <plugin_name>")
        return
    data = _load_plugin(name)
    if data is None:
        print(f"  Error: Plugin '{name}' not found.")
        return
    print(f"\n  {'='*45}")
    print(f"  Plugin: {name}")
    print(f"  {'='*45}")
    for k, v in data.items():
        if isinstance(v, dict):
            print(f"  {k}:")
            for sk, sv in v.items():
                print(f"    {sk:15s} {sv}")
        elif isinstance(v, list):
            print(f"  {k:15s} {', '.join(v)}")
        else:
            print(f"  {k:15s} {v}")
    print()

# ── Module Doctor ──
def module_doctor(name=None):
    if name:
        data = _load_plugin(name)
        if data is None:
            print(f"  Error: Plugin '{name}' not found.")
            return
    else:
        global _loaded_module
        if _loaded_module is None:
            print("  No module selected. Use 'doctor <name>' to check a specific plugin.")
            return
        data = _loaded_module

    mod_name = data.get("name", "?")
    tools = data.get("tools", [])
    ws = _current_workspace
    ws_path = os.path.join(WORKSPACE_DIR, ws)
    out_dir = os.path.join(ws_path, "output")
    targets = get_targets()

    checks = []
    all_pass = True

    for t in tools:
        ok = shutil.which(t) is not None
        if not ok:
            all_pass = False
        icon = color("✔", c.green) if ok else color("✘", c.red)
        label = f"binary '{t}' installed"
        checks.append((icon, label, ok))

    out_ok = os.path.isdir(out_dir)
    if not out_ok:
        all_pass = False
    checks.append((color("✔", c.green) if out_ok else color("✘", c.red), "output directory exists", out_ok))

    target_ok = len(targets) > 0
    if not target_ok:
        all_pass = False
    checks.append((color("✔", c.green) if target_ok else color("✘", c.red), "target(s) configured", target_ok))

    ws_ok = os.path.isdir(ws_path)
    if not ws_ok:
        all_pass = False
    checks.append((color("✔", c.green) if ws_ok else color("✘", c.red), "workspace active", ws_ok))

    print(f"\n  {'='*45}")
    print(f"  {color('Doctor Report', c.bold)}  —  {mod_name}")
    print(f"  {'='*45}")
    for icon, label, _ in checks:
        print(f"    {icon} {label}")
    print()
    ready_icon = color("✔", c.green) if all_pass else color("✘", c.red)
    print(f"  Ready   : {ready_icon} {'Yes' if all_pass else 'No'}")
    print()

# ── Module Examples ──
def module_examples(name=None):
    if name:
        data = _load_plugin(name)
        if data is None:
            print(f"  Error: Plugin '{name}' not found.")
            return
    else:
        global _loaded_module
        if _loaded_module is None:
            print("  No module selected. Use 'module examples <name>' to see examples.")
            return
        data = _loaded_module

    mod_name = data.get("name", "?")
    default = data.get("default_cmd", "")
    cmds = data.get("commands", {})

    lines = [f"\n  {'='*45}",
             f"  {color('Usage Examples', c.bold)}  —  {mod_name}",
             f"  {'='*45}",
             f""]
    if default:
        lines.append(f"  # Default scan")
        lines.append(f"  module run https://example.com")
        lines.append(f"")

    for sub in sorted(cmds.keys()):
        lines.append(f"  # {sub}")
        lines.append(f"  module run https://example.com {sub}")
        lines.append(f"")

    if get_targets():
        lines.append(f"  # Run against all saved targets")
        lines.append(f"  module run *")
        lines.append(f"")

    if _loaded_module.get("mass_cmd") or "mass" in (data or {}).get("commands", {}):
        lines.append(f"  # MASSIVE scan — one shot against ALL saved targets (uses list file)")
        lines.append(f"  module run mass")
        lines.append(f"  mass")
        lines.append(f"")

    lines.append(f"  # Bulk import many targets from a file, then mass scan")
    lines.append(f"  targets import /path/to/domains.txt")
    lines.append(f"  module run mass")
    lines.append(f"")

    lines.append(f"  # Set target first, then run")
    lines.append(f"  set target https://example.com")
    lines.append(f"  module run")
    lines.append(f"")

    for l in lines:
        print(l)

# ── Environment Check ──
def check_env():
    deps = [
        ("python3",   "python3 --version"),
        ("python3",   "python3 -c 'import sqlite3; print(\"OK\")'", "sqlite3"),
    ]
    extra_bins = [
        "nmap", "curl", "git", "pip", "pip3",
        "cargo", "npm", "wget", "jq",
    ]
    print(f"\n  {'='*45}")
    print(f"  {color('Environment Check', c.bold)}")
    print(f"  {'='*45}")
    print(f"  {color('Core', c.cyan)}")
    py_ok = shutil.which("python3") is not None
    print(f"    {color('✔', c.green) if py_ok else color('✘', c.red)} Python3   {f'({sys.version.split()[0]})' if py_ok else ''}")
    if py_ok:
        try:
            import sqlite3
            sq_ok = True
        except ImportError:
            sq_ok = False
        print(f"    {color('✔', c.green) if sq_ok else color('✘', c.red)} SQLite3")
    print(f"    {color('✔', c.green) if shutil.which('yaml') or True else ''} PyYAML    (loaded)")
    print(f"\n  {color('Runtimes', c.cyan)}")
    for b in ["go", "docker", "rustc", "node"]:
        ok = shutil.which(b) is not None
        print(f"    {color('✔', c.green) if ok else color('✘', c.red)} {b:10s}")
    print(f"\n  {color('Common Tools', c.cyan)}")
    for b in extra_bins:
        ok = shutil.which(b) is not None
        print(f"    {color('✔', c.green) if ok else color('✘', c.red)} {b:10s}")
    print()

# ── Show Stats ──
def show_stats():
    plugins = _list_plugins()
    if not plugins:
        print("  No plugins found.")
        return

    cats = {}
    total_installed = 0
    for p in plugins:
        data = _load_plugin(p)
        cat = data.get("category", "other") if data else "other"
        cat_lower = cat.lower()
        cats.setdefault(cat_lower, {"total": 0, "installed": 0, "missing": 0})
        cats[cat_lower]["total"] += 1
        if data:
            missing = _check_tools(data)
            if len(missing) == 0:
                cats[cat_lower]["installed"] += 1
                total_installed += 1
            else:
                cats[cat_lower]["missing"] += 1
        else:
            cats[cat_lower]["missing"] += 1

    total = len(plugins)
    total_missing = total - total_installed

    print(f"""
  {'='*45}
  {color('Plugin Statistics', c.bold)}
  {'='*45}
  Installed    : {color(f'{total_installed} / {total}', c.green) if total_installed == total else color(f'{total_installed} / {total}', c.yellow)}
  Missing      : {color(str(total_missing), c.red) if total_missing > 0 else color('0', c.green)}

  {color('By Category', c.bold)}
  {'─'*45}""")
    for cat in sorted(cats):
        c_info = cats[cat]
        label = cat.upper()
        frac = f"{c_info['installed']}/{c_info['total']}"
        bar_len = 20
        filled = int((c_info['installed'] / c_info['total']) * bar_len) if c_info['total'] > 0 else 0
        bar = color("█" * filled + "░" * (bar_len - filled), c.green if c_info['installed'] == c_info['total'] else c.yellow if c_info['installed'] > 0 else c.red)
        print(f"    {label:12s} {frac:>7s}  {bar}")
    print()

# ── Search ──
def _score_plugin(name, data, kw_parts):
    name_lower = name.lower()
    text_lower = yaml.dump(data).lower()
    cat_lower = data.get("category", "").lower()
    desc_lower = data.get("description", "").lower()
    score = 0
    for kw in kw_parts:
        if kw == name_lower:
            score += 100
        elif name_lower.startswith(kw):
            score += 60
        elif kw in name_lower:
            score += 40
        if kw in cat_lower:
            score += 20
        if kw in desc_lower:
            score += 10
        elif kw in text_lower:
            score += 5
    return score

def module_search(raw=None):
    if not raw:
        print("  Usage: search <keyword> [--installed] [--missing]")
        return
    parts = raw.split()
    flags = []
    keywords = []
    for p in parts:
        if p in ("--installed", "--missing"):
            flags.append(p)
        else:
            keywords.append(p)
    if not keywords:
        print("  Usage: search <keyword> [--installed] [--missing]")
        return
    kw_parts = [k.lower() for k in keywords]
    plugins = _list_plugins()
    results = []
    for p in plugins:
        data = _load_plugin(p)
        if not data:
            continue
        score = _score_plugin(p, data, kw_parts)
        if score > 0:
            results.append((score, p, data))
    if not results:
        print(f"  No plugins matching '{' '.join(keywords)}'.")
        return
    results.sort(key=lambda x: -x[0])
    total = len(results)
    installed_flag = "--installed" in flags
    missing_flag = "--missing" in flags
    if installed_flag or missing_flag:
        filtered = []
        for score, p, data in results:
            missing = _check_tools(data)
            is_installed = len(missing) == 0
            if installed_flag and is_installed:
                filtered.append((score, p, data, True))
            elif missing_flag and not is_installed:
                filtered.append((score, p, data, False))
        results = filtered
    else:
        results_aug = []
        for score, p, data in results:
            missing = _check_tools(data)
            results_aug.append((score, p, data, len(missing) == 0))
        results = results_aug
    if not results:
        print(f"  No plugins matching filter.")
        return
    print(f"\n  Found {len(results)} plugin(s) matching '{' '.join(keywords)}'{' (installed only)' if installed_flag else ''}{' (missing only)' if missing_flag else ''}:")
    for score, name, data, installed in results:
        desc = data.get("description", "")
        cat = data.get("category", "")
        icon = color("✔", c.green) if installed else color("✘", c.red)
        print(f"    {icon} [{cat:10s}] {name:15s} {desc}")
    print()

# ── Save / Load state ──
def save_state():
    print("  Workspace state saved to database.")

def load_state():
    global _loaded_module
    mod_name = setting_get(_current_workspace, "active_module", "")
    if mod_name:
        data = _load_plugin(mod_name)
        if data:
            _loaded_module = data

# ── Show options ──
def show_options():
    mod_name = get_active_module()
    targets = get_targets()
    proxy = get_proxy()
    aliases = get_aliases()

    print(f"\n  {'='*45}")
    print(f"  Poseidon Framework — Global Settings")
    print(f"  {'='*45}")
    print(f"  Workspace:       {_current_workspace}")
    print(f"  Database:        {os.path.join(BASE_DIR, 'database', _current_workspace)}.db")
    print(f"  Targets:         {len(targets)} ({', '.join(targets) if targets else 'none'})")
    print(f"  Proxy:           {proxy or '(none)'}")
    print(f"  Active module:   {mod_name or '(none)'}")
    print(f"  Aliases:         {len(aliases)}")
    print()

# ── Report ──
def generate_report():
    ws_path = _ensure_workspace()
    out_dir = os.path.join(ws_path, "output")
    report_path = os.path.join(ws_path, "report.txt")
    stats = workspace_stats(_current_workspace)
    targets = get_targets()

    lines = []
    lines.append("=" * 55)
    lines.append("  Poseidon Framework — Workspace Report")
    lines.append(f"  Workspace: {_current_workspace}")
    lines.append(f"  Database:  {_current_workspace}.db")
    lines.append(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("=" * 55)
    lines.append(f"")
    lines.append(f"  Targets:        {len(targets)}")
    for t in targets:
        lines.append(f"    - {t}")
    lines.append(f"  Active module:  {get_active_module() or '(none)'}")
    lines.append(f"  Proxy:          {get_proxy() or '(none)'}")
    lines.append(f"")
    lines.append(f"  Database Statistics:")
    lines.append(f"    Commands logged:  {stats.get('commands', 0)}")
    lines.append(f"    Module runs:      {stats.get('modules', 0)}")
    lines.append(f"    Errors:           {stats.get('errors', 0)}")
    lines.append(f"    Output files:     {stats.get('output_files', 0)}")
    lines.append(f"    Aliases:          {stats.get('aliases', 0)}")
    lines.append(f"")

    output_files = sorted(os.listdir(out_dir)) if os.path.isdir(out_dir) else []
    lines.append(f"  Output files:   {len(output_files)}")
    for f in output_files:
        fpath = os.path.join(out_dir, f)
        size = os.path.getsize(fpath) if os.path.isfile(fpath) else 0
        lines.append(f"    - {f} ({size} bytes)")
    lines.append(f"")
    lines.append("=" * 55)

    content = "\n".join(lines)
    with open(report_path, "w") as f:
        f.write(content)
    print(content)
    print(f"\n  Report saved to: {report_path}")

# ── Resource (batch script) ──
def run_resource(filepath):
    if not filepath:
        print("  Usage: resource <file>")
        return
    if not os.path.isfile(filepath):
        print(f"  Error: File '{filepath}' not found.")
        return
    print(f"  Loading resource file: {filepath}")
    with open(filepath) as f:
        lines = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
    from .input import _execute_command
    for line in lines:
        print(f"\n  [resource] > {line}")
        _execute_command(line)

# ── Check update ──
def check_update():
    print("  Checking for updates...")
    try:
        import urllib.request
        import json
        url = "https://api.github.com/repos/KyxCy98/poseidon-framework/releases/latest"
        req = urllib.request.Request(url, headers={"User-Agent": "Poseidon"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.load(resp)
            tag = data.get("tag_name", "unknown")
            print(f"  Latest version: {tag}")
            print(f"  Release: {data.get('html_url', '#')}")
    except Exception as e:
        print(f"  Could not check for updates: {e}")
        print("  Visit: https://github.com/KyxCy98/poseidon-framework")

# ── Module create ──
def module_create(name):
    if not name:
        print("  Usage: module create <plugin_name>")
        return
    if not name.isalnum() and not name.replace("-", "").replace("_", "").isalnum():
        print("  Error: Plugin name can only contain letters, numbers, hyphens, and underscores.")
        return
    if _load_plugin(name) is not None:
        print(f"  Error: Plugin '{name}' already exists.")
        return

    template = {
        "name": name,
        "description": f"Description for {name}",
        "author": "anonymous",
        "category": "other",
        "tools": [name],
        "install": {"apt": f"apt install -y {name}"},
        "default_cmd": f"{name} {{target}}",
        "commands": {"scan": f"{name} --scan {{target}}"},
    }
    path = os.path.join(PLUGIN_DIR, name + ".yaml")
    with open(path, "w") as f:
        yaml.dump(template, f, default_flow_style=False, sort_keys=False)
    print(f"  Plugin '{name}' created at plugins/{name}.yaml")
    print(f"  Edit it to customize commands, then use 'module set {name}'")

def module():
    print("""
  MODULE COMMANDS:
    module list              List all available plugins (grouped by category)
    module set <name>        Set active plugin
    module unset             Unset active plugin (exit module)
    module info [name]       Show module details (active or by name)
    module doctor [name]     Check module readiness (binary, output, targets)
    module examples [name]   Show usage examples
    module run <target> [s]  Run plugin with target and optional subcommand
    module run * [s]         Run against all saved targets (mass mode if supported)
    module run mass [s]      MASSIVE scan — all targets in one shot (list-file mode)
    module show <name>       Show raw YAML content of a plugin
    module create <name>     Create a new custom plugin template
    module help              Show this menu

  FRAMEWORK COMMANDS:
    search <keyword>         Search plugins by name, description, or command
    show options             Show all current framework settings
    show stats               Show plugin installation statistics
    check                    Check environment dependencies
    save                     Save current workspace state
    report                   Generate workspace report
    resource <file>          Run commands from a resource script
    update                   Check for framework updates
    back                     Go back (unset current module)

  MASSIVE SCANNING:
    targets import <file>    Bulk-load many targets from a file (one per line)
    set target @<file>       Shorthand for importing targets from a file
    mass [s]                 Shortcut for module run mass
    module run *             Runs mass mode automatically when plugin supports it

  Variables in commands: {target} {targets} {targets_file} {output} {workspace} {proxy} {extra}
    """)
