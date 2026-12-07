OPENQASM 3.0;
include "stdgates.inc";
gate Bell _gate_q_0, _gate_q_1 {
  h _gate_q_0;
  cx _gate_q_0, _gate_q_1;
}
qubit[4] q;
x q[1];
x q[2];
h q[0];
s q[0];
swap q[0], q[1];
cx q[1], q[2];
ry(pi/3) q[3];
cz q[2], q[3];
ch q[2], q[3];
rz(pi/4) q[0];
ccx q[0], q[1], q[3];
Bell q[2], q[0];
t q[2];
