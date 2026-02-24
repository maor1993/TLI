use pyo3::prelude::*;
pub mod vlogtree;

use vlogtree::PortData;
use vlogtree::VlogTreeTools;
use vlogtree::Direction;

//export of all files
#[pymodule]
fn tli_rust(_py: Python, m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<PortData>()?;
    m.add_class::<VlogTreeTools>()?;
    m.add_class::<Direction>()?;
    Ok(())
}
