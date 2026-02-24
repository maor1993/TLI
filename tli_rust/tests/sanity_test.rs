extern crate env_logger;
extern crate tli_rust;
use log::info;
use std::env;
use tli_rust::vlogtree::{PortData, VlogTreeTools};

fn init() {
    env::set_var("RUST_LOG", "info");
    let _ = env_logger::builder().is_test(true).try_init();
}

fn get_new_vlogtools(path: &str) -> VlogTreeTools {
    init();
    let filepath = String::from(path);
    info!("Running {}", filepath);
    VlogTreeTools::new(filepath).unwrap()
}

#[test]
fn sanity_1() {
    let module_name_hint = String::from("SC8T_AN2X1P5_CSC24L");
    let vlogtools = get_new_vlogtools("tests/testfiles/vlog/nonansi_001.v");
    let portdata = vlogtools.get_ports_from_stree(&module_name_hint);
    assert!(portdata.is_ok());

    println!("Done!");
}

#[test]
fn sanity_2() {
    let module_name_hint = String::from("block_c");
    let vlogtools = get_new_vlogtools("tests/testfiles/vlog/io_packed001.v");

    let mut portdata = vlogtools.get_ports_from_stree(&module_name_hint).unwrap();

    portdata.sort_by(|a, b| a.net_name.cmp(&b.net_name));

    let portmulti = portdata.binary_search_by(|x| x.net_name.cmp(&("top1_apb_prdata".to_string())));
    let portclk = portdata.binary_search_by(|x| x.net_name.cmp(&("clk".to_string())));

    if let Ok(x) = portmulti {
        assert_eq!(portdata[x].width, vec!["16", "32"]);
    }
    if let Ok(x) = portclk {
        assert_eq!(portdata[x].width, vec!["1"]);
    }

    println!("Done!");
}

#[test]
fn parameters_1() {
    let module_name_hint = String::from("block_c");
    let vlogtools = get_new_vlogtools("tests/testfiles/vlog/parameters_001.v");

    let mut portdata = vlogtools.get_ports_from_stree(&module_name_hint).unwrap();
    let params = vlogtools.create_parameter_hashmap(&module_name_hint).unwrap();
    portdata.sort_by(|a, b| a.net_name.cmp(&b.net_name));

    assert_eq!(params.get("DATA_WIDTH").unwrap(),&"32".to_string());


    let portmulti = portdata.binary_search_by(|x| x.net_name.cmp(&("top1_apb_prdata".to_string())));
    let portclk = portdata.binary_search_by(|x| x.net_name.cmp(&("clk".to_string())));

    if let Ok(x) = portmulti {
        assert_eq!(portdata[x].width, vec!["DATA_WIDTH-1-0+1"]);
    }
    if let Ok(x) = portclk {
        assert_eq!(portdata[x].width, vec!["1"]);
    }

    println!("Done!");
}

#[test]
fn parameters_2() {
    let module_name_hint = String::from("block_c");
    let vlogtools = get_new_vlogtools("tests/testfiles/vlog/parameters_002.v");

    let mut portdata = vlogtools.get_ports_from_stree(&module_name_hint).unwrap();

    portdata.sort_by(|a, b| a.net_name.cmp(&b.net_name));

    let portmulti = portdata.binary_search_by(|x| x.net_name.cmp(&("top1_apb_prdata".to_string())));
    let portclk = portdata.binary_search_by(|x| x.net_name.cmp(&("clk".to_string())));

    if let Ok(x) = portmulti {
        assert_eq!(portdata[x].width, vec!["DATA_WIDTH-1-2+1"]);
    }
    if let Ok(x) = portclk {
        assert_eq!(portdata[x].width, vec!["1"]);
    }

    println!("Done!");
}

#[test]
fn parameters_3() {
    let module_name_hint = String::from("block_c");
    let vlogtools = get_new_vlogtools("tests/testfiles/vlog/parameters_003.v");

    let mut portdata = vlogtools.get_ports_from_stree(&module_name_hint).unwrap();

    portdata.sort_by(|a, b| a.net_name.cmp(&b.net_name));

    let portmulti = portdata.binary_search_by(|x| x.net_name.cmp(&("top1_apb_prdata".to_string())));
    let portclk = portdata.binary_search_by(|x| x.net_name.cmp(&("clk".to_string())));

    if let Ok(x) = portmulti {
        assert_eq!(portdata[x].width, vec!["2*(DATA_MULT*DATA_WIDTH)-2+1"]);
    }
    if let Ok(x) = portclk {
        assert_eq!(portdata[x].width, vec!["1"]);
    }

    println!("Done!");
}

#[test]
fn parameters_4() {
    let module_name_hint = String::from("block_c");
    let vlogtools = get_new_vlogtools("tests/testfiles/vlog/parameters_003.v");

    let parameters = vlogtools
        .create_parameter_hashmap(&module_name_hint)
        .unwrap();

    assert_eq!(
        parameters.get(&"DATA_WIDTH".to_string()),
        Some(&"32".to_string())
    );
    assert_eq!(
        parameters.get(&"DATA_MULT".to_string()),
        Some(&"3".to_string())
    );

    println!("Done!");
}

#[test]
fn sanity_3() {
    let module_name_hint = String::from("block_c");
    let vlogtools = get_new_vlogtools("tests/testfiles/vlog/instance_001.v");

    assert!(vlogtools.get_ports_from_stree(&module_name_hint).is_err());
    assert!(vlogtools.get_ports_from_stree(&"tb".to_string()).is_ok());
    println!("Done!");
}

#[test]
#[should_panic]
fn broken_1() {
    let _vlogtools = get_new_vlogtools("tests/testfiles/vlog/reallybroken_001.v");
}

#[test]
fn issue0001(){
    let vlogtools = get_new_vlogtools("tests/testfiles/vlog/issue0001.v");
    vlogtools.get_ports_from_stree(&"HDBLVT24_OR4_1".to_string()).unwrap();
}