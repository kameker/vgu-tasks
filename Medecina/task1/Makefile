CC = gcc
CFLAGS = -std=c99 -O2 -Wall -Wextra -Iinclude
ecg_analysis.exe: src/main.c src/ecg.c include/ecg.h
	$(CC) $(CFLAGS) src/main.c src/ecg.c -o ecg_analysis.exe -lm
.PHONY: clean
clean:
	$(RM) ecg_analysis.exe
