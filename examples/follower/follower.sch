v {xschem version=3.4.8RC file_version=1.3}
G {}
K {}
V {}
S {}
F {}
E {}
N 20 -80 20 -40 {lab=vdd}
N -100 0 -40 0 {lab=in}
N 20 40 20 100 {lab=out}
N 20 70 120 70 {lab=out}
N -60 140 -40 140 {lab=gnd}
N -60 140 -60 200 {lab=gnd}
N -60 200 20 200 {lab=gnd}
N 20 180 20 200 {lab=gnd}
N 20 200 20 220 {lab=gnd}
C {freegan/hemt_e.sym} 0 0 0 0 {name=Xfollow model=hemt_e w=36u nf=2 l=2u lgs=2u lgd=2u}
C {freegan/hemt_d.sym} 0 140 0 0 {name=Xsink model=hemt_d w=12u nf=1 l=2u lgs=2u lgd=2u}
C {devices/ipin.sym} -100 0 0 0 {name=p1 lab=in}
C {devices/opin.sym} 120 70 0 0 {name=p2 lab=out}
C {devices/iopin.sym} 20 -80 0 0 {name=p3 lab=vdd}
C {devices/iopin.sym} 20 220 0 0 {name=p4 lab=gnd}
C {devices/iopin.sym} 100 140 0 0 {name=p5 lab=sub}
C {devices/lab_pin.sym} 40 0 2 0 {name=p6 lab=sub}
N 40 140 100 140 {lab=sub}
