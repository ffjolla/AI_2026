# Run results

## White to Move

FEN: `8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1`  
Static evaluation: +0.13

| Depth | Algorithm | Nodes Explored | Time (ms) | Best Move | Score | Principal Variation |
|:-:|:--|--:|--:|:-:|--:|:--|
| 1 | MiniMax | 9 | 0.99 | Qxd5 | +9.41 | Qxd5 |
| 1 | Alpha-Beta | 9 | 0.97 | Qxd5 | +9.41 | Qxd5 |
| 2 | MiniMax | 214 | 21.96 | Qxd5 | +9.31 | Qxd5 Kg8 |
| 2 | Alpha-Beta | 25 | 2.00 | Qxd5 | +9.31 | Qxd5 Kg8 |
| 3 | MiniMax | 4,547 | 602.27 | Qxd5 | +9.94 | Qxd5 f6 Qf7+ |
| 3 | Alpha-Beta | 111 | 9.14 | Qxd5 | +9.94 | Qxd5 f6 Qf7+ |
| 4 | MiniMax | 109,986 | 14,805.21 | Qxd5 | +9.37 | Qxd5 Kg8 Kg1 g5 |
| 4 | Alpha-Beta | 486 | 57.56 | Qxd5 | +9.37 | Qxd5 Kg8 Kg1 g5 |

Improvement with Alpha-Beta:

| Depth | Nodes saved | Fewer nodes | Faster |
|:-:|--:|--:|--:|
| 1 | 0.0% | 1.0x | 1.0x |
| 2 | 88.3% | 8.6x | 11.0x |
| 3 | 97.6% | 41.0x | 65.9x |
| 4 | 99.6% | 226.3x | 257.2x |

![White to Move](chart_white.png)

## Black to Move

FEN: `8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 b - - 0 1`  
Static evaluation: +0.13

| Depth | Algorithm | Nodes Explored | Time (ms) | Best Move | Score | Principal Variation |
|:-:|:--|--:|--:|:-:|--:|:--|
| 1 | MiniMax | 29 | 7.82 | Qxf3+ | -9.60 | Qxf3+ |
| 1 | Alpha-Beta | 29 | 3.69 | Qxf3+ | -9.60 | Qxf3+ |
| 2 | MiniMax | 508 | 77.26 | Qg5+ | +0.17 | Qg5+ Kf1 |
| 2 | Alpha-Beta | 90 | 11.21 | Qg5+ | +0.17 | Qg5+ Kf1 |
| 3 | MiniMax | 12,720 | 2,139.87 | Qxd4 | -2.41 | Qxd4 Kh1 Qxf2 |
| 3 | Alpha-Beta | 757 | 131.60 | Qxd4 | -2.41 | Qxd4 Kh1 Qxf2 |
| 4 | MiniMax | 289,748 | 43,284.97 | Qxd4 | -0.81 | Qxd4 Kg1 Qa1+ Qd1 |
| 4 | Alpha-Beta | 2,874 | 287.97 | Qxd4 | -0.81 | Qxd4 Kg1 Qa1+ Qd1 |

Improvement with Alpha-Beta:

| Depth | Nodes saved | Fewer nodes | Faster |
|:-:|--:|--:|--:|
| 1 | 0.0% | 1.0x | 2.1x |
| 2 | 82.3% | 5.6x | 6.9x |
| 3 | 94.0% | 16.8x | 16.3x |
| 4 | 99.0% | 100.8x | 150.3x |

![Black to Move](chart_black.png)
