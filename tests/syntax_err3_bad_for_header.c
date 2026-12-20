// SYNTAX ERROR 3: malformed for-loop header (comma instead of semicolon)
int s = 0;
for (int i = 0, i < 10; i++) {
    s = s + i;
}
