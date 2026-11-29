#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "hrv.h"

int main(int argc, char **argv) {
    Interval *data;
    int count, i, artifacts = 0, unresolved = 0;
    if (argc != 3) {
        printf("Usage: hrv_clean input.csv output.csv\n");
        return 1;
    }
    if (strcmp(argv[1], argv[2]) == 0) {
        fprintf(stderr, "Input and output must be different files.\n");
        return 1;
    }
    if (!read_csv(argv[1], &data, &count)) return 1;
    find_artifacts(data, count);
    for (i = 0; i < count; i++) {
        artifacts += data[i].artifact;
        unresolved += !data[i].corrected_ok;
    }
    if (!write_csv(argv[2], data, count)) { free(data); return 1; }
    printf("Intervals: %d; flagged: %d; unresolved at edges: %d\n", count, artifacts, unresolved);
    printf("Output: %s\n", argv[2]);
    free(data);
    return 0;
}
