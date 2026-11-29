#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "hrv.h"

int read_csv(const char *filename, Interval **data, int *count) {
    FILE *file = fopen(filename, "r");
    char line[256], extra;
    int capacity = 1000, row = 0;
    if (!file) { perror(filename); return 0; }
    *data = malloc(capacity * sizeof **data);
    if (!*data) { fclose(file); return 0; }
    *count = 0;
    while (fgets(line, sizeof line, file)) {
        double time, rr;
        row++;
        if (row == 1 && strncmp(line, "time_s,rr_ms", 12) == 0) continue;
        if (sscanf(line, " %lf , %lf %c", &time, &rr, &extra) != 2 ||
            !isfinite(time) || !isfinite(rr) || time < 0 || rr <= 0 ||
            (*count > 0 && time <= (*data)[*count-1].time)) {
            fprintf(stderr, "Invalid row %d: expected increasing time_s,rr_ms\n", row);
            free(*data); fclose(file); return 0;
        }
        if (*count == capacity) {
            Interval *new_data;
            capacity *= 2;
            new_data = realloc(*data, capacity * sizeof **data);
            if (!new_data) { free(*data); fclose(file); return 0; }
            *data = new_data;
        }
        (*data)[*count].time = time;
        (*data)[*count].rr = rr;
        (*data)[*count].corrected = rr;
        (*data)[*count].artifact = 0;
        (*data)[*count].corrected_ok = 1;
        (*count)++;
    }
    fclose(file);
    if (*count < 5) { fprintf(stderr, "At least 5 intervals are required.\n"); free(*data); return 0; }
    return 1;
}

static double median(double *values, int n) {
    int i, j;
    for (i = 1; i < n; i++) {
        double value = values[i];
        j = i - 1;
        while (j >= 0 && values[j] > value) { values[j+1] = values[j]; j--; }
        values[j+1] = value;
    }
    return n % 2 ? values[n/2] : (values[n/2-1] + values[n/2]) / 2;
}

void find_artifacts(Interval *data, int count) {
    int i, j;
    for (i = 0; i < count; i++) {
        double neighbors[10], local;
        int n = 0;
        for (j = i - 5; j <= i + 5; j++) {
            if (j >= 0 && j < count && j != i && data[j].rr >= 300 && data[j].rr <= 2000)
                neighbors[n++] = data[j].rr;
        }
        if (data[i].rr < 300 || data[i].rr > 2000) data[i].artifact = 1;
        else if (n >= 4) {
            local = median(neighbors, n);
            if (fabs(data[i].rr - local) > 0.20 * local) data[i].artifact = 1;
        }
    }
    for (i = 0; i < count; i++) {
        int left, right;
        double fraction;
        if (!data[i].artifact) continue;
        left = i - 1;
        right = i + 1;
        while (left >= 0 && data[left].artifact) left--;
        while (right < count && data[right].artifact) right++;
        if (left < 0 || right >= count) { data[i].corrected_ok = 0; continue; }
        fraction = (data[i].time - data[left].time) / (data[right].time - data[left].time);
        data[i].corrected = data[left].rr + fraction * (data[right].rr - data[left].rr);
    }
}

int write_csv(const char *filename, const Interval *data, int count) {
    FILE *file = fopen(filename, "wx");
    int i, ok = 1;
    if (!file) { perror(filename); return 0; }
    if (fprintf(file, "time_s,original_rr_ms,corrected_rr_ms,artifact\n") < 0) ok = 0;
    for (i = 0; i < count && ok; i++) {
        if (fprintf(file, "%.6f,%.6f,", data[i].time, data[i].rr) < 0) ok = 0;
        if (data[i].corrected_ok && fprintf(file, "%.6f", data[i].corrected) < 0) ok = 0;
        if (fprintf(file, ",%d\n", data[i].artifact) < 0) ok = 0;
    }
    if (fclose(file) != 0) ok = 0;
    if (!ok) fprintf(stderr, "Error writing %s\n", filename);
    return ok;
}
