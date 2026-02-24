use log::{info, warn};

use pyo3::exceptions::{PySyntaxError, PyValueError};
use pyo3::prelude::*;

use std::collections::HashMap;
use std::path::PathBuf;
use std::time::Instant;

use sv_parser::{
    parse_sv, unwrap_node, AnsiPortDeclaration, Locate, PortDeclaration, RefNode, SyntaxTree
};

#[pyclass]
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Direction {
    Input,
    Output,
    Inout,
}

#[pymethods]
impl Direction {
    #[staticmethod]
    fn from_str(data: String) -> PyResult<Self> {
        match data.as_str() {
            "input" => Ok(Direction::Input),
            "output" => Ok(Direction::Output),
            "inout" => Ok(Direction::Inout),
            _ => Err(PyValueError::new_err(format!("unkown direciton {}", data))),
        }
    }

    fn __str__(&self) -> String {
        let data = match self {
            Direction::Inout => "inout",
            Direction::Input => "input",
            Direction::Output => "output",
        };

        data.to_string()
    }
}

impl TryInto<Direction> for PortDeclaration {
    type Error = VlogTreeError;
    fn try_into(self) -> Result<Direction, Self::Error> {
        match self {
            PortDeclaration::Input(_x) => Ok(Direction::Input),
            PortDeclaration::Output(_x) => Ok(Direction::Output),
            PortDeclaration::Inout(_x) => Ok(Direction::Inout),
            _ => Err(VlogTreeError::Unsupported),
        }
    }
}

#[pyclass(get_all)]
#[derive(Debug)]
pub struct PortData {
    pub net_name: String,
    pub width: Vec<String>,
    pub direction: Direction,
}

#[pymethods]
impl PortData {
    #[new]
    fn new(net_name: String, width: Vec<String>, direction: Direction) -> Self {
        PortData {
            net_name,
            width,
            direction,
        }
    }
    fn __eq__(&self, other: &Self) -> bool {
        self.net_name == other.net_name
            && self.width == other.width
            && self.direction == other.direction
    }
    fn __str__(&self) -> String {
        format!("{:?}", self)
    }
}

#[derive(Debug)]
pub enum VlogTreeError {
    NotFoundError,
    ModuleNotFoundError,
    Unsupported,
    ParserError(String),
    LookupError
    
}

impl From<VlogTreeError> for PyErr {
    fn from(error: VlogTreeError) -> Self {
        match error {
            VlogTreeError::NotFoundError => PyValueError::new_err("Not Found Error"),
            VlogTreeError::ModuleNotFoundError => {
                PyValueError::new_err("Failed to find requested Module.")
            }
            VlogTreeError::Unsupported => PySyntaxError::new_err("Unsupported value detected"),
            VlogTreeError::ParserError(x) => PySyntaxError::new_err(format!("failed to parse input file, Parser said:\n {}",x)),
            VlogTreeError::LookupError => PySyntaxError::new_err("tli rust failed to get requested values")
        }
    }
}

fn get_identifier(node: RefNode) -> Option<Locate> {
    // unwrap_node! can take multiple types
    match unwrap_node!(node, SimpleIdentifier, EscapedIdentifier) {
        Some(RefNode::SimpleIdentifier(x)) => Some(x.nodes.0),
        Some(RefNode::EscapedIdentifier(x)) => Some(x.nodes.0),
        _ => None,
    }
}

macro_rules! match_type {
    ($x:expr, $variant:ident) => {
        if let RefNode::$variant(inner) = $x {
            Some((unwrap_node!(inner, $variant).unwrap()))
        } else {
            None
        }
    };
}

macro_rules! return_type {
    ($x:expr, $variant:ident) => {
        if let RefNode::$variant(inner) = $x {
            Some(inner)
        } else {
            None
        }
    };
}

fn drop_comments(input: &str) -> &str {
    // First, split by the inline comment delimiter `//`
    let no_inline_comment = input.split("//").next().unwrap().trim();

    // Then, split by the block comment delimiter `/*`
    no_inline_comment.split("/*").next().unwrap().trim()
}

#[pyclass(unsendable)]
pub struct VlogTreeTools {
    stree: SyntaxTree,
    modules: HashMap<String, sv_parser::ModuleDeclaration>,
}

impl VlogTreeTools {
    pub fn new(path: String) -> Result<Self, VlogTreeError> {
        //TODO: we might need to actualy get these includes and defines from somehwere...
        let defines = HashMap::new();
        let includes: Vec<PathBuf> = Vec::new();
        let path = PathBuf::from(&path);
        let start = Instant::now();
        let result = parse_sv(path, &defines, &includes, false, false);
        let duration = start.elapsed();
        info!("File parsing took {:?}", duration);
        match result {
            Ok((stree, _)) => {
                let modules = VlogTreeTools::create_module_hashmap(&stree);
                Ok(VlogTreeTools { stree, modules })
            }
            Err(x) => {
                warn!("Got error from parser {}",x);
                Err(VlogTreeError::ParserError(x.to_string()))
            },
        }
    }

    fn node_to_str(&self, node: RefNode) -> Option<String> {
        if let Some(id) = get_identifier(node) {
            return Some(self.stree.get_str(&id).unwrap().into());
        }
        None
    }

    fn range_to_portwidth(&self, data: &sv_parser::Bracket<sv_parser::ConstantRange>) -> String {
        let left = self.stree.get_str(&data.nodes.1.nodes.0).unwrap();
        let right = self.stree.get_str(&data.nodes.1.nodes.2).unwrap();

        //we have two conditions to handle here:
        //cond 1: left value is a number and thus we can do simple math
        //cond 2: left value is a parameter and we need to keep that way
        //as a safety purcusion we will also check that right value is indeed a number.

        let right = right
            .parse::<u32>()
            .expect("right value has to be a number!!!");

        if let Ok(left) = left.parse::<u32>() {
            format!("{}", left - right + 1)
        } else {
            // the left side is a parameter expression, we will not attempt to solve the width function, we will upstream for the user.
            format!("{}-{}+1", left, right)
        }
    }

    fn get_port_direction(&self, port_decl: &AnsiPortDeclaration) -> Option<Direction> {
        if let Some(RefNode::PortDirection(x)) = unwrap_node!(port_decl, PortDirection) {
            match x {
                sv_parser::PortDirection::Input(_x) => Some(Direction::Input),
                sv_parser::PortDirection::Output(_x) => Some(Direction::Output),
                sv_parser::PortDirection::Inout(_x) => Some(Direction::Inout),
                _ => None,
            }
        } else {
            None
        }
    }
    fn get_port_direction_nonansi(&self, port_decl: &PortDeclaration) -> Option<Direction> {
        if let Some(RefNode::PortDeclaration(x)) = unwrap_node!(port_decl, PortDeclaration) {
            match x {
                sv_parser::PortDeclaration::Input(_x) => Some(Direction::Input),
                sv_parser::PortDeclaration::Output(_x) => Some(Direction::Output),
                sv_parser::PortDeclaration::Inout(_x) => Some(Direction::Inout),
                _ => None,
            }
        } else {
            None
        }
    }
    fn get_port_widths(
        &self,
        port_decl: &AnsiPortDeclaration,
    ) -> Result<Vec<String>, VlogTreeError> {
        // info!("{:?}", port_decl);

        let node = unwrap_node!(port_decl, ImplicitDataType, DataTypeVector)
            .ok_or_else(|| VlogTreeError::Unsupported)?;

        let res = match node {
            RefNode::ImplicitDataType(x) => x
                .nodes
                .1
                .iter()
                .map(|xx| match xx {
                    sv_parser::PackedDimension::Range(x) => {
                        Ok(Some(self.range_to_portwidth(&x.nodes.0)))
                    }
                    sv_parser::PackedDimension::UnsizedDimension(_x) => {
                        Err(VlogTreeError::Unsupported)
                    }
                })
                .filter_map(Result::transpose)
                .collect::<Result<Vec<String>, VlogTreeError>>(),
            RefNode::DataTypeVector(x) => x
                .nodes
                .2
                .iter()
                .map(|xx| match xx {
                    sv_parser::PackedDimension::Range(x) => {
                        Ok(Some(self.range_to_portwidth(&x.nodes.0)))
                    }
                    sv_parser::PackedDimension::UnsizedDimension(_x) => {
                        Err(VlogTreeError::Unsupported)
                    }
                })
                .filter_map(Result::transpose)
                .collect::<Result<Vec<String>, VlogTreeError>>(),
            _ => panic!("The prvious statement should have blocked any other nodes."),
        };

        if let Ok(x) = res {
            if x.is_empty() {
                Ok(vec!["1".to_string()])
            } else {
                Ok(x)
            }
        } else {
            res
        }
    }
    fn get_port_widths_nonansi(&self, port_decl: &PortDeclaration) -> Vec<String> {
        match unwrap_node!(port_decl, PackedDimension, UnpackedDimension) {
            Some(RefNode::PackedDimension(x)) => {
                if let sv_parser::PackedDimension::Range(x) = x {
                    vec![self.range_to_portwidth(&x.as_ref().nodes.0)]
                } else {
                    //somehow someone DARED to write an unsized dimm.
                    //for now panic.
                    panic!("Who the fuck dared to use unsized??????");
                }
            }
            Some(RefNode::UnpackedDimension(_x)) => todo!(),
            _ => vec!["1".to_string()], //if the dimmension doesn't exist, it is implied that the width is 1.
        }
    }

    pub fn get_ports_from_stree(
        &self,
        module_name_hint: &String,
    ) -> Result<Vec<PortData>, VlogTreeError> {
        let node = self
            .modules
            .get(module_name_hint)
            .ok_or(VlogTreeError::ModuleNotFoundError)?;

        //attempt to see if this an ansi style port declration
        if let Some(ports) = unwrap_node!(node, ListOfPortDeclarations) {
            Ok(ports
                .into_iter()
                .filter_map(|i| match i {
                    //TODO: handle comma sperated ports on same line?
                    RefNode::AnsiPortDeclaration(x) => {
                        let net_name = self
                            .node_to_str(unwrap_node!(x, PortIdentifier).unwrap())
                            .unwrap();
                        let direction = self.get_port_direction(x).unwrap();
                        let width = self.get_port_widths(x).ok()?;
                        Some(PortData {
                            net_name,
                            width,
                            direction,
                        })
                    }
                    _ => None,
                })
                .collect::<Vec<PortData>>())
        } else {
            //this is most likely a non ANSI style declration, we need to find the port data differnetly.
            warn!("non ANSI style module detected!");

            //discover all the ports from the header, we will then pop out each one manually.
            let mut expected_ports = unwrap_node!(node, ModuleNonansiHeader)
                .unwrap()
                .into_iter()
                .filter_map(|x| {
                    if let Some(x) = match_type!(x, Port) {
                        self.node_to_str(x)
                    } else {
                        None
                    }
                })
                .collect::<Vec<String>>();
            //sorting ports to allow for binary search
            expected_ports.sort();
            info!(
                "expecting {} ports, {:?}",
                expected_ports.len(),
                expected_ports
            );

            //we're still under the module declration, so now we need to find all port declrations
            let portdecls: Vec<RefNode> = node
                .into_iter()
                .filter_map(|x| match_type!(x, PortDeclaration))
                .collect();

            info!("found {} declrations, {:?}", portdecls.len(), portdecls);

            // walk each port declration and build the corresponding port data from the declration.
            // we also assume here that non ansi structures has people using multi declrations on one line, i.e (input A,B;), we need to handle this.
            let res = portdecls
                .into_iter()
                .map(|decl| {
                    let decl_as_port = return_type!(decl, PortDeclaration).unwrap();

                    let direction = self.get_port_direction_nonansi(decl_as_port).unwrap();
                    let width = self.get_port_widths_nonansi(decl_as_port);
                    decl.into_iter()
                        .filter_map(|x| {
                            if let Some(name) = match_type!(x, PortIdentifier) {
                                return Some(PortData {
                                    net_name: self.node_to_str(name).unwrap(),
                                    width: width.clone(),
                                    direction: direction.clone(),
                                });
                            }
                            None
                        })
                        .collect()
                })
                .collect::<Vec<Vec<PortData>>>()
                .into_iter()
                .flatten()
                .collect::<Vec<PortData>>();

            //ensure that we found all the ports.
            if res.len() == expected_ports.len() {
                Ok(res)
            } else {
                Err(VlogTreeError::LookupError)
            }
        }
    }
    pub fn create_parameter_hashmap(
        &self,
        module_name_hint: &String,
    ) -> Result<HashMap<String, String>, VlogTreeError> {
        let mut paramhash = HashMap::<String, String>::new();
        // step 1: find the the module header
        let node = self
            .modules
            .get(module_name_hint)
            .ok_or(VlogTreeError::ModuleNotFoundError)?;

        //step 2: find the parameters leaf by walking into the header.
        let parameters =
            if let Some(header) = unwrap_node!(node, ModuleNonansiHeader, ModuleAnsiHeader) {
                match header {
                    RefNode::ModuleAnsiHeader(x) => &x.nodes.5,
                    RefNode::ModuleNonansiHeader(x) => &x.nodes.5,
                    _ => &None,
                }
            } else {
                return Err(VlogTreeError::LookupError);
            };

        // no need to implment else, as in that case the module has no parameters.
        if let Some(sv_parser::ParameterPortList::Declaration(x)) = parameters {
            // we're going to copy one by one
            let params: Vec<(String, String)> = x
                .into_iter()
                .filter_map(|x| {
                    if let Some(x) = match_type!(x, ParameterDeclaration) {
                        let id = self.node_to_str(x.clone()).unwrap();
                        let assignmentpoint = return_type!(
                            unwrap_node!(x, ConstantParamExpression).unwrap(),
                            ConstantParamExpression
                        )
                        .unwrap();
                        info!("{:?}", assignmentpoint);

                        let assignment = self
                            .stree
                            .get_str(assignmentpoint)
                            .expect("a parameter without default assignment???");
                        // if the line contains comments it is still in this node string, thus, we will remove comments before passing it to the map
                        // it will be easier to do this with string manipulations than move the location in the syntax tree.
                        let finalassignmenttext = drop_comments(assignment);

                        // finally, write the parameter to out hashmap
                        Some((id, finalassignmenttext.to_string()))
                    } else {
                        None
                    }
                })
                .collect();

            params.into_iter().for_each(|(id, value)| {
                paramhash.insert(id, value);
            });
        }

        Ok(paramhash)
    }

    fn create_module_hashmap(stree: &SyntaxTree) -> HashMap<String, sv_parser::ModuleDeclaration> {
        fn node_to_str(stree: &SyntaxTree, node: RefNode) -> Option<String> {
            if let Some(id) = get_identifier(node) {
                return Some(stree.get_str(&id).unwrap().into());
            }
            None
        }

        let mut modhash = HashMap::<String, sv_parser::ModuleDeclaration>::new();
        // walk the tree and push to our hashmap each found module declration
        for node in stree {
            if let RefNode::ModuleDeclaration(x) = node {
                let modulename =
                    node_to_str(stree, unwrap_node!(x, ModuleIdentifier).unwrap()).unwrap();
                info!("found module, name: {}", modulename);
                modhash.insert(modulename, x.clone());
            }
        }
        modhash
    }
}

//functions here will be exported to python side

#[pymethods]
impl VlogTreeTools {
    #[new]
    fn new_py(path: String) -> PyResult<Self> {
        Self::new(path).map_err(Into::<PyErr>::into)
    }
    fn get_modules(&self) -> PyResult<Vec<String>> {
        Ok(self.modules.keys().cloned().collect())
    }
    fn get_ports(&self, module_name_hint: String) -> PyResult<Vec<PortData>> {
        self.get_ports_from_stree(&module_name_hint)
            .map_err(Into::into)
    }
    fn get_parameters(&self, module_name_hint: String) -> PyResult<HashMap<String, String>> {
        self.create_parameter_hashmap(&module_name_hint)
            .map_err(Into::<PyErr>::into)
    }
}
