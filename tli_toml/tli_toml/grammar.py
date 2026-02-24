# grammar.py
# Written by: Maor Malka
# Purpose: implments the grammar requirements for tli toml files


from schema import Schema, And, Optional, Or
import os

IMPLMENTS_TLI_VERSION_MAJOR = 0
IMPLMENTS_TLI_VERSION_MINOR = 1
IMPLMENTS_TLI_VERSION_PATCH = 0


def version_validator(data: str) -> bool:
    verparts = list(int(x) for x in data.split('.'))
    return all(
        (verparts[0] == IMPLMENTS_TLI_VERSION_MAJOR,
         verparts[1] <= IMPLMENTS_TLI_VERSION_MINOR,
         verparts[2] <= IMPLMENTS_TLI_VERSION_PATCH)
    )


# excplit version as "" string in data.path means black box
def data_path_validator(data: str) -> bool:
    if data == "":
        return True
    else:
        expanded = os.path.expandvars(data)

        if os.path.isabs(expanded):
            return os.path.exists(expanded)
        else: 
            # we can't test relative paths at this point, needs to be done on 2nd stage
            return True
    
def path_validator(data: str) -> bool:
    expanded = os.path.expandvars(data)
    return os.path.exists(expanded)


width_schema = Schema(Or(int, str, [Or(str, int)]))


parameter_schema = Schema({
    str: {Optional("min"): int, Optional("max"): int, Optional("step"): int,Optional("attributes"):[str]}
})
intf_modport_schema = Schema({
    str: {"direction": Or("input", "output", "inout"), "presence": Or("required","optional","illegal"), }
})


intf_file_port_schema = Schema({
    str: {"type": "port", #TODO: one day, will support many types
          "width": width_schema,
          Optional("default"): str,
          }
})





requires_schema = Schema({
    Optional("interfaces"): [And(str, path_validator)],
    Optional("blocks"): [And(str, path_validator)],
    Optional("includes"): [And(str, path_validator)],
})

interface_schema = Schema({
    "tli_version": And(str, version_validator),
    "name": str,
    "properties": {"parameters": parameter_schema, "ports": intf_file_port_schema},
    "modport": {str: intf_modport_schema}
})


clock_port_schema = Schema({
    "type": "clock",
    "direction": Or("input", "output", "inout"),
    "width": width_schema,
    Optional("clock"): str,
    "freq": Or(int,float, str)
})
reset_port_schema = Schema({
    "type": "reset",
    "direction": Or("input", "output", "inout"),
    "width": width_schema,
    "clock": str,
})


intf_port_schema = Schema({
    "type": lambda x: x not in ("port","clock","reset"),
    "direction": str,
    "clock": str,
    Optional("parameters"): {str: Or(str, int)},
    Optional("override"): dict}
)

block_port_schema = Schema({
    "type": "port",
    "direction": Or("input", "output", "inout"),
    "width": width_schema,
    Optional("clock"): str
    })


data_path_schema = Schema({
    "path": data_path_validator,
    Optional("is_lib"): bool
})

data_rev_schema = Schema({
    "path": path_validator,
    "build_type": Or("list","makefile"),
    "default": bool
})

block_schema = Schema({
    "tli_version": And(str, version_validator),
    "name": str,
    Optional("requires"): requires_schema,
    "properties": {
        Optional("parameters"): Or({},parameter_schema),
        "ports":  {str: Or(clock_port_schema,reset_port_schema,block_port_schema, intf_port_schema)},
    },
    "data": {
        "file_path": data_path_schema,
        Optional("depends"): {"revs":{str:data_rev_schema}}
    }
})


instance_schema = Schema({
    "module": str,
    Optional("parameters"): {str: Or(int,str)},
    Optional("rev"):str
})

connect_schema = Schema({
    "connection": Or(str, [str]),
    Optional("constraints"): {"type": str, Optional("parameters"): {str: Or(str, int)}}
})

connection_schema = Schema({
    str: [connect_schema]
})


constraints_schema = Schema({
    Optional("parameters"): [{"name": str, Optional("default"): int}],
    "ruleset": [str]
})


toplevel_schema = Schema({
    "tli_version": And(str, version_validator),
    "name": str,
    Optional("requires"): requires_schema,
    "properties": {
        "ports":  {str: Or(block_port_schema, intf_port_schema,clock_port_schema,reset_port_schema)},
    },
    "instances":   {str:instance_schema},
    Optional("connections"): {str: connection_schema},
    Optional("constraints"): {str: constraints_schema}
})
