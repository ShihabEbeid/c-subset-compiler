// LEXICAL ERRORS: invalid characters and malformed numbers
int a = 12abc;
float b = 3.14.15;
int c = 5 @ 2;
for (int i = 0; i < 3; i++) {
    c = c # 1;
}
