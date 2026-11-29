#ifndef HRV_H
#define HRV_H

typedef struct {
    double time, rr, corrected;
    int artifact, corrected_ok;
} Interval;

int read_csv(const char *filename, Interval **data, int *count);
void find_artifacts(Interval *data, int count);
int write_csv(const char *filename, const Interval *data, int count);

#endif
