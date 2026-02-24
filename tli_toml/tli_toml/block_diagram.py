# block_diagram.py
# Written by: Maor Malka
# Purpose: generates an output view of a graphviz block diagram from toml


import pydot 
from tli_toml.classes import *
from tli_toml.filehandler import TliFileHandler
from datetime import datetime
import logging as log
from tli_toml.vlog_templates import is_fixed_value,VerilogModule

from random import choice

#TODO: more colors lol
COLORS = ['#0000FF', '#8A2BE2', '#A52A2A', '#DC143C', '#00008B', '#006400', 
 '#8B008B', '#556B2F', '#9932CC', '#8B0000', '#483D8B', '#2F4F4F', '#2F4F4F', 
 '#9400D3', '#696969', '#696969', '#B22222', '#008000', '#4B0082', '#800000', 
 '#0000CD', '#C71585', '#191970', '#000080', '#800080', '#663399', '#4169E1', 
 '#8B4513', '#A0522D', '#6A5ACD', '#008080']


def create_html_instance(instance_name:str,module_name:str) -> pydot.Node:
    tlifilehandler = TliFileHandler()
    block:Block = tlifilehandler[module_name][0]
    inputs_list = []
    outputs_list = []

    metadata_dict = {
        "inputs" : [],
        "outputs": []
    }
    for port_name,data in block.ports.items():
        if (data['direction'] == "input") or ("slave" in data['direction']):
            inputs_list.append(f'<tr><td balign="left" port="{port_name}">{port_name}</td></tr>')
            metadata_dict['inputs'].append(port_name)
            
        elif (data['direction'] == "output") or ("master" in data['direction']):
            outputs_list.append(f'<tr><td balign="right" port="{port_name}">{port_name}</td></tr>')
            metadata_dict['outputs'].append(port_name)
        else:
            log.warning("instance direction not inferred, setting to input")
            inputs_list.append(f'<tr><td balign="left" port="{port_name}">{port_name}</td></tr>')
            metadata_dict['inputs'].append(port_name)

    # pad with empty rows to match sizes
    diff = len(inputs_list)-len(outputs_list)
    if diff>0:
        # inputs list is longer
        outputs_list.extend(["<tr><td> </td></tr>"]*diff)
    elif diff<0:
        inputs_list.extend(["<tr><td> </td></tr>"]*abs(diff))


    inputs= " ".join(inputs_list)
    outputs= " ".join(outputs_list)
    label = f'<<table border="1" cellborder="0" cellspacing="0" bgcolor="#fcfd91">\
    <tr><td colspan="3"><i>{instance_name}</i></td></tr>\
    <tr><td align="left"><table border="1" cellspacing="0">{inputs}</table></td>\
    <td align="right"><table border="1" cellspacing="0">{outputs}</table></td>\
    </tr></table>>'

    return metadata_dict,pydot.Node(instance_name,label=label)



# we'll call this after we discovered the direciton, to get additional data on connection
def build_tooltip(toplevel:TopLevel,netname:str,netmetadata:dict,source:str="",dest:str=""):
    tooltiplist = []
    if netmetadata['is_toplevel_port']: 
        # get info on the netname     
        port = toplevel.get_port_data(netname)
        tooltiplist.append(f"type: {port['type']}")

        if netmetadata['is_interface']:
            tooltiplist.append(f"parameters:{port['parameters']}")
            tooltiplist.append(f"clock:{port['clock']}")
        else:
            if isinstance(port['width'],list):
                width = str(port['width'])
            else:
                width = [str(port.get("width",1))]

            tooltiplist.append(f"width:{VerilogModule.width2vlog_text(width)}")

        if port['type'] == "clock":
           tooltiplist.append(f"freq: {port['freq']}") 
        elif port['type'] == "reset":
            tooltiplist.append(f"clock:{port['clock']}")
        
        tooltiplist.append(f"source:{netname}")
        tooltiplist.append(f"dest:{dest}")


    return "\n".join(tooltiplist)

       

    
        


def convert_toplevel_to_dot(toplevel:TopLevel):
    #TODO: add protection that this can only be ran after "to_verilog"

    graph = pydot.Dot(toplevel.name,graph_type="digraph")

    inputs_subgraph = pydot.Subgraph("inputs")
    outputs_subgraph = pydot.Subgraph("outputs")
    instances_subgraph = pydot.Subgraph("instances")
    wires_subgraph = pydot.Subgraph("gen_wires")
    instances_metadata = {}
    # define top level info
    graph.set("style","invis")
    graph.set("rankdir","LR")
    graph.set("label",f"{toplevel.name} - {datetime.now():%B %d, %Y}")
    graph.set("labelloc","t")
    graph.set("fontsize",40)
    graph.set("ranksep","20 equally") 
    #TODO: fontstyle


    # build the input/output subgraphs
    inputs_subgraph.set("style","invis")
    inputs_subgraph.set("rank","min")
    inputs_subgraph.set_node_defaults(style="filled",shape="cds")
    outputs_subgraph.set("style","invis")
    outputs_subgraph.set("rank","max")
    outputs_subgraph.set_node_defaults(style="filled",shape="cds")
    i_count = 0
    o_count = 0
    for port_name,data in toplevel.ports.items():
        if (data['direction'] == "input") or ("slave" in data['direction']):
            inputs_subgraph.add_node(pydot.Node(port_name,label=port_name))
            i_count+=1
        elif (data['direction'] == "output") or ("master" in data['direction']):
            outputs_subgraph.add_node(pydot.Node(port_name,label=port_name))
            o_count+=1
        else:
            log.warning("graph direction not inferred, setting to input")
            inputs_subgraph.add_node(pydot.Node(port_name,label=port_name))
            i_count+=1

    graph.add_subgraph(inputs_subgraph)
    graph.add_subgraph(outputs_subgraph)


    # build the instances 
    instances_subgraph.set_node_defaults(shape="plain")
    for instance_name,data in toplevel.instances.items():
        instances_metadata[instance_name],html_node = create_html_instance(instance_name,data['module'])
        instances_subgraph.add_node(html_node)

    graph.add_subgraph(instances_subgraph)


    for connection_group,group_data in toplevel.connections.items():
        conn_group_subgraph = pydot.Subgraph(connection_group)

        clock_subgraphs = {}
        reset_subgraphs = {}
        interface_subgraphs = {}
    
        for netname,data in group_data.items():
            is_interface = False
            is_toplevel_port = netname.split('[')[0] in toplevel.ports 
            is_wire_alias = all((not is_toplevel_port,len(data) == 1))
            if is_toplevel_port:
                top_level_conneciton_type = toplevel.ports.get(netname.split('[')[0],{})['type']
                is_interface =  top_level_conneciton_type not in ["port","clock","reset"]
            
            is_intf_access =  len(netname.split('.'))==3
            is_concated_net = any([isinstance(node['connection'],list) for node in data])

            if not any([is_toplevel_port,is_concated_net,is_intf_access]):
                is_interface = any(filter(lambda x: x not in ["port","clock","reset","*",None],
                    map(lambda x: toplevel.get_connection_type(netname,x['connection'])[0],data)))
            
            netmetadata={
                "is_interface": is_interface,
                "is_toplevel_port": is_toplevel_port,
                "is_wire_alias": is_wire_alias,
                "is_intf_access": is_intf_access,
                "is_concated_net": is_concated_net
            }

            if is_toplevel_port:
                if top_level_conneciton_type == "clock":
                    # attempt to create subgraph if it doesn't already exists
                    subgraph:pydot.Subgraph = clock_subgraphs.setdefault(netname,pydot.Subgraph(netname))
                    # on the first instance of the subgraph define the default edge configuration
                    is_not_output = not outputs_subgraph.get_node(netname)
                    if not subgraph.get_edges():
                        subgraph.set_edge_defaults(color=choice(COLORS),penwidth=1)
                    for node in data:
                        node_split = node['connection'].split(".")
                        relevant_insts = toplevel.find_relevant_instances(node_split[0])
                        dest_clean = node_split[1].split('[')[0]
                        for inst in relevant_insts:
                            asdot = f"{inst}:{dest_clean}"
                            (dest,src) = (f"{asdot}:w",f"{netname}:e") if is_not_output else (f"{netname}:w",f"{asdot}:e")
                            subgraph.add_edge(pydot.Edge(src,dest,tooltip=build_tooltip(toplevel,netname,netmetadata,node['connection'])))

                elif top_level_conneciton_type == "reset":
                    subgraph:pydot.Subgraph = reset_subgraphs.setdefault(netname,pydot.Subgraph(netname))
                    # on the first instance of the subgraph define the default edge configuration
                    is_not_output = not outputs_subgraph.get_node(netname)
                    if not subgraph.get_edges():
                        subgraph.set_edge_defaults(color=choice(COLORS),penwidth=1)
                    for node in data:
                        node_split = node['connection'].split(".")
                        relevant_insts = toplevel.find_relevant_instances(node_split[0])
                        dest_clean = node_split[1].split('[')[0]
                        for inst in relevant_insts:
                            asdot = f"{inst}:{dest_clean}"
                            (dest,src) = (f"{asdot}:w",f"{netname}:e") if is_not_output else (f"{netname}:w",f"{asdot}:e")
                            subgraph.add_edge(pydot.Edge(src,dest,tooltip=build_tooltip(toplevel,netname,netmetadata,node['connection'])))
                
                elif is_interface:
                    connection_type,_ = toplevel.get_connection_type(netname,data[0]["connection"]) 
                    subgraph:pydot.Subgraph = interface_subgraphs.setdefault(connection_type,pydot.Subgraph(connection_type))
                    is_not_output = not outputs_subgraph.get_node(netname)
                    # on the first instance of the subgraph define the default edge configuration
                    if not subgraph.get_edges():
                        subgraph.set_edge_defaults(color=choice(COLORS),penwidth=3)

                    for node in data:
                        asdot = node['connection'].replace(".",":")
                        (dest,src) = (f"{asdot}:w",f"{netname}:e") if is_not_output else (f"{netname}:w",f"{asdot}:e")
                        subgraph.add_edge(pydot.Edge(src,dest,tooltip=build_tooltip(toplevel,netname,netmetadata,node['connection'])))
                else:
                    is_not_output = not outputs_subgraph.get_node(netname) 
                    is_toplevel_node = False
                    for node in data:
                        #FIXME: workaround for now
                        if isinstance(node['connection'],list):
                            if is_toplevel_node: 
                                src_node = netname
                                for connection in concat['connection']:
                                    if not is_fixed_value(connection):
                                        # limitation: assume no wildcards in concats, and thus take first inst.
                                        # TODO: add check for wildcard in concat, in
                                        node_split = connection.split(".")
                                        direction = "w"
                                        if node_split[1].split('[')[0] in instances_metadata[node_split[0]]['outputs']:
                                            direction = "e"

                                        asdot = connection.replace(".",":").split('[')[0]
                                        asdot = f"{asdot}:{direction}"

                                        block = toplevel.get_block_from_node(netname,connection)                            
                                        port_name = block.find_port_in_toml(connection)
                                        instance = toplevel.get_first_instance_from_node(netname,connection)
                                        port_data = instance['module'].get_port_data(port_name)
                                    
                                        if len(port_data) == 0:
                                            raise ValueError(f"failed to find node: {connection}")
                                        if len(port_data) != 1:
                                            log.warning(f"found more than one matching name for node {connection}")
                                        
                                        conn_group_subgraph.add_edge(pydot.Edge(src_node,asdot,tooltip=connection))
                                    else:
                                        conn_group_subgraph.add_edge(pydot.Edge(src_node,f"{netname}_{connection}"))
                                



                            else:
                                break
                                raise ValueError(f"top level concat but no top level node {netname} {data}")

                            break               
                        node_split = node['connection'].split(".")
                        if len(node_split)==1:
                            is_toplevel_node = toplevel.ports.get(node_split[0].split('[')[0]) is not None

                            if is_toplevel_node:
                               continue # if we're here its most likley a concat on top level, we will use the flag to build the map
                            else:
                                # this is a wire, we need to use the netname... Are we able to get here? 
                                break

                        else:        
                            relevant_insts = toplevel.find_relevant_instances(node_split[0])
                            dest_clean = node_split[1].split('[')[0]
                            for inst in relevant_insts:
                                asdot = f"{inst}:{dest_clean}"         
                                (dest,src) = (f"{asdot}:w",f"{netname}:e") if is_not_output else (f"{netname}:w",f"{asdot}:e")
                                conn_group_subgraph.add_edge(pydot.Edge(src,dest,tooltip=build_tooltip(toplevel,netname.split('[')[0],netmetadata,node['connection']),weight=100)) 

            elif is_interface:
                connection_type,_ = toplevel.get_connection_type(netname,data[0]["connection"]) 
                subgraph:pydot.Subgraph = interface_subgraphs.setdefault(connection_type,pydot.Subgraph(connection_type))
                # on the first instance of the subgraph define the default edge configuration
                if not subgraph.get_edges():
                    subgraph.set_edge_defaults(color=choice(COLORS),penwidth=3) 

                # find which node is the source ("output")
                # we'll use the metadata as we already found this 

                for idx,node in enumerate(data):
                    node_split = node['connection'].split(".")
                    if node_split[1] in instances_metadata[node_split[0]]['outputs']:
                        break

                src_node = data.pop(idx)
                src_node = f'{src_node["connection"].replace(".",":")}:e'

                for node in data:
                    dest_node = f'{node["connection"].replace(".",":")}:w'
                    subgraph.add_edge(pydot.Edge(src_node,dest_node,tooltip=netname))  

            elif is_concated_net:
                is_concat_first = isinstance(data[0]['connection'],list)
                (concat,node) = (data[0],data[1]) if is_concat_first else (data[1],data[0])

                # node side 
                node_split = node['connection'].split(".")
                direction = "w"
                if node_split[1].split('[')[0] in instances_metadata[node_split[0]]['outputs']:
                    direction = "e"
                

                src_node = node['connection'].replace(".",":")
                src_node = f"{src_node}:{direction}"
                # concat side
                for connection in concat['connection']:

                 
                    if not is_fixed_value(connection):
                        # wire template: {instance_name}_{netname}
                        # limitation: assume no wildcards in concats, and thus take first inst.
                        # TODO: add check for wildcard in concat
                        node_split = connection.split(".")
                        direction = "w"
                        if node_split[1].split('[')[0] in instances_metadata[node_split[0]]['outputs']:
                            direction = "e"

                        asdot = connection.replace(".",":").split('[')[0]
                        asdot = f"{asdot}:{direction}"

                        block = toplevel.get_block_from_node(netname,connection)                            
                        port_name = block.find_port_in_toml(connection)
                        instance = toplevel.get_first_instance_from_node(netname,connection)
                        port_data = instance['module'].get_port_data(port_name)
                    
                        if len(port_data) == 0:
                            raise ValueError(f"failed to find node: {connection}")
                        if len(port_data) != 1:
                            log.warning(f"found more than one matching name for node {connection}")
                        
                        conn_group_subgraph.add_edge(pydot.Edge(src_node,asdot,tooltip=connection))
                    else:
                        conn_group_subgraph.add_edge(pydot.Edge(src_node,f"{netname}_{connection}"))

            elif is_wire_alias: 
                # create a node for this alias and connect the input side to it
                # ensure that this is not an interface overload
                if len(netname.split('.'))!=3:
                    wire_node = pydot.Node(netname,shape="diamond")
                    wires_subgraph.add_node(wire_node)

                    # add the connection for the alias 

                    alias = data[0]['connection'].replace(".",":").split('[')[0]

                    # check if the alias was connected to an input or output 
                    node_split = data[0]['connection'].split(".")

                    direction = "w"
                    if node_split[1] in instances_metadata[node_split[0]]['outputs']:
                        direction = "e"

                    alias = f"{alias}:{direction}"
                    wires_subgraph.add_edge(pydot.Edge(alias,netname,tooltip=data[0]['connection'],style="dotted"))                    
            else:
                is_wire_access = False

                # check if we're connecting to a wire alias
                for idx,node in enumerate(data):
                    node_split = node['connection'].split(".")
                    if len(node_split) == 1:
                        is_wire_access=True
                        break
                
                if is_wire_access:
                    src_node = data.pop(idx)['connection'].split('[')[0]
                else:
                    for idx,node in enumerate(data):
                        node_split = node['connection'].split(".")
                        if node_split[1] in instances_metadata[node_split[0]]['outputs']:
                            break

                    src_node_split = data.pop(idx)['connection'].split(".")
                    src_node = f"{src_node_split[0]}:{src_node_split[1].split('[')[0]}:e"

                for node in data:
                    node_split = node['connection'].split(".")
                    relevant_insts = toplevel.find_relevant_instances(node_split[0])
                    for inst in relevant_insts:
                        asdot = f"{inst}:{node_split[1].split('[')[0]}:w"
                        conn_group_subgraph.add_edge(pydot.Edge(src_node,asdot,tooltip=f"netname:{netname}\nsource:{src_node}"))  


        for x in clock_subgraphs.values():
            conn_group_subgraph.add_subgraph(x)
        for x in reset_subgraphs.values():
            conn_group_subgraph.add_subgraph(x)
        for x in interface_subgraphs.values(): 
            conn_group_subgraph.add_subgraph(x)
        
        graph.add_subgraph(conn_group_subgraph)
        
        
    graph.add_subgraph(wires_subgraph)

    dot_str= graph.to_string(indent="\t",indent_level=1) 

    return dot_str
