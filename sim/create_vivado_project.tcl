# Tao project Vivado (GUI) cho mo phong va tong hop: vivado/tsa/tsa.xpr trong thu muc goc repo.
#
# Cach dung: Vivado GUI -> Tcl Console ->  source {D:/CAPSTONE PROJECT/CODE/sim/create_vivado_project.tcl}
# Sau do: Flow Navigator -> Run Simulation -> Run Behavioral Simulation.
# Doi testbench: set_property top TestShapeDecision [get_filesets sim_1]  (hoac chuot phai -> Set as Top).
#
# Thu muc chay cua xsim la vivado/tsa/tsa.sim/sim_1/behav/xsim; cac testbench tu tim goc repo
# (ham tb_path) nen khong can chep Test.hex / vectors / dataset vao do.

set root [file normalize [file join [file dirname [file normalize [info script]]] ..]]
set part xc7k70tfbv676-1

create_project tsa [file join $root vivado tsa] -part $part -force

set rtl {
    traffic_sign_top.v stage1_top.v FSM.v image_bram.v stage1_edge_pipeline.v Convolution_Engine.v
    gradient_cross_engine.v LBuffer_WinGen.v {Line Buffer.v} Window_Gen.v
    stage2_top.v integral_projection_unit.v multiplierless_extent_unit.v hardware_shape_decision.v
}
set tbs {
    TestTrafficSignTop.v TestIntegralProjection.v TestExtentUnit.v TestShapeDecision.v TestFSM.v
    TestStage1Top.v TestLineBuffer.v Test_LBuffWinGen.v TestConvolutionEngine.v TestGradientEngine.v
    TestEdgePipeline.v
}
# Vivado dung Tcl 8.5 (khong co lmap)
set rtl_paths {}; foreach f $rtl { lappend rtl_paths [file join $root $f] }
set tb_paths  {}; foreach f $tbs { lappend tb_paths  [file join $root $f] }
add_files -norecurse -fileset sources_1 $rtl_paths
add_files -norecurse -fileset sim_1     $tb_paths
# Test.hex: INIT_FILE mac dinh cua image_bram (Vivado chep vao thu muc mo phong / tong hop)
# (khong bat buoc: neu khong add duoc thi bo qua, testbench van tu tim file)
if {[catch {
    add_files -norecurse -fileset sources_1 [file join $root Test.hex]
    set_property file_type {Memory Initialization Files} [get_files Test.hex]
} msg]} { puts "Bo qua Test.hex: $msg" }

set_property top traffic_sign_top [get_filesets sources_1]
set_property top TestTrafficSignTop [get_filesets sim_1]
set_property top_lib xil_defaultlib [get_filesets sim_1]
# Chay den $finish thay vi dung o 1000 ns mac dinh
set_property -name {xsim.simulate.runtime} -value {-all} -objects [get_filesets sim_1]
update_compile_order -fileset sources_1
update_compile_order -fileset sim_1
puts "Da tao [file join $root vivado tsa tsa.xpr]. Run Simulation -> Run Behavioral Simulation."
