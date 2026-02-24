from enum import Enum
class Direciton(Enum): 

    @staticmethod 
    def from_str(data:str) -> 'Direciton':
        """
        returns a direciton enum derived from a string
        """
    def __str__(self) -> str: ...

class PortData: 
    """
    PortData object, an object which holds the name, width and direction of each defined port.
    """
    def __init__(self,net_name:str,width:list[str],direction:Direciton) -> None: ...
    
    def __eq__(self, value: object) -> bool: ...

    def __str__(self) -> str: ...



class VlogTreeTools:
    """
    a class which allows access to sv_parser via python
    to init this class, give it a path to a verilog file.
    :param path: absolute path to a verilog file
    """
    def __init__(self,path:str) -> None: ...
    

    def get_modules(self) -> list[str]:
        """
        gets a list of all modules defined in file
        """

    def get_ports(self,module_name_hint:str) -> list[PortData]:
        """
        given a module name, return a list of all port data objects
        """

    def get_parameters(self,module_name_hint:str) -> dict:
        """
        given a module name, return a dictonary of all defined parameters.
        """

