# Результаты обработки текста

В 12 главах после очистки осталось 10483 токенов. В словаре 2287 словоформ.

## Темы LDA

- Тема 1: bank, finger, filled, larger, animals, general, muttering, edge, sharply, shoulders, chance, grass, nice, remarkable, taste, usually, decided, assembled, forehead, hurriedly.
- Тема 2: alice, little, rabbit, said, way, like, thought, time, door, think, went, oh, eat, quite, wonder, moment, came, did, sure, thing.
- Тема 3: said, king, alice, hatter, jury, queen, court, rabbit, white, little, did, dormouse, voice, know, began, just, witness, added, head, read.
- Тема 4: said, alice, little, know, like, went, turtle, queen, mock, did, gryphon, time, thought, mouse, say, duchess, began, cat, come, thing.

## Сравнение по главам

Последний столбец показывает число общих слов между топ-20 TF-IDF главы и топ-20 её доминирующей темы.

| Глава | Тема 1 | Тема 2 | Тема 3 | Тема 4 | Доминирующая тема | Общих слов |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| I | 0.03% | 99.90% | 0.03% | 0.03% | 2 | 10 |
| II | 0.03% | 0.03% | 0.03% | 99.90% | 4 | 7 |
| III | 0.04% | 0.04% | 0.04% | 99.89% | 4 | 6 |
| IV | 0.03% | 99.92% | 0.03% | 0.03% | 2 | 6 |
| V | 0.03% | 0.03% | 0.03% | 99.91% | 4 | 4 |
| VI | 0.02% | 0.03% | 0.03% | 99.92% | 4 | 10 |
| VII | 0.03% | 0.03% | 0.03% | 99.92% | 4 | 6 |
| VIII | 0.03% | 0.03% | 0.03% | 99.92% | 4 | 7 |
| IX | 0.03% | 0.03% | 0.03% | 99.92% | 4 | 12 |
| X | 0.03% | 0.03% | 0.03% | 99.91% | 4 | 5 |
| XI | 0.03% | 0.03% | 99.90% | 0.04% | 3 | 10 |
| XII | 0.03% | 0.03% | 99.91% | 0.03% | 3 | 9 |

## Топ-20 TF-IDF по главам

### I — Down the Rabbit-Hole

1. `alice` — 0.326190
2. `little` — 0.174745
3. `key` — 0.152283
4. `way` — 0.151445
5. `eat` — 0.144599
6. `rabbit` — 0.138445
7. `bats` — 0.133822
8. `like` — 0.128146
9. `think` — 0.128146
10. `door` — 0.121139
11. `bottle` — 0.114928
12. `dinah` — 0.113905
13. `time` — 0.104847
14. `wonder` — 0.103834
15. `cats` — 0.101522
16. `fell` — 0.101522
17. `marked` — 0.101522
18. `cake` — 0.100366
19. `candle` — 0.100366
20. `dark` — 0.100366

### II — The Pool of Tears

1. `mouse` — 0.357688
2. `alice` — 0.287204
3. `little` — 0.187787
4. `cats` — 0.168463
5. `pool` — 0.168463
6. `oh` — 0.167591
7. `swam` — 0.158614
8. `dear` — 0.139445
9. `said` — 0.132556
10. `mabel` — 0.126891
11. `cried` — 0.120866
12. `feet` — 0.120866
13. `fan` — 0.108976
14. `gloves` — 0.108976
15. `like` — 0.099417
16. `thought` — 0.099417
17. `way` — 0.099417
18. `went` — 0.099417
19. `tears` — 0.097936
20. `things` — 0.097611

### III — A Caucus-Race and a Long Tale

1. `said` — 0.368130
2. `mouse` — 0.350598
3. `dodo` — 0.320447
4. `alice` — 0.249029
5. `lory` — 0.160223
6. `prizes` — 0.155470
7. `race` — 0.155470
8. `dry` — 0.141534
9. `thimble` — 0.124376
10. `know` — 0.119101
11. `dinah` — 0.105865
12. `course` — 0.105179
13. `birds` — 0.095995
14. `soon` — 0.095676
15. `party` — 0.084692
16. `old` — 0.076796
17. `did` — 0.075791
18. `crowded` — 0.070767
19. `thing` — 0.070164
20. `question` — 0.068340

### IV — The Rabbit Sends in a Little Bill

1. `alice` — 0.289832
2. `window` — 0.214797
3. `little` — 0.205687
4. `rabbit` — 0.194441
5. `puppy` — 0.187948
6. `gloves` — 0.161412
7. `chimney` — 0.161098
8. `bottle` — 0.138353
9. `fan` — 0.138353
10. `said` — 0.130892
11. `room` — 0.116048
12. `heard` — 0.115087
13. `sure` — 0.115087
14. `grow` — 0.109697
15. `ann` — 0.107399
16. `honour` — 0.107399
17. `mary` — 0.107399
18. `stick` — 0.107399
19. `yer` — 0.107399
20. `door` — 0.097220

### V — Advice from a Caterpillar

1. `caterpillar` — 0.459721
2. `said` — 0.438903
3. `alice` — 0.295416
4. `pigeon` — 0.290872
5. `serpent` — 0.218154
6. `youth` — 0.145436
7. `eggs` — 0.121197
8. `father` — 0.104085
9. `size` — 0.099032
10. `little` — 0.092845
11. `hookah` — 0.083268
12. `mouth` — 0.074833
13. `old` — 0.074833
14. `serpents` — 0.072718
15. `bit` — 0.069265
16. `tried` — 0.069265
17. `know` — 0.067524
18. `mushroom` — 0.066022
19. `neck` — 0.066022
20. `sir` — 0.066022

### VI — Pig and Pepper

1. `said` — 0.361599
2. `alice` — 0.330825
3. `footman` — 0.309323
4. `cat` — 0.300128
5. `baby` — 0.227700
6. `mad` — 0.201140
7. `duchess` — 0.160005
8. `wow` — 0.132567
9. `like` — 0.123098
10. `cook` — 0.117332
11. `pig` — 0.117332
12. `little` — 0.107710
13. `did` — 0.092323
14. `door` — 0.091431
15. `grunted` — 0.088378
16. `know` — 0.076936
17. `thought` — 0.076936
18. `went` — 0.076936
19. `cheshire` — 0.075900
20. `fish` — 0.075900

### VII — A Mad Tea-Party

1. `hatter` — 0.442639
2. `dormouse` — 0.409980
3. `said` — 0.363244
4. `alice` — 0.313991
5. `march` — 0.264868
6. `hare` — 0.252829
7. `twinkle` — 0.141446
8. `tea` — 0.132434
9. `time` — 0.110820
10. `draw` — 0.091107
11. `treacle` — 0.091107
12. `clock` — 0.088404
13. `know` — 0.086194
14. `asleep` — 0.080480
15. `say` — 0.066495
16. `replied` — 0.064021
17. `went` — 0.061567
18. `butter` — 0.060738
19. `mean` — 0.060197
20. `just` — 0.059845

### VIII — The Queen’s Croquet-Ground

1. `queen` — 0.447159
2. `said` — 0.339317
3. `alice` — 0.307752
4. `king` — 0.200604
5. `gardeners` — 0.181293
6. `soldiers` — 0.175159
7. `hedgehog` — 0.158631
8. `cat` — 0.153916
9. `executioner` — 0.135970
10. `procession` — 0.113308
11. `game` — 0.097947
12. `seven` — 0.097310
13. `head` — 0.094693
14. `went` — 0.078911
15. `flamingo` — 0.077848
16. `rose` — 0.077848
17. `tree` — 0.077156
18. `came` — 0.076704
19. `began` — 0.071020
20. `like` — 0.071020

### IX — The Mock Turtle’s Story

1. `turtle` — 0.401901
2. `said` — 0.389441
3. `mock` — 0.372131
4. `alice` — 0.355280
5. `gryphon` — 0.267213
6. `duchess` — 0.192839
7. `moral` — 0.156968
8. `queen` — 0.154865
9. `went` — 0.088820
10. `school` — 0.084254
11. `did` — 0.081988
12. `day` — 0.071763
13. `little` — 0.068323
14. `say` — 0.066413
15. `know` — 0.061491
16. `old` — 0.060575
17. `chin` — 0.059541
18. `quite` — 0.059033
19. `drawling` — 0.058863
20. `mustard` — 0.058863

### X — The Lobster Quadrille

1. `turtle` — 0.394024
2. `mock` — 0.380437
3. `gryphon` — 0.378058
4. `said` — 0.280640
5. `dance` — 0.232827
6. `alice` — 0.187093
7. `soup` — 0.163044
8. `join` — 0.161188
9. `beautiful` — 0.149457
10. `whiting` — 0.143278
11. `lobsters` — 0.125369
12. `oop` — 0.125369
13. `soo` — 0.125369
14. `lobster` — 0.107459
15. `sea` — 0.097563
16. `evening` — 0.089549
17. `sing` — 0.076906
18. `voice` — 0.072783
19. `beau` — 0.071639
20. `mouths` — 0.071639

### XI — Who Stole the Tarts?

1. `king` — 0.409957
2. `hatter` — 0.368903
3. `said` — 0.322526
4. `court` — 0.298296
5. `dormouse` — 0.258524
6. `witness` — 0.231558
7. `alice` — 0.129010
8. `jury` — 0.122968
9. `queen` — 0.117491
10. `bread` — 0.099432
11. `butter` — 0.099432
12. `rabbit` — 0.095823
13. `march` — 0.094605
14. `jurors` — 0.092623
15. `officers` — 0.092623
16. `cook` — 0.087834
17. `evidence` — 0.079546
18. `slates` — 0.079546
19. `tarts` — 0.079546
20. `hare` — 0.078838

### XII — Alice’s Evidence

1. `said` — 0.460979
2. `king` — 0.388860
3. `jury` — 0.256002
4. `alice` — 0.198854
5. `sister` — 0.156049
6. `queen` — 0.146342
7. `important` — 0.137847
8. `dream` — 0.133756
9. `rabbit` — 0.107418
10. `jurymen` — 0.103831
11. `verses` — 0.103831
12. `white` — 0.098901
13. `gave` — 0.093990
14. `little` — 0.090388
15. `slates` — 0.089171
16. `know` — 0.081349
17. `lizard` — 0.078770
18. `fit` — 0.077873
19. `unimportant` — 0.077873
20. `grown` — 0.070702
