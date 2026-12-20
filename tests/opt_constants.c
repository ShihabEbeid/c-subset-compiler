// OPTIMIZATION TEST: constant folding, constant propagation, dead-code elimination
int a = 4;
int b = a * 3 + 2;
int c;
float f = 2;
float g = f / 4;
c = (b - 4) / a * 10;
for (a = 0; a < c; a = a + 1) {
    g = g + 1;
}
