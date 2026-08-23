import os
import sys
import subprocess
from datetime import datetime
from utils import banner, clear
from utils.messages import exit_msg, ctrlc_msg, color, c
from utils.database import log_command, log_error, log
from .modular import (
    get_active_module, get_active_workspace, get_targets, set_target, clear_targets,
    import_targets, set_proxy, get_proxy,
    alias_set, alias_list, alias_unset, get_aliases,
    workspace_create, workspace_switch, workspace_list,
    workspace_delete, workspace_info,
    module, module_list, module_set, module_unset,
    module_run, module_run_all, module_run_mass, module_info,
    module_show, module_create, module_install,
    module_search, module_doctor, module_examples,
    save_state, show_options, show_stats,
    generate_report, check_update, load_state, check_env,
    run_resource,
)

_history = []
_log_file = None
_log_enabled = False

def _log(msg):
    global _log_file, _log_enabled
    if not _log_enabled:
        return
    if _log_file is None:
        logdir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
        os.makedirs(logdir, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        _log_file = os.path.join(logdir, f"session_{ts}.log")
    with open(_log_file, "a") as f:
        f.write(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n")

def helpmenu():
    print(f"""
  {color("POSEIDON FRAMEWORK — COMMAND REFERENCE", c.bold)}
  {"-"*50}
Poisedon framework made by lyxsec to perform 
  {color("CORE", c.cyan)}
    help / ?              Show this menu
    banner                Show banner
    clear / cls           Clear the screen
    exit / quit           Exit the program
    history               Show command history
    shell / !<cmd>        Run a system command
    back                  Go back (unset current module)

  {color("MODULE SYSTEM", c.cyan)}
    module help           Show module subcommands
    module list           List all available plugins (113 total)
    module set <name>     Set an active plugin
    module unset          Exit current module
    module info [name]    Show module details (active or by name)
    module doctor [name]  Check module readiness before run
    module examples [name] Show usage examples
    module run <target>   Run plugin against target
    module run *          Run against all saved targets (mass mode if supported)
    module run mass [s]   MASSIVE scan — all targets in one shot
    module show <name>    View plugin YAML
    module create <name>  Create a custom plugin template
    use <name>            Shortcut for module set

  {color("FRAMEWORK", c.cyan)}
    search <keyword>      Search plugins by name, description, or command
    search --installed    Show only installed plugins
    search --missing      Show only missing plugins
    show options          Show all current settings
    show stats            Show plugin installation statistics
    show plugins          List all plugins (alias for module list)
    check                 Check environment dependencies
    save                  Save workspace state (targets, proxy, module)
    report                Generate workspace report
    resource <file>       Run commands from a resource script
    update                Check for framework updates

  {color("INSTALLATION", c.cyan)}
    install <plugin>          Install missing tools for a plugin
    install <plugin> --yes    Install without confirmation
    install --all             Check and install all plugins

  {color("MASSIVE SCANNING", c.cyan)}
    targets import <file>  Bulk-load many targets from a file
    set target @<file>     Shorthand for importing targets
    mass [s]               MASSIVE scan against ALL targets at once
    module run *           Run all targets (mass mode when supported)

  {color("TARGETS & PROXY", c.cyan)}
    set target <value>    Save a target
    targets               List saved targets
    targets clear         Clear all saved targets
    set proxy <url>       Set HTTP proxy (e.g. http://127.0.0.1:8080)
    set proxy off         Disable proxy

  {color("WORKSPACE", c.cyan)}
    workspace list          List all workspaces
    workspace create <name> Create a new workspace
    workspace switch <name> Switch to a workspace
    workspace delete <name> Delete a workspace
    workspace info          Show current workspace info

  {color("ALIASES & LOGGING", c.cyan)}
    alias <name>='<cmd>'  Create a command alias
    alias list            List all aliases
    unalias <name>        Remove an alias
    log on / log off      Enable/disable session logging
    """)

def _handle_workspace(args):
    if not args or args[0] in ("help", "-h"):
        print("""
  Workspace commands:
    workspace list              List all workspaces
    workspace create <name>     Create a new workspace
    workspace switch <name>     Switch to a workspace
    workspace delete <name>     Delete a workspace
    workspace info              Show current workspace info
        """)
        return
    sub = args[0]
    if sub == "list":
        workspace_list()
    elif sub == "info":
        workspace_info()
    elif sub == "create":
        name = args[1] if len(args) > 1 else None
        workspace_create(name)
    elif sub == "switch" or sub == "use":
        name = args[1] if len(args) > 1 else None
        workspace_switch(name)
    elif sub == "delete" or sub == "rm":
        name = args[1] if len(args) > 1 else None
        workspace_delete(name)
    else:
        print(f"  Unknown workspace subcommand: '{sub}'. Type 'workspace help'.")

def _handle_module(args):
    if not args or args[0] in ("help", "-h", "--help"):
        module()
        return
    sub = args[0]
    if sub == "list":
        module_list()
    elif sub == "info":
        module_info(args[1] if len(args) > 1 else None)
    elif sub == "set":
        module_set(args[1] if len(args) > 1 else None)
    elif sub == "unset":
        module_unset()
    elif sub == "show":
        module_show(args[1] if len(args) > 1 else None)
    elif sub == "create":
        module_create(args[1] if len(args) > 1 else None)
    elif sub == "doctor":
        module_doctor(args[1] if len(args) > 1 else None)
    elif sub == "examples":
        module_examples(args[1] if len(args) > 1 else None)
    elif sub == "run":
        if len(args) > 1 and args[1] in ("*", "all", "mass"):
            subcmd = args[2] if len(args) > 2 else None
            if args[1] == "mass":
                module_run_mass(subcmd)
            else:
                module_run_all(subcmd)
        else:
            target = args[1] if len(args) > 1 else None
            subcmd = args[2] if len(args) > 2 else None
            module_run(target, subcmd)
    else:
        print(f"  Unknown module subcommand: '{sub}'. Type 'module help'.")

def _handle_alias(args):
    if not args:
        alias_list()
        return
    if args[0] == "list":
        alias_list()
    elif args[0] == "rm" or args[0] == "remove" or args[0] == "delete":
        alias_unset(args[1] if len(args) > 1 else None)
    else:
        eq = " ".join(args)
        if "=" in eq:
            parts = eq.split("=", 1)
            aname = parts[0].strip()
            acmd = parts[1].strip().strip("'\"")
            alias_set(aname, acmd)
        else:
            print("  Usage: alias <name>='<command>'")

def _handle_shell(cmd):
    try:
        subprocess.run(cmd, shell=True)
    except Exception as e:
        print(f"  Error: {e}")

# ── Command handler helpers ──

def _cmd_exit(args):
    if get_active_module():
        module_unset()
        return "BREAK"
    _log("session ended")
    msg = exit_msg()
    print(f"\n  {color(msg, c.yellow)}")
    return "EXIT"

def _cmd_module(args):
    _handle_module(args)

def _cmd_use(args):
    if not args:
        print("  Usage: use <plugin_name>")
        return
    _handle_module(["set", args[0]])

def _cmd_workspace(args):
    _handle_workspace(args)

def _cmd_install(args):
    if not args:
        print("  Usage: install <plugin_name> [--yes]")
        print("  Or:    install --all")
    elif args[0] == "--all":
        from .modular import _list_plugins, _load_plugin, _check_tools
        for p in _list_plugins():
            data = _load_plugin(p)
            if data and _check_tools(data):
                print(f"\n  [{p}]")
                module_install(p)
    else:
        skip = "--yes" in args or "-y" in args
        module_install(args[0], skip_confirm=skip)

def _cmd_alias(args):
    _handle_alias(args)

def _cmd_unalias(args):
    alias_unset(args[0] if args else None)

def _cmd_help(args):
    helpmenu()

def _cmd_banner(args):
    banner()

def _cmd_clear(args):
    clear()

def _cmd_history(args):
    if not _history:
        print("  No commands in history.")
    else:
        for i, h in enumerate(_history, 1):
            print(f"  {i:4d}  {h}")

def _cmd_shell(args):
    _log(f"! {' '.join(args)}")
    _handle_shell(" ".join(args))

def _cmd_search(args):
    module_search(" ".join(args) if args else None)

def _cmd_back(args):
    if get_active_module():
        module_unset()
    else:
        print("  No module to go back from.")

def _cmd_check(args):
    check_env()

def _cmd_save(args):
    save_state()

def _cmd_show(args):
    if not args:
        print("  Usage: show <options|plugins|stats>")
        return
    if args[0] == "options":
        show_options()
    elif args[0] in ("plugins", "modules"):
        module_list()
    elif args[0] == "stats":
        show_stats()
    else:
        print(f"  Usage: show <options|plugins|stats>")

def _cmd_report(args):
    generate_report()

def _cmd_resource(args):
    run_resource(" ".join(args) if args else None)

def _cmd_update(args):
    check_update()

def _cmd_targets(args):
    if args and args[0] == "clear":
        clear_targets()
    elif args and args[0] in ("import", "load"):
        if len(args) > 1:
            clear = len(args) > 2 and args[2] in ("--clear", "-c")
            import_targets(args[1], clear=clear)
        else:
            print("  Usage: targets import <file> [--clear]")
    else:
        targets = get_targets()
        if not targets:
            print("  No targets set. Use 'set target <value>' or 'targets import <file>'.")
        else:
            print("  Saved targets:")
            for i, t in enumerate(targets, 1):
                print(f"    {i}. {t}")

def _cmd_set(args):
    if not args:
        print("  Usage: set target <value> or set proxy <url>")
        print("  Bulk:  targets import <file>")
        return
    if args[0] == "target":
        val = " ".join(args[1:]) if len(args) > 1 else None
        if val:
            set_target(val)
        else:
            print("  Usage: set target <value>")
    elif args[0] == "targets":
        if len(args) > 1:
            import_targets(args[1])
        else:
            print("  Usage: set targets <file>")
    elif args[0] == "proxy":
        set_proxy(args[1] if len(args) > 1 else None)
    else:
        print(f"  Unknown variable: '{args[0]}'. Use 'set target' or 'set proxy'.")

def _cmd_mass(args):
    module_run_mass(args[0] if args else None)

def _cmd_log(args):
    global _log_enabled
    if args and args[0] == "on":
        _log_enabled = True
        print("  Session logging enabled.")
        _log("logging started")
    elif args and args[0] == "off":
        _log("logging stopped")
        _log_enabled = False
        print("  Session logging disabled.")
    else:
        state = "ON" if _log_enabled else "OFF"
        print(f"  Session logging is {state}.")

# ── Dispatcher registry ──

COMMANDS = {
    "use":        _cmd_use,
    "check":      _cmd_check,
    "exit":       _cmd_exit,
    "quit":       _cmd_exit,
    "module":     _cmd_module,
    "workspace":  _cmd_workspace,
    "install":    _cmd_install,
    "alias":      _cmd_alias,
    "unalias":    _cmd_unalias,
    "help":       _cmd_help,
    "?":          _cmd_help,
    "banner":     _cmd_banner,
    "clear":      _cmd_clear,
    "cls":        _cmd_clear,
    "history":    _cmd_history,
    "shell":      _cmd_shell,
    "search":     _cmd_search,
    "back":       _cmd_back,
    "save":       _cmd_save,
    "save_state": _cmd_save,
    "show":       _cmd_show,
    "report":     _cmd_report,
    "resource":   _cmd_resource,
    "update":     _cmd_update,
    "checkupdate":_cmd_update,
    "targets":    _cmd_targets,
    "set":        _cmd_set,
    "mass":       _cmd_mass,
    "massscan":   _cmd_mass,
    "log":        _cmd_log,
}

# Public entry for resource script to call
def _execute_command(raw):
    _handle_command(raw)

def _handle_command(raw):
    global _history, _log_enabled, _log_file

    if not raw:
        return

    ws = get_active_workspace()
    log_command(ws, raw)

    aliases = get_aliases()
    first_word = raw.split()[0]
    if first_word in aliases:
        expanded = aliases[first_word] + raw[len(first_word):]
        log_command(ws, f"  (alias: {expanded})")
        raw = expanded

    parts = raw.split()
    cmd = parts[0].lower()
    cmd_args = parts[1:]

    if raw.startswith("!") and cmd != "shell":
        shell_cmd = raw[1:]
        _log(f"! {shell_cmd}")
        _handle_shell(shell_cmd)
        return True

    handler = COMMANDS.get(cmd)
    if handler:
        result = handler(cmd_args)
        if result == "EXIT":
            return False
        if result == "BREAK":
            return True
    else:
        print(f"  Unknown command: '{cmd}'. Type 'help'.")

    return True

def inputdata():
    global _history, _log_enabled, _log_file

    load_state()

    while True:
        mod_name = get_active_module()
        if mod_name:
            prompt = color(f"[poseidon][{mod_name}]> ", c.cyan)
        else:
            prompt = color("[poseidon][]> ", c.cyan)

        try:
            raw = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print(f"\n  {color(ctrlc_msg(), c.yellow)}")
            break

        if not raw:
            continue

        _history.append(raw)
        _log(f"> {raw}")

        alive = _handle_command(raw)
        if alive is False:
            break
