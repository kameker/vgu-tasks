#ifndef ECG_H
#define ECG_H
typedef struct { int count; double depth, rs_time; } EcgResult;
int analyze_ecg(const char *filename, EcgResult *result);
#endif
