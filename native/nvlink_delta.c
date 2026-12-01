/* Compare two nvidia-smi nvlink -gt d snapshots for the same GPU. */
#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define LINK_CAPACITY 64

struct counter {
    bool present;
    uint64_t kib;
};

struct snapshot {
    struct counter links[LINK_CAPACITY][2];
};

static bool read_snapshot(const char *path, struct snapshot *snapshot)
{
    FILE *file = fopen(path, "r");
    if (!file) {
        perror(path);
        return false;
    }
    char line[1024];
    bool valid = true;
    while (fgets(line, sizeof line, file)) {
        char *p = line;
        while (isspace((unsigned char)*p)) ++p;
        if (!*p || strncmp(p, "GPU ", 4) == 0) continue;
        unsigned link;
        char field[3];
        int offset = 0;
        if (sscanf(p, "Link %u: Data %2s: %n", &link, field, &offset) != 2 ||
            !offset || link >= LINK_CAPACITY || !isdigit((unsigned char)p[offset])) {
            valid = false;
            break;
        }
        errno = 0;
        char *end;
        uintmax_t value = strtoumax(p + offset, &end, 10);
        int direction = strcmp(field, "Rx") == 0;
        if (errno || value > UINT64_MAX || (!direction && strcmp(field, "Tx") != 0) ||
            strncmp(end, " KiB", 4) != 0 || end[4 + strspn(end + 4, " \t\r\n")] ||
            snapshot->links[link][direction].present) {
            valid = false;
            break;
        }
        snapshot->links[link][direction] = (struct counter){true, (uint64_t)value};
    }
    if (ferror(file)) valid = false;
    fclose(file);
    if (!valid) fprintf(stderr, "%s: invalid or duplicate NVLink payload record\n", path);
    return valid;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        fprintf(stderr, "Usage: %s BEFORE.log AFTER.log\n", argv[0]);
        return 2;
    }
    struct snapshot before = {0}, after = {0};
    if (!read_snapshot(argv[1], &before) || !read_snapshot(argv[2], &after)) return 1;
    uint64_t total[2] = {0};
    unsigned links = 0;
    for (unsigned i = 0; i < LINK_CAPACITY; ++i) {
        bool present = before.links[i][0].present;
        for (unsigned d = 0; d < 2; ++d) {
            struct counter a = before.links[i][d], b = after.links[i][d];
            if (a.present != present || b.present != present || b.kib < a.kib ||
                UINT64_MAX - total[d] < b.kib - a.kib) {
                fprintf(stderr, "Link %u: incomplete pair, reset or overflow\n", i);
                return 1;
            }
            total[d] += b.kib - a.kib;
        }
        if (present) ++links;
    }
    if (!links) {
        fputs("No NVLink payload counters found\n", stderr);
        return 1;
    }
    printf("{\"links\":%u,\"tx_kib\":%" PRIu64 ",\"rx_kib\":%" PRIu64 "}\n",
           links, total[0], total[1]);
    return 0;
}
