from system.modular import (
    module_set, module_unset, module_run, module_run_all, module_run_mass,
    set_target, get_targets, clear_targets, import_targets,
)

def modulemain():
    print("Module system ready — massive scanning enabled")
    print("  commands: module run <target> | module run mass | mass")

def run_mass(module=None, subcmd=None):
    if module:
        module_set(module)
    module_run_mass(subcmd)

def run_all(subcmd=None):
    module_run_all(subcmd)

def import_file(filepath, clear=False):
    import_targets(filepath, clear=clear)

def quick_mass(module, filepath):
    import_targets(filepath, clear=True)
    module_set(module)
    module_run_mass()
