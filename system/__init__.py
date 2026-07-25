from .input import inputdata, _execute_command
from .modular import (
    module, module_list, module_set, module_unset,
    module_run, module_run_all, module_info,
    module_show, module_create, module_install,
    module_search, save_state, load_state,
    show_options, generate_report,
    get_active_module, get_active_workspace,
    set_target, get_targets, clear_targets,
    set_proxy, get_proxy,
    alias_set, alias_list, alias_unset, get_aliases,
    workspace_create, workspace_switch, workspace_list,
    workspace_delete, workspace_info,
    run_resource, check_update,
)
from .output import outputerr
