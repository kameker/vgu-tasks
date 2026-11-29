#include <stdio.h>
#include "ecg.h"
int main(int argc, char **argv) {
    EcgResult current, reference;
    if (argc < 2 || argc > 3) {
        printf("Usage: ecg_analysis current.csv [reference.csv]\n"); return 1;
    }
    if (!analyze_ecg(argv[1], &current)) return 1;
    if (argc == 3) {
        if (!analyze_ecg(argv[2], &reference)) return 1;
        printf("\nCurrent minus reference: depth %+.4f mV, R-to-S time %+.1f ms\n",
               current.depth - reference.depth, current.rs_time - reference.rs_time);
    }
    printf("Exploratory measurements only; visually check each beat.\n");
    return 0;
}
