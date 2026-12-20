// Int-to-float promotion, assignment initialization.
int i;
float total = .5;
for (i = 0; i < 3; i = i + 1) {
    total = total + (1.0e0 - .5);
}
total = total + 1;
