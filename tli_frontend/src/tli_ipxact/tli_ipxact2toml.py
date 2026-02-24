# tli_ipxact2toml.py
# Written by: Maor Malka
# Purpose: Allows conversion of ipxact files to tli based toml files
# used ipyxact, which might not support all versions of ipxact



import argparse
import os
import logging as log
from pathlib import Path
import tomlkit
import rtoml

import lxml.etree

from tli_toml import grammar

def programArgs() -> argparse.ArgumentParser:
    arg = argparse.ArgumentParser()
    arg.add_argument('-v', '--verbose', required=False,action="store_true", help="print more info"),
    arg.add_argument('-m','--mode', required=True, choices=["interface","block"],help="define what to exctract from the ipxact xml"),
    # arg.add_argument('--all',required=False,default=False,action="store_true",help="if file has more than one item, extract all of them to seperate files, defualt is true"),
    arg.add_argument('--target',required=False,type=str,help="if --all is not set, hint which object to extract from ipxact.xml")
    arg.add_argument('--xmlver',required=False,default="2014",type=str,choices=["2009","1.5","2014"],help="define the version of the ipxact xml we're converting, default 2009")
    arg.add_argument('-o', "--output", required=True,
                     type=str, help="folder output path")
    arg.add_argument('filename', type=str,
                     help="input ipxact.xml file")
    return arg


def configure_logger(level):
    username = os.getenv('USER')
    # Define the log format with timestamp and function name
    log_format = "%(asctime)s %(funcName)s:%(levelname)s:%(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    logger = log.getLogger()
    logger.setLevel(level)

    console_handler = log.StreamHandler()
    # file_handler = log.FileHandler(f"/tmp/{username}_tli_toplevel_{datetime.now().timestamp()}.log")
    file_handler = log.FileHandler(f"/tmp/{username}_tli_toplevel.log")

    formatter = log.Formatter(fmt=log_format, datefmt=date_format)
    
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    # Add handlers to the logger
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

def direction_correct(data:str) -> str:
    if data == "in":
        return "input"
    elif data == "out":
        return "output"
    elif data == "":
        return "input"
    else:
        return data


def convert_to_interface_toml(interface:dict) -> str:

    doc = tomlkit.document()
    # tli_interface = {}
    # we now need to restructure the ipxact data to fit the tli style 

    # version implemented 
    # note, as we're doing this manually and spec may change in the future, this code will have to be manually fixed accordingly.
    
    doc['tli_version'] = "0.1.0"
    doc['name'] = interface['name']


    # extract all parameters from ports defined 
    parameters_master = set(filter(lambda x: isinstance(x,str),(map(lambda x: interface['ports'][x]['modports']['master'].get('width'),interface['ports'].keys()))))
    parameters_slave = set(filter(lambda x: isinstance(x,str),(map(lambda x: interface['ports'][x]['modports']['slave'].get('width'),interface['ports'].keys()))))   
    parameters = parameters_master.union(parameters_slave)

    # convert parameters to tli_toml style

    parameters_dict = {x:{"min":1} for x in parameters}


    # convert ports to tli_toml style
    ports_dict ={}
    modport_master_dict = {}
    modport_slave_dict = {}
    for port in interface['ports']:
        # check if one of the modports width is a parameter, if so, we perfer that.
        master_width = interface['ports'][port]['modports']['master'].get('width')
        slave_width = interface['ports'][port]['modports']['slave'].get('width')

        if all((isinstance(master_width,(int,list)),isinstance(slave_width,(int,list)))):
            width = slave_width
        else:
            width = master_width if isinstance(master_width,str) else slave_width
        
        ports_dict[port] = {
            "type":"port", # note that in version 0.1.0 only port type is supported
            "width": width
        }
        

        modport_master = interface['ports'][port]['modports']['master']
        modport_slave = interface['ports'][port]['modports']['slave']

        modport_master_dict[port] = {"direction":direction_correct(modport_master['direction']),"presence":modport_master['presence']}
        modport_slave_dict[port] = {"direction":direction_correct(modport_slave['direction']),"presence":modport_slave['presence']}



    param_table = tomlkit.table()

    for param in parameters_dict:
        itable = tomlkit.inline_table()
        itable.update(parameters_dict[param])
        param_table[param] = itable

    doc["properties"] = {}
    doc["properties"]["parameters"] = param_table


    ports_table = tomlkit.table() 

    for port in ports_dict:
        itable = tomlkit.inline_table()
        itable.update(ports_dict[port])
        ports_table[port] = itable

    doc["properties"]["ports"] = ports_table


    doc['modport'] = {}
    modport_master_table = tomlkit.table()
    modport_slave_table = tomlkit.table()
    for modport in modport_master_dict:
        itable_m = tomlkit.inline_table()
        itable_m.update(modport_master_dict[modport])
        itable_s = tomlkit.inline_table()
        itable_s.update(modport_slave_dict[modport])        
        modport_master_table[modport] = itable_m
        modport_slave_table[modport] = itable_s
   


    doc['modport'] = {
        "master" : modport_master_table,
        "slave"  : modport_slave_table
    }


    # attempt to validate the dict before convering to toml
    toml_str = tomlkit.dumps(doc)

    data = rtoml.loads(toml_str)
    grammar.interface_schema.validate(data)

    return toml_str

def solve_width_tuple(widths:list[tuple[str]]) -> list[str]:
    res = []
    for width in widths:
        if width[0].isnumeric() and width[1].isnumeric():
            res.append(str(int(width[0])-int(width[1])+1))
        # we can't solve the value, upstream to toml
        else:
            res.append(f"{width[0]}-{width[1]}+1")
    return res

def convert_to_block_toml(block:dict) -> str:
    doc = tomlkit.document()
    
    doc['tli_version'] = "0.1.0"
    doc['name'] = block['block_name']

    doc['requires'] = {}

    doc['properties'] = {}
   
    port_table = tomlkit.table()


    # we will first create the interfaces so we know how many ports remain that need to be defined 
    for (interface_name,data) in block['interfaces'].items():
        intf_table = tomlkit.table()
        parameter_inline = tomlkit.inline_table()
        intf_table['type']  = data['type']
        intf_table['direction'] = data['direction']
        intf_table['clock'] = data['clock']
    
        # intf_table['parameters'] = parameter_inline # FIXME: we need to extract params somehow

        # as we can't trust samantics to have the mapping correct, we must use override to map all the ports.
        override_inline = tomlkit.inline_table()
        for (physical,logical) in data['override'].items():   
            override_inline[logical]=physical
            block['ports'].pop(physical)            
        intf_table['override']= override_inline    

        port_table[interface_name] = intf_table


    for (port_name,data) in block['ports'].items():
        port_inline = tomlkit.inline_table()

        port_inline['type'] = "port"
        port_inline['direction'] = direction_correct(data['direction'])
        port_inline['width'] = solve_width_tuple(data['width'])

        port_table[port_name] = port_inline

    interfaces_used = set(x['type'] for x in block['interfaces'].values())
    interface_requires = tomlkit.array("[]")
    interface_requires.comment(f"add paths for the following interfaces:{interfaces_used}")
    doc['requires']['interfaces'] = interface_requires

    doc['properties']['ports'] = port_table

    doc['data'] = {}
    doc['data']['file_path'] = {"path":""}
    doc['data']['file_path'].comment("add top level path for this block")
    # doc['data']['depends'] = {}

    # rev_table = tomlkit.table()
    # example_rev_inline = tomlkit.inline_table()

    # example_rev_inline['path'] = ""
    # example_rev_inline["build_type"] = "makefile"
    # example_rev_inline['default'] = True

    # rev_table["main"] = example_rev_inline
    
    
    # doc['data']['depends']['revs'] = rev_table
    # doc['data']['depends']['revs'].comment("add rev path for this project")

     
    
    # attempt to validate the dict before convering to toml
    toml_str = tomlkit.dumps(doc)

    data = rtoml.loads(toml_str)
    grammar.block_schema.validate(data)

    return toml_str

  
class Ipxact:
    def __init__(self,data:lxml.etree._ElementTree,version:str) -> None:
        self.root = data.getroot()
        self.nsmap = self.root.nsmap
        if version in ["2014","2022"] :
            self.namespace = "ipxact"
        else:
            self.namespace = "spirit"
        self.version = version


    # TODO: this might be super dumb.
    def discover_interface_direction(self,businterface:lxml.etree._ElementTree) -> str:
        if businterface.find(f".{self.namespace}:slave",namespaces=self.nsmap) is not None:
            return "slave"
        elif businterface.find(f".{self.namespace}:master",namespaces=self.nsmap) is not None:
            return "master"
        elif businterface.find(f".{self.namespace}:mirroredSlave",namespaces=self.nsmap) is not None:
            return "master"
        elif businterface.find(f".{self.namespace}:mirroredMaster",namespaces=self.nsmap) is not None:
            return "slave"
        else:
            raise ValueError("failed to find interface direciton")

    def process_abstractdef(self):
        interface_name =  self.root.find(f".{self.namespace}:name",namespaces=self.nsmap).text


        ports = {}
        for port in self.root.findall(f"{self.namespace}:ports/*",namespaces=self.nsmap):
            netname = port.findall(f"{self.namespace}:logicalName",namespaces=self.nsmap)[0].text
            print(f"netname is {netname}")


            qualifier = port.find(f"{self.namespace}:wire/{self.namespace}:qualifier/*",namespaces=self.nsmap)
            if qualifier is not None:
                port_qualifier = qualifier.tag.split("is")[-1].lower()
                print(f"qualifier is : {port_qualifier}")
            else:
                port_qualifier = "port"

            on = port.find(f"{self.namespace}:wire/{self.namespace}:onMaster",namespaces=self.nsmap)
            presence = on.find(f"{self.namespace}:presence",namespaces=self.nsmap).text
            width = on.find(f"{self.namespace}:width",namespaces=self.nsmap)
            
            
            if presence in ["required","optional"]:
                direction = on.find(f"{self.namespace}:direction",namespaces=self.nsmap).text
            else:
                direction = ""
            if width is None:
                width = f"{netname.upper()}_WIDTH"
                log.info(f"width of port {netname} is unknown for master, making parameter")
            else:
                width = [width.text]

            onmasterdict = {
                "presence": presence,
                "width" : width,
                "direction": direction
            }


            on = port.find(f"{self.namespace}:wire/{self.namespace}:onSlave",namespaces=self.nsmap)
            presence = on.find(f"{self.namespace}:presence",namespaces=self.nsmap).text
            width = on.find(f"{self.namespace}:width",namespaces=self.nsmap)
            
            
            if presence in ["required","optional"]:
                direction = on.find(f"{self.namespace}:direction",namespaces=self.nsmap).text
            else:
                direction = ""

            if width is None:
                width = f"{netname.upper()}_WIDTH"
                log.info(f"width of port {netname} is unknown for slave, making parameter")
            else:
                width = [width.text]

            onslavedict = {
                "presence": presence,
                "width" : width,
                "direction": direction
            }


            ports[netname] = {
                "type": port_qualifier,
                "modports" : {
                    "master":onmasterdict,
                    "slave":onslavedict
                }
            }


        return {
            "name": interface_name,
            "ports": ports
        }

    def process_component(self):
        #TODO: is it legal to have more than one component in 1 xml? 
        component_name = self.root.find(f".{self.namespace}:name",namespaces=self.nsmap).text

        # step 1: find the rtl model and get the ports of the design
        ports = self.root.findall(f"{self.namespace}:model/{self.namespace}:ports/*",namespaces=self.nsmap)
        portdict = {}
        for port in ports:
            # get port name
            name = port.findall(f".{self.namespace}:name",namespaces=self.nsmap)[0].text
            direction = port.findall(f"{self.namespace}:wire/{self.namespace}:direction",namespaces=self.nsmap)[0].text
            # for now, extract widths as tuples and solve later
            vectors = port.findall(f"{self.namespace}:wire/{self.namespace}:vectors/*",namespaces=self.nsmap)
            widths = [(x[0].text,x[1].text) for x in vectors]

            portdict[name] ={
                "type": "port",
                "direction":direction,
                "width": widths
            }
        


        #step 2: derive any bus interfaces defined for this block
        businterfaces = self.root.findall(f"{self.namespace}:busInterfaces/*",namespaces=self.nsmap)

        interface_mappings = {}
        for businterface in businterfaces:
            name = businterface.findall(f".{self.namespace}:name",namespaces=self.nsmap)[0].text
            absreftype = businterface.find(f".{self.namespace}:abstractionTypes/{self.namespace}:abstractionType/{self.namespace}:abstractionRef",namespaces=self.nsmap).attrib['name']
            absrefdir = self.discover_interface_direction(businterface)
            portmaps = businterface.findall(f".//{self.namespace}:portMap",namespaces=self.nsmap)
            mapping = {x[1][0].text:x[0][0].text for x in portmaps} #FIXME: this might break if someone wrote physical and logical in reverse...?

            interface_mappings[name] = {"type":absreftype,
                                        "direction":absrefdir,
                                        "clock":"", # TODO: how to discover clock?
                                        "parameters": {},
                                        "override":mapping}


        return {
            "block_name": component_name,
            "ports": portdict,
            "interfaces": interface_mappings
        }
   
def read_ipxactfile(ipxactversion:str,path:str,mode:str) -> Ipxact:

    data_schema = lxml.etree.XMLSchema(file=f'src/tli_ipxact/ipxact_schema_files/{ipxactversion}/index.xsd')
    data = lxml.etree.parse(path)
    if data_schema.validate(data)==False:
        raise ValueError("xml provided is invalid, perhaps version is wrong?")

    root = data.getroot()

    if mode=="interface":
        # ensure we can find an abstractdefinition block 
        if "abstractionDefinition" not in root.tag:
            raise ValueError("provided XML is not an interface, expected abstractionDefinition")
    elif mode == "block":
        if "component" not in root.tag:
            raise ValueError("provided XML is not a block, expected component")

    # create an Ipxact Class
    return Ipxact(data,ipxactversion)




if __name__ == "__main__":
    argsp = programArgs()
    args = argsp.parse_args()
    level = log.DEBUG if args.verbose else log.INFO

    username = os.getenv('USER')

    configure_logger(level)

    ipxact = read_ipxactfile(args.xmlver,args.filename,args.mode)
    if args.mode == "interface":
        interface = ipxact.process_abstractdef()
        toml_str = convert_to_interface_toml(interface)
    else:
        component = ipxact.process_component()
        toml_str = convert_to_block_toml(component)
    log.info("Done!")
