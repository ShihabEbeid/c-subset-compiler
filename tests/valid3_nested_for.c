// VALID 3: nested for loops (one counts up with i = i + 1, one counts down with j--)
int i;
int total = 0;
for (i = 1; i <= 3; i = i + 1) {
    for (int j = 5; j > i; j--) {
        total = total + i * j;
    }
}
