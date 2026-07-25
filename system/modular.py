import os
import subprocess
import shutil
import yaml
from datetime import datetime
from utils.database import (
    setting_set, setting_get,
    targets_list, target_add, target_clear,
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
    target_add(_current_workspace, value)
    print(f"  Target set: {value}")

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

    vars_map = {
        "target": target,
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

def module_run_all(subcmd=None):
    targets = get_targets()
    if not targets:
        print("  No targets set. Use 'set target <value>' first.")
        return
    for t in targets:
        print(f"\n  {'='*50}")
        module_run(t, subcmd)

def module_info():
    global _loaded_module
    if _loaded_module is None:
        print("  No module is currently set.")
        return
    name = _loaded_module.get("name", "?")
    desc = _loaded_module.get("description", "")
    author = _loaded_module.get("author", "")
    cat = _loaded_module.get("category", "")
    cmds = _loaded_module.get("commands", {})
    default = _loaded_module.get("default_cmd", "")
    tools = _loaded_module.get("tools", [])
    install = _loaded_module.get("install", {})

    status = []
    for t in tools:
        status.append(f"{t} [{'OK' if shutil.which(t) else 'MISSING'}]")

    print(f"\n  {'='*45}")
    print(f"  Active module: {name}")
    print(f"  {'='*45}")
    if desc:     print(f"  Description:   {desc}")
    if author:   print(f"  Author:        {author}")
    if cat:      print(f"  Category:      {cat}")
    if tools:    print(f"  Tools:         {', '.join(status)}")
    if default:  print(f"  Default cmd:   {default}")
    if cmds:
        print(f"  Subcommands:")
        for k, v in cmds.items():
            print(f"    {k:12s} {v}")
    if install:
        print(f"  Install:")
        for method, cmd in install.items():
            print(f"    [{method}] {cmd}")
    print()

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

# ── Search ──
def module_search(keyword):
    if not keyword:
        print("  Usage: search <keyword>")
        return
    kw = keyword.lower()
    plugins = _list_plugins()
    results = []
    for p in plugins:
        data = _load_plugin(p)
        if not data:
            continue
        text = yaml.dump(data).lower()
        if kw in p.lower() or kw in text:
            results.append((p, data))
    if not results:
        print(f"  No plugins matching '{keyword}'.")
        return
    print(f"\n  Found {len(results)} plugin(s) matching '{keyword}':")
    for name, data in results:
        desc = data.get("description", "")
        cat = data.get("category", "")
        print(f"    [{cat:10s}] {name:15s} {desc}")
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
        url = "https://api.github.com/repos/lyxsec/poseidon-framework/releases/latest"
        req = urllib.request.Request(url, headers={"User-Agent": "Poseidon"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.load(resp)
            tag = data.get("tag_name", "unknown")
            print(f"  Latest version: {tag}")
            print(f"  Release: {data.get('html_url', '#')}")
    except Exception as e:
        print(f"  Could not check for updates: {e}")
        print("  Visit: https://github.com/lyxsec/poseidon-framework")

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
    module run <target> [s]  Run plugin with target and optional subcommand
    module run * [s]         Run against all saved targets
    module info              Show current active module details (with tool status)
    module show <name>       Show raw YAML content of a plugin
    module create <name>     Create a new custom plugin template
    module help              Show this menu

  FRAMEWORK COMMANDS:
    search <keyword>         Search plugins by name, description, or command
    show options             Show all current framework settings
    save                     Save current workspace state
    report                   Generate workspace report
    resource <file>          Run commands from a resource script
    update                   Check for framework updates
    back                     Go back (unset current module)

  Variables in commands: {target} {output} {workspace} {proxy} {extra}
    """)
