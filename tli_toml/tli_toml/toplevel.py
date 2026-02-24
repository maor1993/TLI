# toplevel.py
# Written by: Maor Malka
# Purpose: class for an toplevel object

from tli_toml.toml_base import TomlBaseClass,merge_subdict
from tli_toml.grammar import toplevel_schema,version_validator
import logging as log
from tli_toml.validation import validate_constraints
from tli_toml.filehandler import TliFileHandler
from tli_toml.interface import Interface
from tli_toml.block import Block
from typing import List
from tli_toml.utils import solve_parameters,get_name_from_toml,load_toml
from tli_rust import Direction,PortData
from tli_toml.vlog_templates import VerilogModule,is_fixed_value,validate_width_reduction,validate_bit_access
from copy import deepcopy
from functools import reduce

from fnmatch import fnmatch


    


class TopLevel(TomlBaseClass):

    def _validate(this_toml:dict,extra_check) -> bool:
        # step1: constraint validator
        # ensure all used "constraints" in connections are actually defined
        for conn_group,nets in this_toml['connections'].items():
            log.debug(f"testing connection group: {conn_group}")

            for netname,net in nets.items():
                log.debug(f"testing net: {netname}")
                if validate_constraints(net,this_toml.get('constraints',{})) is False:
                    return False

        # step 2: parameter existance, ensure that all instances are defining actual parameters
        for name,data in this_toml['instances'].items():
            tlifilehandler = TliFileHandler()
            thisblock = tlifilehandler[data['module']]
            if thisblock is None:
                raise IndexError(f"attempted to use module {data['module']}, but it was not loaded, did you forget a 'requires'?")
            thisblock = thisblock[0]
            
            for defined_param in data.get('parameters',{}).keys():
                if defined_param not in thisblock.parameters:
                    log.error(f"instance {name} used an unknown parameter: {defined_param}")
                    return False




        # call extra checker 
        # in this it is expected that extra check will validate interfaces, 
        # check that all "modules" are in the requireddict 
        if extra_check is not None:
            if extra_check(this_toml) is False:
                return False
            

        return True

    def __init__(self, path: str,extra_check=None) -> None:
        #TODO: maybe replace this with a text merge before loading the toml...?
        # attempt to read the toml file
        this_toml = load_toml(path)
        
        # 1st stage schema validaiton, pre merge.
        this_toml = toplevel_schema.validate(this_toml)

        # check if have includes, if so, load all the include files and merge them onto this toml.
        for file in this_toml['requires'].get('includes',[]):
            log.debug(f"including file: {file}")
            new_toml = load_toml(file)
            if file == path:
                raise ValueError("ciggglar include detected.")

            # validate the version, as a snaity aspect
            try:
                if version_validator(new_toml['tli_version']):
                    # remove the tli_version key and merge the new dict into this toml
                    new_toml.pop('tli_version')

                    
                    # merge each section, this also implies you cannot write a group in seperate files.
                    # TODO: add requires to subdict merges?
                    merge_subdict(this_toml,new_toml,'connections')
                    merge_subdict(this_toml,new_toml,'constraints')
                    merge_subdict(this_toml,new_toml,'instances')

                    # attempt to validate the schema again
                    this_toml = toplevel_schema.validate(this_toml)
                else:
                    raise ValueError("invalid tli_version")
            except Exception as e:
                log.error(f"failed to include toplevel include: {file}\nTraceback:\n{e}")
                raise(e)
    
        # load all refferenced interfaces 
        # get the file handler
        tlifilehandler = TliFileHandler()
        for file in this_toml['requires'].get('interfaces',[]):
            name = get_name_from_toml(file)
            if name not in tlifilehandler:
                log.debug(f"adding interface {file}")
                intf = Interface(file)
                file_hash = TomlBaseClass.hash_file(file)
                tlifilehandler[intf.name] = (intf,file_hash)
            else:
                # compare hashes to see if somehow we reffered to two different files with the same name
                file_hash = TomlBaseClass.hash_file(file)
                if tlifilehandler[name][1] != file_hash:
                    raise FileExistsError(f"Attempted to use two different tomls with the same name\n \
                        Original file path: {tlifilehandler[name][0].path}\n \
                        New file path : {file}")       
        for file in this_toml['requires'].get('blocks',[]):
            name = get_name_from_toml(file)
            if name not in tlifilehandler:
                log.debug(f"adding block {file}")
                block = Block(file)
                file_hash = TomlBaseClass.hash_file(file)
                tlifilehandler[block.name] = (block,file_hash)
            else:
                # compare hashes to see if somehow we reffered to two different files with the same name
                file_hash = TomlBaseClass.hash_file(file)
                if tlifilehandler[name][1] != file_hash:
                    raise FileExistsError(f"Attempted to use two different tomls with the same name\n \
                                          Original file path: {tlifilehandler[name][0].path}\n \
                                          New file path : {file}")    


        # 2nd stage data validation
        if TopLevel._validate(this_toml,extra_check) is False:
            raise ValueError(f"{path} failed second stage validation")

        self.path = path
        self.name = this_toml['name']
        self.ports = this_toml['properties']['ports']
        self.clocks = this_toml['properties'].get('clocks',{})
        self.resets = this_toml['properties'].get('resets',{})
        self.connections = this_toml['connections']
        self.constraints = this_toml.get("constraints",{})
        self.instances = this_toml.get('instances',{})


    def find_relevant_instances(self,key:str) -> List[dict]:
        return list(filter(lambda x: fnmatch(x,key),self.instance_vlogs.keys()))

    def to_portdata(self) -> List[dict]:
        tlifilehandler = TliFileHandler()
        portdatalist = []

        for name,data in self.ports.items():
            log.debug(f"running port/interface: {name}")
            if data['type'] in ("port","clock","reset"):
                direction = Direction.from_str(data['direction'])

                # top level raw ports are not allowed to have parameters
                width =  [solve_parameters(x,{},{}) for x in data['width']]\
                      if isinstance(data['width'],list) else \
                        [solve_parameters(data['width'],{},{})]
                portdata = PortData(name,width,direction)
                portdatalist.append({"data":portdata,"default":data.get('default')})
            else:
                # get interface 
                thisintf = tlifilehandler[data['type']]
                if thisintf is None:
                    raise IndexError(f"attempted to use interface {data['type']}, but it was not loaded, did you forget a 'requires'?")
                thisintf = thisintf[0]
                thisintf_portdata = thisintf.to_portdata(data['direction'],data.get('parameters',{}),prefix=name)
                portdatalist.extend(thisintf_portdata)

        return portdatalist
    
    def get_block_from_node(self,netname:str,connection:str) -> Block:
        tlifilehandler = TliFileHandler()
        relevant_insts = self.find_relevant_instances(connection.split('.')[0])
        if not relevant_insts:
            raise ValueError(f"node {connection} of net {netname} did not match any instances.")
        
        block_name = self.instances[relevant_insts[0]]['module']
        return tlifilehandler[block_name][0]

    def get_connection_type(self,netname:str,connection:str):
        tlifilehandler = TliFileHandler()
        node_split = connection.split('.')

        if len(node_split)==1:
            return ("*",connection)

        relevant_insts = self.find_relevant_instances(connection.split('.')[0])
        if not relevant_insts:
            raise ValueError(f"node {connection} of net {netname} did not match any instances.")
        
        block_name = self.instances[relevant_insts[0]]['module']
        block = tlifilehandler[block_name][0]
        port_from_block = block.ports
        if len(node_split)==3:
            # this is an interface access, go to the interface to get the port type
            # FIXME: this is future proofing for interface of interfaces, however to save time we can immidiately assume this is a port.
            connection_name = node_split[1]
            connection_type = "port"
        else:
            connection_name = block.find_port_in_toml(connection)
            connection_type = port_from_block.get(connection_name,{}).get('type')
        return (connection_type,connection_name)
    
    def get_first_instance_from_node(self,netname:str,connection:str) -> VerilogModule:
        relevant_insts = self.find_relevant_instances(connection.split('.')[0])
        if not relevant_insts:
            raise ValueError(f"node {connection} of net {netname} did not match any instances.")
        return self.instance_vlogs[relevant_insts[0]]
    
    def to_verilog(self) -> str:
        tlifilehandler = TliFileHandler()


        # step 1: convert external ports to portdata and init the verilogmodule object
        portdata = self.to_portdata()
        vlog = VerilogModule(self.name,None,portdata)
        vlog_text = vlog.build(finalize=False,write_assigns=False)
        self.this_vlog = {
            "module": vlog,
            "netlist":{k['data'].net_name:"" for  k in portdata},
            "wires": {},
            "extra_text": ""
        }
        # step 2: create module objects for each instance we're using
        self.instance_vlogs = {}
        for instance_name,data in self.instances.items():
            thismodule = tlifilehandler[data['module']]
            if thismodule is None:
                raise IndexError(f"attempted to use module {data['module']}, but it was not loaded, did you forget a 'requires'?")
            thismodule:Block = thismodule[0]
            # convert this instance to a verilogmodule object
            ports = thismodule.to_portdata(data.get("parameters",{}))
            vlogmod = VerilogModule(thismodule.name,thismodule.parameters,ports)
            # we now move the module into the instance dictonary and create an empty netlist 
            self.instance_vlogs[instance_name] = {"module":vlogmod,
                                                  "netlist":{k['data'].net_name:"" for  k in ports},
                                                  "wires":{},
                                                  "extra_text":""}
            self.wires = {}
            
        

        # step 2: create the netlist for each defined instance
        # we need to flatten all netlist connections first
        flattened_connections = {k: v for d in self.connections.values() for k, v in (d.items() if isinstance(d, dict) else [(d, k)])}
        orignal_nets = [x for k in self.connections.values() for x in k.keys()]
        seen = set()
        # adds all elements it doesn't know yet to seen and all other to seen_twice
        seen_twice = set( x for x in orignal_nets if x in seen or seen.add(x) )
        if seen_twice:
            raise ValueError(f"Net overwrite occured for nets: {seen_twice}")
        #TODO: convert to callback system
        for netname,data in flattened_connections.items():
            log.debug(f"running net: {netname}")

            # check if netname is a top level conneciton
            # we do this for two reasons:
            # ensure that enough connections we're defined (if top level we only need to define one more connection)
            # understanding if we need to create wires or not
            if is_fixed_value(netname):
                raise ValueError("direct fixed value is unsupported.")
            
            is_interface = False
            is_toplevel_port = netname.split('[')[0] in self.ports 
            if is_toplevel_port:
                top_level_conneciton_type = self.ports.get(netname.split('[')[0],{})['type']
                is_interface =  top_level_conneciton_type not in ["port","clock","reset"]
            
            is_intf_access =  len(netname.split('.'))==3
            is_concated_net = any([isinstance(node['connection'],list) for node in data])

          # addtional check for if we're using an interface 
            if not any([is_toplevel_port,is_concated_net,is_intf_access]):
                is_interface = any(filter(lambda x: x not in ["port","clock","reset","*",None],
                    map(lambda x: self.get_connection_type(netname,x['connection'])[0],data)))

            # check early for confliciting types 
            if not any([is_concated_net,is_intf_access]):
                node_types = map(lambda x: (x,self.get_connection_type(netname,x['connection'])[0]),data)
                nones = list(filter(lambda x: x[1]==None,deepcopy(node_types)))
                none_in_types = any(nones)
                unique_types = set(map(lambda x: x[1],node_types))
                # drop wildcards from unique types, which inherit from source net
                unique_types.discard('*')

                if none_in_types:
                    raise ValueError(f"net {netname} referrenced node {nones[0][0]} do not exist")

                if len(unique_types) > 1:
                    raise ValueError(f"net {netname} attempted to connect the following types together: {unique_types}")
           
            # TODO: array accesses 
            # TODO: wildcard but same name has different widths?
            # TODO: packed array validation (count bits)
            # TODO: error if attempted to connect clock/reset to port or clock to reset

            # case 1: concat style connnection
            if is_concated_net:
                # limitation: maximum 2 connections in this case.

                if len(data) == 1 and is_toplevel_port: 
                    raise ValueError(f"{netname} is top level and concat, but {netname} is not written in concat list")

                if len(data) != 2:
                    raise ValueError(f"unsupported: concated style with more than two connections in {netname} = {data}")
                else:
                    is_concat_first = isinstance(data[0]['connection'],list)
                    (concat,node) = (data[0],data[1]) if is_concat_first else (data[1],data[0])


                assign_text = []
                # we now need to convert connections to modules to a temp wire, while skipping fixed values.
                total_width = 0

                # concat side
                for connection in concat['connection']:
                    connection_by_name = connection.replace(".","_")
                    if not is_fixed_value(connection):
                        # wire template: {instance_name}_{netname}
                        # limitation: assume no wildcards in concats, and thus take first inst.
                        # TODO: add check for wildcard in concat

                        (connection_type,connection_name) = self.get_connection_type(netname,connection)

                        if connection_type != "port":
                            raise ValueError(f"node {concat} of net {netname} attempted to concat an interface")
                        

                        block = self.get_block_from_node(netname,connection)                            
                        port_name = block.find_port_in_toml(connection)
                        instance = self.get_first_instance_from_node(netname,connection)
                        port_data = instance['module'].get_port_data(port_name)
                    
                        if len(port_data) == 0:
                            raise ValueError(f"failed to find node: {connection}")
                        if len(port_data) != 1:
                            log.warning(f"found more than one matching name for node {connection}")

                        
                        # connect to netlist.
                        total_width += int(port_data[0]['data'].width[0])
                        # cleanup connection name if it has an array.
                        connection_by_name_clean = connection_by_name.split('.')[-1].split('[')[0]
                        if connection_by_name_clean not in self.wires:
                            self.wires[connection_by_name_clean] = {"width":port_data[0]['data'].width}
                        netlist = instance['netlist']
                        curr_connection = netlist.get(port_name)
                        if curr_connection is None:
                            raise ValueError(f"node {node} port does not exist.")
                        elif (curr_connection != "") & (curr_connection != connection_by_name_clean):
                            raise ValueError(f"node {node} overwrites currently set connection {curr_connection}")  

                        netlist[port_name] = connection_by_name_clean
                    
                    assign_text.append(connection_by_name)
                
                

                # node side
                connection = node['connection']

                if not is_toplevel_port:
                    block = self.get_block_from_node(netname,connection) 
                    instance = self.get_first_instance_from_node(netname,connection)                           
                    port_name = block.find_port_in_toml(connection)
                    port_data = instance['module'].get_port_data(port_name)
                    if not port_data:
                        raise ValueError(f"failed to find node {connection}")
      

                    # add missing wire if currently it doesn't exist
                    if (netname not in self.wires):
                        self.wires[netname] = {"width":port_data[0]['data'].width}
                
                
                    # connect the instance port the net.
                    instance['netlist'][port_name] = netname

                    # add an assign 
                    if is_concat_first:
                        width_as_vlog = VerilogModule.width2vlog_text([str(total_width)])
                        instance['extra_text'] += VerilogModule.build_assign(f"{{{','.join(assign_text)}}}",f"{netname}{width_as_vlog}")
                    else:
                        instance['extra_text'] += VerilogModule.build_assign(netname,f"{{{','.join(assign_text)}}}")
                else:
                    # verify width 
                    # if user chose to access part of top level port
                    if '[' in netname:
                        widths = VerilogModule.vlogtext2width(netname)
                        port_total_width = reduce(lambda s,it: s*int(it),widths,1) 
                    else:
                        widths = self.ports[netname]['width']
                        if isinstance(widths,list):
                            port_total_width = reduce(lambda s,it: s*int(it),widths)
                        else:
                            port_total_width =widths

                    if total_width != port_total_width:
                        raise ValueError(f"attempt to concat to top level port {netname} greather/smaller than concated data {data}") 
                    # add an assign 
                    if is_concat_first:
                        width_as_vlog = VerilogModule.width2vlog_text([str(total_width)])
                        self.this_vlog['extra_text'] += VerilogModule.build_assign(f"{{{','.join(assign_text)}}}",f"{netname}{width_as_vlog}")
                    else: 
                        self.this_vlog['extra_text'] += VerilogModule.build_assign(netname,f"{{{','.join(assign_text)}}}")


                continue

            # case 2: interface style connections
            elif is_interface:
                for idx,node in enumerate(data):
                    # get the list of relevant instances for this connection
                    # we filter the instances by taking the first part of the connection a filter key while allowing wildcards
                    relevant_insts = self.find_relevant_instances(node['connection'].split('.')[0])
                    if not relevant_insts:
                        raise ValueError(f"node {node} of net {netname} did not match any instances.")
                    

                    if(idx == 0):
                        (connection_type_first,connection_name_first) = self.get_connection_type(netname,node['connection'])
                        first_intf_toml = tlifilehandler[connection_type_first][0]
                        connection_type_defaults = first_intf_toml.get_default_parameters()
                        first_instance = self.instance_vlogs[relevant_insts[0]]
                        first_module_type = self.instances[relevant_insts[0]]['module']
                        first_block_toml = tlifilehandler[first_module_type][0]
                        first_block_ports = first_block_toml.ports
                        first_connection_modport_name = first_block_toml.ports[connection_name_first]['direction']
                        first_connection_modport = first_intf_toml.modports[first_connection_modport_name]
                        first_instance_ports =first_instance['module'].ports

                        # all_ports = self.instance_vlogs[relevant_insts[0]]['module'].ports

                        



                        # on the first index, we will add the wires for this net.
                        if (not is_toplevel_port) :
                            # now in the top level we have ports that may be defined using parameters, thus we need to run solve parameters again.
                            interface_in_block = []         
                            for port in first_intf_toml.ports:
                                if port in first_block_ports[connection_name_first].get('override',{}):
                                    port_name = first_block_ports[connection_name_first]['override'][port]
                                    interface_in_block.append(first_instance['module'].get_port_data(port_name)[0])
                                else:
                                    this_port_name = first_block_toml.get_name_of_intf_port(connection_name_first,port)

                                    is_optional = first_connection_modport[port]['presence']
                                    if not this_port_name and is_optional=="required":
                                        raise ValueError(f"failed to find inferred interface connection {connection_name_first},{port}")
                                    if is_optional:
                                        continue
                                    this_portdata = first_instance['module'].get_port_data(this_port_name[0])
                                    interface_in_block.append(this_portdata[0])
                            interface_params = first_intf_toml.parameters
                            first_interface_defined_parameters = first_block_ports[connection_name_first].get('parameters',connection_type_defaults)
                            instance_defined_parameters = self.instances[relevant_insts[0]].get('parameters',{})
                            first_interface_defined_parameters = {k:solve_parameters(v,instance_defined_parameters,block.parameters) \
                                                                  for k,v in first_interface_defined_parameters.items()}



                            # we do a for in for to support packed arrays
                            widths_solved = []
                            for port in interface_in_block:
                                this_widths = []
                                for width in port['data'].width:
                                    this_widths.append(solve_parameters(width,first_interface_defined_parameters,interface_params))
                                widths_solved.append(this_widths)
                            # get the interface signals
                            #TODO: this might break if port names are unordered.
                            # build additional wires required to connect the interface internally
                            interface_ports = first_intf_toml.ports
                            for interface_port_data,width in zip(interface_ports,widths_solved):
                                connection_name = f"{netname}_{interface_port_data}"
                                if connection_name not in self.wires:
                                   self.wires[connection_name] = {"width":width}
                        else:
                            # if this is a top level port, we neeed to get the defined parameters for the top level interface
                            first_interface_defined_parameters = self.ports[netname].get('parameters',connection_type_defaults)
                            instance_defined_parameters = self.instances[relevant_insts[0]].get('parameters',{})
                            first_interface_defined_parameters = {k:solve_parameters(v,instance_defined_parameters,{}) for k,v in first_interface_defined_parameters.items()}


                    for inst in relevant_insts:
                        # get the module from the instance 
                        netlist = self.instance_vlogs[inst]['netlist']
                        block_name = self.instances[inst]['module']
                        block = tlifilehandler[block_name][0]
                        port_from_block = block.ports
                        (connection_type,connection_name) = self.get_connection_type(netname,node['connection'])
                        connection_modport = port_from_block.get(connection_name,{}).get('direction')
                        # ensure for each connection that we're actually connecting to an interface.
                        if connection_type != connection_type_first:
                            raise ValueError(f"connection {netname} infers interface {connection_type_first} but node {node} is {connection_type}")
                        
                        # FIXME: due to this, you cannot partialy define parameters.
                        # ensure that parameters of the interface are the same
                        interface_defined_parameters = port_from_block[connection_name].get('parameters',connection_type_defaults)
                        instance_defined_parameters = self.instances[inst].get('parameters',{})
                        interface_defined_parameters = {k:solve_parameters(v,instance_defined_parameters,block.parameters) for k,v in interface_defined_parameters.items()}

                        # compare this instance parameters and first interface parameters:
                        if interface_defined_parameters != first_interface_defined_parameters:
                            log.info(f"connection {node} of interface {netname} has a different interface size than first inffered")


                        # get the expected names of all connections 
                        interface_in_block = tlifilehandler[connection_type][0].modports[connection_modport]

                        for name,data in interface_in_block.items():
                            is_optional = data['presence']
                            real_port_name = block.get_name_of_intf_port(connection_name,name)

                            if not real_port_name and (is_optional in ["optional","illegal"]):
                                continue
                            real_port_name = real_port_name[0]
                            log.debug(f"running net of interface {real_port_name}")
                            
                            # should be fine to just walk the netlist...?
                            # TODO: handle optionals
                            # TODO: verify direction.
                            netlist[real_port_name] = f"{netname}_{name}"
                        

            # case 3: interface override
            elif is_intf_access:
                # the methology is to overwrite the assignment in the netlist, 
                # thus we will look for the netlist point and write as the value the wire.
                l_side = netname.split('.')
                l_instance = self.instance_vlogs[l_side[0]]
                block_name = self.instances[l_side[0]]['module']
                block = tlifilehandler[block_name][0]
                netlist = l_instance['netlist']
                connection_name = block.get_name_of_intf_port(l_side[1],l_side[2].split('[')[0])[0]
                if len(data) != 1:
                    raise ValueError("net override expects only one connection")
                new_connection = data[0]['connection'].split('[')[0]

                if '.' in new_connection:
                    raise ValueError("Unsupported: override to hierarchy net")
                
                if new_connection not in self.wires:
                    log.info(f"override connection {new_connection}, is new, creating a wire for it")
                    width = l_instance['module'].get_port_data(connection_name)[0]['data'].width
                    self.wires[new_connection] = {"width":width} #FIXME: wire name needs to include instance.

                if netlist[connection_name] == "":
                    raise ValueError("please connect the interface before overriding the connection")
                
                netlist[connection_name] = data[0]['connection']

            # case 4: net connections
            else:
                for idx,node in enumerate(data):
                    node_split = node['connection'].split('.')

                    if len(node_split) == 1:
                        # this is a connection to a net, lookup the correct net in the defined wires.
                        # we also use this to reconize fixed values
                        # ensure wildcard was not used here
                        if "*" in node_split[0]:
                            raise ValueError(f"in node {node} wildcard for wires is not supported.")

                        wire_to_process = node_split[0]


                        is_array_access = len(wire_to_process.split('['))!=1
                        if is_array_access:
                            log.debug(f"processing node {node} alias that is an array access")
                            wire_to_process =  wire_to_process.split('[')[0]

                        is_toplevel_node = self.ports.get(wire_to_process) is not None
                        is_defined_wire = wire_to_process in self.wires

                        if not is_fixed_value(wire_to_process) and not is_defined_wire and not is_toplevel_node:
                            raise ValueError(f"in net {netname}, requested wire {node} does not exist yet.")

                        if (idx==0) and not is_toplevel_port:
                            if is_fixed_value(wire_to_process):
                                # derive from name the width of the wire
                                width = [wire_to_process.split("'")[0]]
                                
                                if netname not in self.wires:
                                    self.wires[netname] = {"width":width}
                            else:
                                is_toplevel_node = self.ports.get(wire_to_process) is not None

                                if is_toplevel_node:
                                    source_wire_width = self.ports[wire_to_process]['width']
                                    if not isinstance(source_wire_width,list):
                                        source_wire_width = [str(source_wire_width)]
                                else:
                                    # derive width from source net
                                    source_wire_width = self.wires[wire_to_process]['width']
                                if is_array_access:
                                # convert the bit select to width
                                    source_wire_width = VerilogModule.vlogtext2width(node_split[0])
                                    source_dimms = len(source_wire_width)
                                    target_dimms = len(self.wires[wire_to_process]['width'])

                                    # test if this is a packed array and user only wrote a partial value
                                    if source_dimms < target_dimms:
                                        #FIXME: there must be a better way to do this :(
                                        orig_width = deepcopy(self.wires[wire_to_process]['width'])
                                        for x in range(len(source_wire_width)):
                                            orig_width[x] = source_wire_width[x]
                                            source_wire_width = orig_width
                                    elif source_dimms > target_dimms:
                                        raise ValueError(f"node {node} attempted to access a {target_dimms}d packed array with a {source_dimms}d access")

                                        
                                # perform dimmension reduction on packed arrays 
                                source_wire_width_reduced = list(filter(lambda x: int(x)!= 1,source_wire_width))
                                if len(source_wire_width_reduced) == 0:
                                    source_wire_width_reduced = ['1']

                                #validate bitwise access is in valid ranges for wire
                                if not is_toplevel_node:
                                    if not validate_bit_access(node_split[0],self.wires[wire_to_process]['width']):
                                        raise ValueError(f"wire access at net {netname} of {node} is outside of range of {self.wires[wire_to_process]['width']}")
                                else:
                                    if not validate_bit_access(node_split[0],source_wire_width):
                                        raise ValueError(f"wire access at net {netname} of {node} is outside of range of {source_wire_width}")


                                if netname not in self.wires:
                                    self.wires[netname] = {"width":source_wire_width_reduced}  

                        # sanity, check if the width matches both sides, in this case only top level ports can have wrong widths
                        # TODO: you sure about the above claim?
                        if is_toplevel_port:       
                            total_rside_bits = validate_width_reduction(node_split[0],self.wires[wire_to_process]['width'])
                            total_lside_bits = validate_width_reduction(netname,self.ports[netname.split('[')[0]]['width'])
                            if total_lside_bits != total_rside_bits:
                                raise ValueError(f"net {netname} has a width of {total_lside_bits} bits but node {node} has a width of {total_rside_bits} bits")

                            if not validate_bit_access(node_split[0],self.wires[wire_to_process]['width']):
                                raise ValueError(f"wire access at net {netname} of {node} is outside of range of {self.wires[wire_to_process]['width']}")

                        self.this_vlog['extra_text'] += VerilogModule.build_assign(netname,node_split[0])
                        continue

                    relevant_insts = self.find_relevant_instances(node_split[0])
                    if not relevant_insts:
                        raise ValueError(f"node {node} of net {netname} did not match any instances.")
                    
                    # we have a special condition where we allow user to access a part of an interface, we can test this by first check if the node has more than 2 parts
                    if len(node_split) == 3: 
                        # we now need to find the relevant port
                        # find the exact port name which is reffered by this connection:
                        if "*" in node_split[0]:
                            raise ValueError(f"in node {node} per port interface access does not support wildcards.")

                        intf_port_name = list(filter(lambda x: node_split[2].split('[')[0] in x,
                                                     (filter(lambda x: node_split[1] in x, self.instance_vlogs[relevant_insts[0]]['netlist']))))
                        if len(intf_port_name) == 0:
                            raise ValueError(f"failed to find node {node}")
                        
                        # get the width of the configured interface 
                        intf_port_width = list(filter(lambda x: x['data'].net_name == "_".join(node_split[1:]),self.instance_vlogs[node_split[0]]['module'].ports))[0]['data'].width

                        # attach a wire if not already created
                

                        if netname not in self.wires:
                            self.wires[netname] = {"width":intf_port_width}
                            

                        # this side of the node is already connected so we can skip to the next node
                        self.instance_vlogs[relevant_insts[0]]['extra_text'] += VerilogModule.build_assign(netname,intf_port_name[0])
                        continue

                    elif len(node_split) != 2:
                        raise ValueError(f"invalid node {node}")

                    # # test for confliciting types 
                    # if any([])


                    if (idx == 0) & (not is_intf_access):
                        (_,connection_name_first) = self.get_connection_type(netname,node['connection'])
                        first_instance = self.instance_vlogs[relevant_insts[0]]

                        # on the first index, we will add the wires for this net.
                        if (not is_toplevel_port):
                            port_data = first_instance['module'].get_port_data(connection_name_first)
                            if len(port_data) == 0:
                                raise ValueError(f"failed to find node: {node}")

                            if len(port_data) != 1:
                                log.warning(f"found more than one matching name for node {node}")
                            
                            if netname not in self.wires:
                                self.wires[netname] = {"width":port_data[0]['data'].width}


                    # TODO: width validation
                    # TODO: direciton validation
                    for inst in relevant_insts:
                        # get the module from the instance 
                        netlist = self.instance_vlogs[inst]['netlist']
                        block_name = self.instances[inst]['module']
                        block = tlifilehandler[block_name][0]
                        port_from_block = block.ports
                        (_,connection_name) = self.get_connection_type(netname,node['connection'])
                        # check if we're reffering to an interface 
                        # attempt to access the net 
                        curr_connection = netlist.get(connection_name)
                        if curr_connection is None:
                            raise ValueError(f"node {node} port does not exist.")
                        elif curr_connection != "":
                            raise ValueError(f"node {node} of net {netname} overwrites currently set connection {curr_connection}")  
                        else:
                            netlist[connection_name] = netname 



        vlog_text += "\n\n\n"
        all_netlists = {f"{inst}_{port}":net for (inst,data) in self.instance_vlogs.items() for port,net in data['netlist'].items() }
        all_extratext= {f"{inst}":data['extra_text'] for (inst,data) in self.instance_vlogs.items()}

        for wire,data in self.wires.items():
            # skip any unused wires
            if wire not in all_netlists.values() and wire not in "".join(all_extratext.values()) and wire not in self.this_vlog['extra_text']:
                log.debug(f"skipping write of wire: {wire} as it is not used.")
                continue

            vlog_text +=  VerilogModule.build_wire(wire,data['width'])

        # create NC wires 
        ncidx = 0 
        for inst,data in self.instance_vlogs.items():
            notconnected = list(filter(lambda x: data['netlist'][x]=="",data['netlist']))
            for net in notconnected:
                netname = f"NC{ncidx:05d}"
                ncidx+=1
                portdata = self.instance_vlogs[inst]['module'].get_port_data(net)
                if len(portdata) != 1:
                    log.warning(f"Found more than one matching port for {net} On NC phase")
                width = portdata[0]['data'].width
                vlog_text += VerilogModule.build_wire(netname,width)
                self.instance_vlogs[inst]['netlist'][net] = netname

        
        vlog_text += "/*-------additional assignments defined-----------*/"
        vlog_text += "\n\n\n"    
        vlog_text += self.this_vlog['extra_text']
        vlog_text += "/*-----------------------------------------------*/"
        for instance_name,data in self.instance_vlogs.items():
            vlog_text += "\n\n\n"
            vlog_text += f"/*--------{instance_name:-<20} INSTANCE OF {data['module'].modulename:-<20}-----------*/\n"
            vlog_text += data['extra_text']
            vlog_text += data['module'].build_instance(instance_name,\
                                                    self.instances[instance_name].get("parameters"),\
                                                    data['netlist'])
            
            vlog_text += "/*----------------------------------------------------------------*/"

        

        vlog_text += "\nendmodule\n"

        return vlog_text
    
    # TODO: maybe create a usable data structure instead?
    def report_unconnected_nets(self) -> str:
        if "instance_vlogs" not in vars(self):
            raise SyntaxError("run this command after to_verilog")
        
        report_text = ""
        for instance in self.instance_vlogs:
            netlist = self.instance_vlogs[instance]['netlist']
            report_text += f"\n{instance}:\n"
            report_text += ",\n".join(list(filter(lambda x: netlist[x]=="",netlist)))

        return report_text