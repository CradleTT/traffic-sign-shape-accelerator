# Chay toan bo testbench tu kiem tra bang Vivado XSim (non-project mode, khong can tao project).
#
# Cach dung (Windows):
#   - Vivado GUI: Tcl Console ->  source {D:/CAPSTONE PROJECT/CODE/sim/run_xsim.tcl}
#   - Vivado Tcl Shell / cmd sau khi chay settings64.bat:  vivado -mode batch -source sim/run_xsim.tcl
# Tuy chon: chi chay mot so testbench ->  set ::xsim_only {TestTrafficSignTop}  truoc khi source.
#
# Script tu tao sim/xsim_run/, bien dich (xvlog), elaborate (xelab), chay (xsim -R = run -all)
# tung testbench, roi in dong PASS / FAIL / Accuracy cua moi testbench va bang tong ket.
# TestTrafficSignTop can dataset/tb_expected.txt (python golden_model/gen_dataset_expected.py).

set root [file normalize [file join [file dirname [file normalize [info script]]] ..]]
set run  [file join $root sim xsim_run]
file mkdir $run
# INIT_FILE mac dinh cua image_bram la "Test.hex" (tuong doi): chep vao thu muc chay de khong co canh bao
file copy -force [file join $root Test.hex] $run

set S1 {stage1_edge_pipeline.v Convolution_Engine.v gradient_cross_engine.v LBuffer_WinGen.v {Line Buffer.v} Window_Gen.v}
set tests [list \
    [list TestIntegralProjection {TestIntegralProjection.v integral_projection_unit.v}] \
    [list TestExtentUnit         {TestExtentUnit.v multiplierless_extent_unit.v}] \
    [list TestShapeDecision      {TestShapeDecision.v hardware_shape_decision.v}] \
    [list TestFSM                {TestFSM.v FSM.v}] \
    [list TestLineBuffer         {TestLineBuffer.v {Line Buffer.v}}] \
    [list Test_LBuffWinGen       {Test_LBuffWinGen.v LBuffer_WinGen.v {Line Buffer.v} Window_Gen.v}] \
    [list TestConvolutionEngine  {TestConvolutionEngine.v Convolution_Engine.v}] \
    [list TestGradientEngine     {TestGradientEngine.v gradient_cross_engine.v}] \
    [list TestEdgePipeline       [concat TestEdgePipeline.v $S1]] \
    [list TestStage1Top          [concat TestStage1Top.v stage1_top.v FSM.v image_bram.v $S1]] \
    [list TestTrafficSignTop     [concat TestTrafficSignTop.v traffic_sign_top.v stage1_top.v FSM.v image_bram.v $S1 \
                                  stage2_top.v integral_projection_unit.v multiplierless_extent_unit.v hardware_shape_decision.v]] \
]

proc grep_log {path pattern} {
    set out {}
    if {![file exists $path]} { return $out }
    set fh [open $path r]
    while {[gets $fh line] >= 0} { if {[regexp $pattern $line]} { lappend out $line } }
    close $fh
    return $out
}

# Chay mot lenh Xilinx. exec bao loi ca khi cong cu chi ghi ra stderr, nen ket qua
# duoc danh gia bang file log (dong ERROR) chu khong bang ma tra ve cua exec.
proc xrun {log args} {
    catch {exec {*}$args -log $log} msg
    if {![file exists $log]} { puts "  Khong chay duoc: $args\n  $msg"; return 1 }
    return [expr {[llength [grep_log $log {^ERROR}]] > 0}]
}

set old_dir [pwd]
cd $run
set summary {}
foreach t $tests {
    lassign $t tb files
    if {[info exists ::xsim_only] && [lsearch -exact $::xsim_only $tb] < 0} { continue }
    if {$tb eq "TestTrafficSignTop" && ![file exists [file join $root dataset tb_expected.txt]]} {
        puts "SKIP $tb: thieu dataset/tb_expected.txt (chay: python golden_model/gen_dataset_expected.py)"
        lappend summary [list $tb SKIP]
        continue
    }
    puts "=== $tb"
    # File .prj de duong dan co khoang trang ("Line Buffer.v", "CAPSTONE PROJECT") khong bi tach
    set prj [file join $run $tb.prj]
    set fh [open $prj w]
    foreach f $files { puts $fh "verilog work \"[file join $root $f]\"" }
    close $fh
    if {[xrun xvlog_$tb.log xvlog -prj $prj]} {
        puts "  LOI bien dich, xem [file join $run xvlog_$tb.log]"
        foreach l [grep_log xvlog_$tb.log {ERROR}] { puts "  $l" }
        lappend summary [list $tb COMPILE_ERROR]; continue
    }
    if {[xrun xelab_$tb.log xelab -debug off -relax work.$tb -s ${tb}_snap]} {
        puts "  LOI elaborate, xem [file join $run xelab_$tb.log]"
        foreach l [grep_log xelab_$tb.log {ERROR}] { puts "  $l" }
        lappend summary [list $tb ELAB_ERROR]; continue
    }
    xrun xsim_$tb.log xsim ${tb}_snap -R
    set res [grep_log xsim_$tb.log {PASS|FAIL|Accuracy|SAI|ERROR}]
    foreach l $res { puts "  $l" }
    if {[llength [grep_log xsim_$tb.log {^PASS}]] > 0 && [llength [grep_log xsim_$tb.log {^FAIL}]] == 0} {
        lappend summary [list $tb PASS]
    } else {
        lappend summary [list $tb FAIL]
    }
}
cd $old_dir

puts "\n===== Tong ket (log trong $run) ====="
foreach s $summary { puts [format "  %-24s %s" [lindex $s 0] [lindex $s 1]] }
