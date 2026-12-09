# Naming conventions

Since the schematic contains `sg13g2_pr/` string in the instance reference 
we use symbolic links to ensure schematic portability between G2 and CMOS5L.

In the `xschemrc` file the global variable were change for the same reason. 

SG13G2_MODELS -> MODELS_NGSPICE
SG13G2_MODELS_XYCE -> MODELS_XYCE

same for SG13CMOS5L

# IO pad symbols (sg13cmos5l_io)

The IO cells of CMOS5L have their own Xschem symbols and schematics in `libs.ref/sg13cmos5l_io` (`sym/xschem`, `sch/xschem`), named `sg13cmos5l_<cell>` like the subcircuits of `libs.ref/sg13cmos5l_io/spice/sg13cmos5l_io.spice`.
`xschemrc` puts `libs.ref/sg13cmos5l_io/sym/xschem` on the library path, so a schematic places a pad by its bare name, `sg13cmos5l_IOPad<cell>.sym`, as in SG13G2. The folder `sg13cmos5l_io/` here holds the IO gallery only.

The corresponding testbench `tests/sg13cmos5l_IOPad_tb.sch` is a local copy of
the G2 `sg13g2_tests/sg13g2_IOPad_tb.sch` adapted to the CMOS5L cell names and
model paths (no HBT corner lib, since CMOS5L has no HBT devices).
