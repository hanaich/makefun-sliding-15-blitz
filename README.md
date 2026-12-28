# Sliding 15-Puzzle Blitz: Fastest Solver

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/hanaich/makefun-sliding-15-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/hanaich/makefun-sliding-15-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Exact solver for every board in the input file: A* search guided by
additive pattern databases. The 15 tiles are split into three disjoint
groups of five; `tables.txt` holds, for each group, a precomputed table
(zlib + base64) of the moves needed beyond Manhattan distance to bring
that group's tiles home, for every placement of those tiles and the
blank. Summed over the groups with the total Manhattan distance this is
an admissible, consistent heuristic, so the first time the goal board
is expanded its depth is proven to be the fewest possible moves.

## Run

```sh
python3 main.py   # reads the one file in /input, writes /output/<id>.out
```

SPDX-License-Identifier: MIT
