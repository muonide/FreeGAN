# The DRC deck and the LVS deck include this file.
# It reads the layer map and gives each used layer as layers["name"].
require 'csv'

layer_map = CSV.read(File.join(tech_dir, "layermap.csv"), headers: true)
used_rows, reserved_rows = layer_map.partition { |row| row["status"] == "used" }
layers = {}
used_rows.each do |row|
  gds = row["gds"].to_i
  datatype = row["datatype"].to_i
  layers[row["name"]] = row["name"].end_with?("_label") ? labels(gds, datatype) : input(gds, datatype)
end

active = layers["active"]
gate_e = layers["gate_e"]
gate_d = layers["gate_d"]
ohmic = layers["ohmic"]
contact = layers["contact"]
metal1 = layers["metal1"]
via1 = layers["via1"]
metal2 = layers["metal2"]
via2 = layers["via2"]
metal3 = layers["metal3"]
via3 = layers["via3"]
metal4 = layers["metal4"]
drain_mark = layers["drain_mark"]
voltage_class = layers["voltage_class"]
resistor_mark = layers["resistor_mark"]
mim_top = layers["mim_top"]
pad_opening = layers["pad_opening"]

# Layers that both decks derive in the same way.
gates = gate_e + gate_d
channel = gates & active          # The 2DEG under a gate.
access = active - gates           # The 2DEG beside a gate.
ohmic_on_active = ohmic & active
via1_on_mim = via1.interacting(mim_top)  # These vias end on the top plate, not on metal1.
