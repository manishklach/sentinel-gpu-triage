/* Encode driver strings and kernel log bytes as valid, single-line JSON. */
#ifndef SENTINEL_JSON_STRING_H
#define SENTINEL_JSON_STRING_H
#include <stdio.h>
static void json_string(const char *text)
{
    putchar('"');
    for (const unsigned char *p = (const unsigned char *)text; *p; ++p) {
        if (*p == '"' || *p == '\\') printf("\\%c", *p);
        else if (*p < 32 || *p >= 127) printf("\\u%04x", *p);
        else putchar(*p);
    }
    putchar('"');
}
#endif
