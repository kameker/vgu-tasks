CC = gcc
CFLAGS = -std=c99 -O2 -Wall -Wextra -Iinclude

hrv_clean.exe: src/main.c src/hrv.c include/hrv.h
	$(CC) $(CFLAGS) src/main.c src/hrv.c -o hrv_clean.exe -lm

.PHONY: clean
clean:
	$(RM) hrv_clean.exe
