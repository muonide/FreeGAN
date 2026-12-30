"""Write the conductors of each net as boxes, for solve_capacitance.py.

    klayout -b -r tech/pex/dump_nets.py -rd lvsdb=cell.lvsdb -rd output=cell_nets.json

The input is the report of the LVS deck, so the net names are those of the extracted netlist.
The 2DEG under a gate belongs to the source of the transistor.
"""

import json
from pathlib import Path

import pya

LAYERS = ("access", "ohmic", "gate_e", "gate_d", "contact", "metal1", "via1", "metal2",
          "via2", "metal3", "via3", "metal4")  # fmt: skip


def boxes(region, dbu):
    """Split a region into boxes, in micrometers. FreeGAN layouts have only right angles."""
    result = []
    for polygon in region.merged().decompose_trapezoids_to_region().each():
        if not polygon.is_box():
            raise RuntimeError(f"This shape is not a rectangle: {polygon}")
        box = polygon.bbox()
        result.append([round(v * dbu, 4) for v in (box.left, box.bottom, box.right, box.top)])
    return result


def main(lvsdb, output):
    database = pya.LayoutVsSchematic()
    database.read(lvsdb)
    layout = database.internal_layout()
    dbu = layout.dbu
    layers = {name: database.layer_by_name(name) for name in LAYERS}
    circuit = next(iter(database.netlist().each_circuit_top_down()))

    conductors = []
    access = {}
    for net in circuit.each_net():
        shapes = {name: database.shapes_of_net(net, layer, True) for name, layer in layers.items()}
        for name, region in shapes.items():
            conductors += [[net.expanded_name(), name, *box] for box in boxes(region, dbu)]
        access[net.expanded_name()] = shapes["access"].merged()

    # The channel is the active area between the access areas of the source and the drain.
    # The gate fingers of the Pcells run from bottom to top.
    for device in circuit.each_device():
        name = device.device_class().name
        if not name.startswith("HEMT"):
            raise RuntimeError(f"The wire extraction does not support {name} yet")
        source = device.net_for_terminal("S").expanded_name()
        drain = device.net_for_terminal("D").expanded_name()
        if source == drain:
            raise RuntimeError("A transistor has its source and its drain on one net")
        length = device.parameter("L")
        for one in boxes(access[source], dbu):
            for two in boxes(access[drain], dbu):
                left, right = sorted((one, two))
                same_rows = left[1] == right[1] and left[3] == right[3]
                if same_rows and abs(right[0] - left[2] - length) < 1e-3:
                    conductors.append([source, "channel", left[2], left[1], right[0], right[3]])
    unique = sorted(map(list, set(map(tuple, conductors))))
    Path(output).write_text(json.dumps(unique, indent=0) + "\n", encoding="utf-8")
    print(f"{len(unique)} boxes on {len(access)} nets")


if "lvsdb" not in globals() or "output" not in globals():
    raise RuntimeError(__doc__)
main(globals()["lvsdb"], globals()["output"])
