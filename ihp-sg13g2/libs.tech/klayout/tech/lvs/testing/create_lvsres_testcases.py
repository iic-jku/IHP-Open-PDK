########################################################################
#
# Copyright 2026 IHP PDK Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
########################################################################
#
# Generator for the lvsres LVS check layouts in
# testcases/manual_tests/lvsres_checks/.
#
# The checks hold the cases that decide how lvsres devices combine before the
# comparison: they merge in parallel only, never in series, and two layout nets
# that carry the same label are still two nets. Each layout is a TopMetal2 trace with
# lvsres PCell instances; the trace is cut under every resistor body and the
# PCell's own metal bridges the cut.
#
#   lvsres_series.gds        LA -R(4u)- n -R(3u)- LB
#   lvsres_series_equal.gds  LA -R(4u)- n -R(4u)- LB
#   lvsres_series_len.gds    LA -R(4u, L=2u)- n -R(4u, L=3u)- LB
#   lvsres_chain3.gds        LA -R(4u)- n1 -R(4u)- n2 -R(4u)- LB
#   lvsres_parallel.gds      R(4u) and R(3u) side by side between LA and LB
#   lvsres_hier.gds          lvsres_series_equal, with n also feeding the pin
#                            of a sub-cell that holds a third lvsres
#   lvsres_hier_open.gds     the same, with the strap from n to the sub-cell
#                            pin cut, so the sub-cell pin floats
#   lvsres_split_label.gds   lvsres_series_equal, with both trace ends labelled
#                            LA and not connected to each other
#   lvsres_series_equal_shorted.gds
#                            lvsres_series_equal, with a strap around the second
#                            resistor that shorts it
#
# The generated files are checked in, so the checks do not need a working PCell
# library at test time (same convention as create_cap_cmomf_testcases.py). GDS
# carries timestamps, so a rerun changes the files even when the geometry does
# not: commit regenerated layouts only when the geometry changed.
#
# Usage (must run under KLayout so the PCell library is available):
#
#   KLAYOUT_HOME=<empty dir> KLAYOUT_PATH=<repo>/libs.tech/klayout \
#     klayout -zz -r create_lvsres_testcases.py
#
# KLAYOUT_HOME matters: a user KLayout home that has ihp-sg13g2 installed
# registers its own 'sg13g2' technology, and the PCell would then be taken from
# there instead of from this tree.
#
import os

import pya

TECH_NAME = "sg13g2"
LIB_NAME = "SG13_dev"
PCELL_NAME = "lvsres"

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS_DIR = os.path.join(HERE, "testcases", "manual_tests", "lvsres_checks")

# TopMetal2 drawing, pin and text, see rule_decks/layers_definitions.lvs.
TM2 = (134, 0)
TM2_PIN = (134, 2)
TM2_TEXT = (134, 25)

LAYER = "TopMetal2"
LENGTH = 2.0     # lvsres length unless a case sets its own, in um
TRACE = 4.0      # trace width, in um
BRIDGE = 1.0     # trace narrowed to the resistor width this far past each end


def _pcell(layout, width, length):
    """Instantiate an lvsres PCell, failing loudly if the library is absent."""
    cell = layout.create_cell(PCELL_NAME, LIB_NAME, {
        "layer": LAYER, "width": "%gu" % width, "length": "%gu" % length})
    if cell is None:
        raise SystemExit(
            "%s PCell not found in %s. Check KLAYOUT_PATH and that the "
            "technology '%s' resolves to this tree." % (PCELL_NAME, LIB_NAME, TECH_NAME)
        )
    return cell


def _new_layout(name):
    layout = pya.Layout()
    layout.technology_name = TECH_NAME
    return layout, layout.create_cell(name)


def _trace(layout, cell, x0, x1, y, resistors):
    """Horizontal TopMetal2 trace from x0 to x1 at height y, with an lvsres
    centred at each x of `resistors` (a list of (x, width) or (x, width, length))."""
    region = pya.Region(pya.DBox(x0, y - TRACE / 2, x1, y + TRACE / 2).to_itype(layout.dbu))
    for res in resistors:
        x, w = res[0], res[1]
        length = res[2] if len(res) > 2 else LENGTH
        # Narrow the trace to the resistor width around the resistor, then cut
        # it under the body. The PCell's metal reaches 0.2 um past both ends of
        # the body and joins the two halves again.
        span = pya.DBox(x - length / 2 - BRIDGE, y - TRACE / 2, x + length / 2 + BRIDGE, y + TRACE / 2)
        region -= pya.Region(span.to_itype(layout.dbu))
        region += pya.Region(pya.DBox(span.left, y - w / 2, span.right, y + w / 2).to_itype(layout.dbu))
        region -= pya.Region(pya.DBox(x - length / 2, y - TRACE, x + length / 2, y + TRACE).to_itype(layout.dbu))
        cell.insert(pya.DCellInstArray(_pcell(layout, w, length).cell_index(), pya.DTrans(x, y - w / 2)))
    cell.shapes(layout.layer(*TM2)).insert(region)


def _box(layout, cell, x0, y0, x1, y1):
    cell.shapes(layout.layer(*TM2)).insert(pya.DBox(x0, y0, x1, y1))


def _label(layout, cell, name, x, y):
    cell.shapes(layout.layer(*TM2_PIN)).insert(pya.DBox(x - 0.5, y - 1.0, x + 0.5, y + 1.0))
    cell.shapes(layout.layer(*TM2_TEXT)).insert(pya.DText(name, pya.DTrans(x, y)))


def _write(layout, name):
    os.makedirs(CHECKS_DIR, exist_ok=True)
    path = os.path.join(CHECKS_DIR, name + ".gds")
    layout.write(path)
    print("  wrote %s" % path)


def build_line(name, resistors, labels=(("LA", 1.0), ("LB", 59.0))):
    """A 60 um trace with resistors on it and labels at both ends."""
    layout, top = _new_layout(name)
    _trace(layout, top, 0.0, 60.0, 0.0, resistors)
    for label, x in labels:
        _label(layout, top, label, x, 0.0)
    _write(layout, name)


def build_shorted():
    """lvsres_series_equal with a strap from x = 44 to 56 that runs above the
    trace and shorts the second resistor."""
    layout, top = _new_layout("lvsres_series_equal_shorted")
    _trace(layout, top, 0.0, 60.0, 0.0, [(10.0, 4.0), (50.0, 4.0)])
    _box(layout, top, 44.0, 1.0, 46.0, 7.0)
    _box(layout, top, 44.0, 5.0, 56.0, 7.0)
    _box(layout, top, 54.0, 1.0, 56.0, 7.0)
    _label(layout, top, "LA", 1.0, 0.0)
    _label(layout, top, "LB", 59.0, 0.0)
    _write(layout, "lvsres_series_equal_shorted")


def build_parallel():
    """Two resistors side by side, the two traces joined at both ends."""
    layout, top = _new_layout("lvsres_parallel")
    _trace(layout, top, 0.0, 30.0, 0.0, [(15.0, 4.0)])
    _trace(layout, top, 0.0, 30.0, 10.0, [(15.0, 3.0)])
    _box(layout, top, 0.0, -2.0, 4.0, 12.0)
    _box(layout, top, 26.0, -2.0, 30.0, 12.0)
    _label(layout, top, "LA", 1.0, 0.0)
    _label(layout, top, "LB", 29.0, 0.0)
    _write(layout, "lvsres_parallel")


def build_hier(name, connected):
    """lvsres_series_equal with its middle node strapped to pin A of a sub-cell
    that holds one more lvsres between A and B. B is strapped up to label C.
    With `connected` false the strap stops short of the trace."""
    layout, top = _new_layout(name)
    sub = layout.create_cell("lvsres_sub")
    _trace(layout, sub, 0.0, 20.0, 0.0, [(10.0, 4.0)])
    _trace(layout, top, 0.0, 60.0, 0.0, [(10.0, 4.0), (50.0, 4.0)])
    top.insert(pya.DCellInstArray(sub.cell_index(), pya.DTrans(20.0, 10.0)))
    _box(layout, top, 20.0, 0.0 if connected else 5.0, 24.0, 10.0)
    _box(layout, top, 36.0, 10.0, 40.0, 22.0)
    _label(layout, top, "LA", 1.0, 0.0)
    _label(layout, top, "LB", 59.0, 0.0)
    _label(layout, top, "C", 38.0, 20.0)
    _write(layout, name)


def main():
    print("Generating lvsres LVS check layouts")
    build_line("lvsres_series", [(10.0, 4.0), (50.0, 3.0)])
    build_line("lvsres_series_equal", [(10.0, 4.0), (50.0, 4.0)])
    build_line("lvsres_series_len", [(10.0, 4.0, 2.0), (50.0, 4.0, 3.0)])
    build_line("lvsres_chain3", [(10.0, 4.0), (30.0, 4.0), (50.0, 4.0)])
    build_parallel()
    build_hier("lvsres_hier", True)
    build_hier("lvsres_hier_open", False)
    build_line("lvsres_split_label", [(10.0, 4.0), (50.0, 4.0)], labels=(("LA", 1.0), ("LA", 59.0)))
    build_shorted()
    print("Done.")


# Guarded, so importing this module to reuse its helpers does not rewrite every
# checked-in layout as a side effect. `klayout -zz -r` sets __name__ to
# "__main__", so the documented invocation still runs.
if __name__ == "__main__":
    main()
