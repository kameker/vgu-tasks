#include <stdio.h>
#include <math.h>
#include "ecg.h"
#define MAX_SAMPLES 1000000
static double t[MAX_SAMPLES], x[MAX_SAMPLES];
int analyze_ecg(const char *filename, EcgResult *result) {
    FILE *file = fopen(filename, "r");
    char line[256];
    int n = 0, i, j, peak, bottom, points;
    double min = 1e100, max = -1e100, avg = 0, dt, threshold;
    double baseline, depth, sum_depth = 0, sum_time = 0;
    if (!file) { perror(filename); return 0; }
    while (fgets(line, sizeof line, file)) {
        double time, value;
        if (sscanf(line, "%lf,%lf", &time, &value) != 2) continue;
        if (n == MAX_SAMPLES || !isfinite(time) || !isfinite(value)) {
            printf("Invalid value or too many samples\n"); fclose(file); return 0;
        }
        t[n] = time; x[n++] = value; avg += value;
        if (value < min) min = value;
        if (value > max) max = value;
    }
    fclose(file);
    if (n < 3 || t[n-1] <= t[0] || max - min < 1e-9) {
        printf("Invalid or empty signal: %s\n", filename); return 0;
    }
    dt = (t[n-1] - t[0]) / (n-1);
    for (i = 1; i < n; i++) {
        if (t[i] <= t[i-1] || fabs(t[i] - t[i-1] - dt) > dt * 0.05) {
            printf("Time values must be evenly spaced and increasing\n"); return 0;
        }
    }
    avg /= n; threshold = avg + (max - avg) * 0.35;
    result->count = 0;
    printf("\nFile: %s\nBeat  R time(s)  S time(s)  S depth(mV)  R-S(ms)\n", filename);
    for (i = 1; i < n - 1; i++) {
        if (x[i] < threshold || x[i] < x[i-1] || x[i] <= x[i+1]) continue;
        peak = i;
        for (j = i + 1; j < n && t[j] - t[i] < 0.20; j++) if (x[j] > x[peak]) peak = j;
        bottom = peak;
        for (j = peak + 1; j < n && t[j] - t[peak] <= 0.12; j++) if (x[j] < x[bottom]) bottom = j;
        /* Approximate baseline 200 to 120 ms before R. */
        baseline = 0; points = 0;
        for (j = peak - 1; j >= 0 && t[peak] - t[j] <= 0.20; j--) {
            if (t[peak] - t[j] >= 0.12) { baseline += x[j]; points++; }
        }
        if (bottom > peak && points > 0) {
            depth = baseline / points - x[bottom];
            if (depth > 0) {
                double rs = (t[bottom] - t[peak]) * 1000;
                result->count++; sum_depth += depth; sum_time += rs;
                printf("%4d  %9.3f  %9.3f  %11.4f  %7.1f\n", result->count, t[peak], t[bottom], depth, rs);
            }
        }
        i = peak;
        while (i + 1 < n && t[i+1] - t[peak] < 0.30) i++;
    }
    if (!result->count) { printf("No measurable S waves found\n"); return 0; }
    result->depth = sum_depth / result->count; result->rs_time = sum_time / result->count;
    printf("Mean S depth: %.4f mV; mean R-to-S time: %.1f ms\n", result->depth, result->rs_time);
    return 1;
}
