"""Join the routed wires from OpenROAD with the layouts of the cells. KLayout runs this script.

    klayout -b -r platform/def_to_gds.py -rd def=build/block.def -rd output=build/block.gds

The labels of the cells stay out, because the same label in two cells is not the same net. The
result has one label for each port of the block.
"""

import sys
from pathlib import Path

import pya

HERE = Path(globals().get("platform", "platform")).resolve()
CELLS = HERE.parent / "libs" / "stdcell"
sys.path.insert(0, str(HERE.parent / "pcells"))
import freegan_pcells as pcells  # noqa: E402

LAYERS = {
    name: pcells.LAYERS[name]
    for name in ("metal1", "via1", "metal2", "via2", "metal3", "via3", "metal4")
}


def main(source, output, cells):
    options = pya.LoadLayoutOptions()
    config = options.lefdef_config
    config.lef_files = [str(HERE / "freegan.tlef"), str(cells / "freegan_stdcell.lef")]
    config.read_lef_with_def = False
    config.macro_resolution_mode = 2  # Take the cells from the layouts below.
    config.dbu = pcells.DBU
    edge = pcells.LAYERS["boundary"]
    lines = [f"DIEAREA ALL {edge.layer} {edge.datatype}"]
    for name, info in LAYERS.items():
        lines.append(f"{name} NET,SPNET,PIN,VIA {info.layer} {info.datatype}")
        if name.startswith("metal"):
            label = pcells.LAYERS[f"{name}_label"]
            lines.append(f"NAME {name}/PIN {label.layer} {label.datatype}")
    layer_map = Path(output).with_suffix(".map")
    layer_map.write_text("\n".join(lines) + "\n", encoding="utf-8")
    config.map_file = str(layer_map.resolve())
    config.create_other_layers = False
    library = pya.Layout()
    library.read(str(cells / "freegan_stdcell.gds"))
    for name in LAYERS:
        if name.startswith("metal"):
            library.clear_layer(library.layer(pcells.LAYERS[f"{name}_label"]))
    config.macro_layouts = [library]
    layout = pya.Layout()
    layout.read(source, options)
    top = layout.top_cell()

    # A bracket is not safe in a SPICE name, so write_netlist.tcl changes it too.
    for name in LAYERS:
        if not name.startswith("metal"):
            continue
        for shape in top.shapes(layout.layer(pcells.LAYERS[f"{name}_label"])).each():
            if shape.is_text():
                shape.text_string = shape.text_string.replace("[", "_").replace("]", "_")
    box = top.dbbox()
    save = pya.SaveLayoutOptions()
    save.gds2_write_timestamps = False
    layout.write(output, save)
    print(f"{top.name}: {box.width():.1f} um x {box.height():.1f} um")


main(globals()["def"], globals()["output"], Path(globals().get("cells", str(CELLS))))
