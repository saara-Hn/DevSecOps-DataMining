#include <stdio.h>
#include <string.h>

int add(int a, int b)
{
    return a + b;
}

int is_even(int value)
{
    return value % 2 == 0;
}

int max_int(int a, int b)
{
    return a > b ? a : b;
}

void copy_name(char *dst, const char *src)
{
    strcpy(dst, src);
}
