"""Exact 15-puzzle solver: A* over additive pattern databases.

Tiles are split into three disjoint groups of five.  For each group a
precomputed table (tables.txt, zlib + base64) gives, for every placement
of the group's tiles and the blank, how many moves beyond the group's
Manhattan distance are needed to bring those tiles home.  The sum over
the three groups plus the total Manhattan distance is an admissible,
consistent heuristic.  Search is A* with buckets by f = g + h (f only
ever grows by 0 or 2), deepest node first inside a bucket, and a
best-g table so no board is expanded twice at a worse depth.  The
answer is the depth of the goal when it is expanded, which A* proves
optimal.

Determinism: nothing here reads the clock, a random source, or hash
order (the best-g dict is only probed, never iterated), neighbour
order is fixed, and input files are processed in sorted name order,
so repeated runs on the same input write byte-identical output.
"""
import base64
import bisect
import os
import zlib

GROUPS = ((1, 2, 3, 5, 6), (4, 7, 8, 11, 12), (9, 10, 13, 14, 15))

# Neighbour cells of each cell.
NEIGH = []
for _i in range(16):
    _r, _c = divmod(_i, 4)
    _ns = []
    if _r > 0:
        _ns.append(_i - 4)
    if _r < 3:
        _ns.append(_i + 4)
    if _c > 0:
        _ns.append(_i - 1)
    if _c < 3:
        _ns.append(_i + 1)
    NEIGH.append(tuple(_ns))
NEIGH = tuple(NEIGH)

# MD[tile][cell]: Manhattan distance of tile from home when on cell.
MD = [[0] * 16]
for _t in range(1, 16):
    _home = _t - 1
    MD.append([abs(_c // 4 - _home // 4) + abs(_c % 4 - _home % 4)
               for _c in range(16)])

# Per tile: (group, weight of its digit in the packed group indices,
# shift of its group index in the packed integer).
TW = [None] * 16
for _gi, _g in enumerate(GROUPS):
    for _i, _t in enumerate(_g):
        TW[_t] = (_gi, (1 << (4 * _i)) << (24 * _gi), 24 * _gi)
TW = tuple(TW)

BLANK_COEF = (1 << 20) | (1 << 44) | (1 << 68)
GOAL = sum((i + 1) << (4 * i) for i in range(15))

# HIGH[x]: rank contribution of the first three ranked digits
# (q0 = high nibble of x, q1 = middle, q2 = low), with the set of those
# three cells packed above bit 23.
HIGH = [0] * 4096
for _x in range(4096):
    _q0 = _x >> 8
    _q1 = (_x >> 4) & 15
    _q2 = _x & 15
    HIGH[_x] = (_q0 * 360360 + (_q1 - (_q0 < _q1)) * 24024
                + (_q2 - (_q0 < _q2) - (_q1 < _q2)) * 1716
                | ((1 << _q0) | (1 << _q1) | (1 << _q2)) << 23)


def excess(table, idx):
    """Table byte for a group index (digits: 5 tile cells, then blank).

    Ranked digit order is the tile cells in reverse group order, then
    the blank; the rank is the usual permutation rank among 16 cells.
    """
    high = HIGH[(idx >> 8) & 4095]
    mask = high >> 23
    q3 = (idx >> 4) & 15
    q4 = idx & 15
    q5 = idx >> 20
    rank = ((high & 8388607)
            + (q3 - (mask & ((1 << q3) - 1)).bit_count()) * 132
            + (q4 - (mask & ((1 << q4) - 1)).bit_count() - (q3 < q4)) * 11
            + q5 - (mask & ((1 << q5) - 1)).bit_count()
            - (q3 < q5) - (q4 < q5))
    return table[rank]


def solve(board, tables):
    pos = [0] * 16
    for i, t in enumerate(board):
        pos[t] = i
    blank = pos[0]
    packed_idx = 0
    esum = 0
    md = 0
    es = []
    for gi, group in enumerate(GROUPS):
        idx = blank << 20
        for i, t in enumerate(group):
            idx += pos[t] << (4 * i)
            md += MD[t][pos[t]]
        packed_idx |= idx << (24 * gi)
        e = excess(tables[gi], idx)
        es.append(e)
        esum += e
    state = 0
    for i, t in enumerate(board):
        state |= t << (4 * i)
    # Buckets by (f - h0) // 2.  Each bucket is [stacks by depth g,
    # sorted list of depths that currently hold entries]; the deepest
    # entry of the lowest f bucket is expanded next.
    buckets = [[[[] for _ in range(90)], [0]]]
    buckets[0][0][0].append(
        (state, blank, -1, packed_idx, es[0], es[1], es[2], md, esum))
    best = {state: 0}
    best_get = best.get
    high_table = HIGH
    neigh = NEIGH
    tw = TW
    md_table = MD
    blank_coef = BLANK_COEF
    goal = GOAL
    insort = bisect.insort
    cur = 0
    while True:
        stacks, active = buckets[cur]
        if not active:
            cur += 1
            if cur == len(buckets):
                buckets.append([[[] for _ in range(90)], []])
            continue
        g = active[-1]
        stack = stacks[g]
        state, blank, prev, packed_idx, e0, e1, e2, md, esum = stack.pop()
        if not stack:
            active.pop()
        if g > best_get(state, 999):
            continue
        if state == goal:
            return g
        ng = g + 1
        parent_h = md + 2 * esum
        if cur + 1 == len(buckets):
            buckets.append([[[] for _ in range(90)], []])
        for nb in neigh[blank]:
            if nb == prev:
                continue
            t = (state >> (4 * nb)) & 15
            ns = state + (t << (4 * blank)) - (t << (4 * nb))
            if ng >= best_get(ns, 999):
                continue
            gi, weight, shift = tw[t]
            n_packed = (packed_idx + (nb - blank) * blank_coef
                        + (blank - nb) * weight)
            idx = (n_packed >> shift) & 16777215
            high = high_table[(idx >> 8) & 4095]
            mask = high >> 23
            q3 = (idx >> 4) & 15
            q4 = idx & 15
            q5 = idx >> 20
            rank = ((high & 8388607)
                    + (q3 - (mask & ((1 << q3) - 1)).bit_count()) * 132
                    + (q4 - (mask & ((1 << q4) - 1)).bit_count()
                       - (q3 < q4)) * 11
                    + q5 - (mask & ((1 << q5) - 1)).bit_count()
                    - (q3 < q5) - (q4 < q5))
            e_new = tables[gi][rank]
            if gi == 0:
                n_esum = esum - e0 + e_new
                ne0, ne1, ne2 = e_new, e1, e2
            elif gi == 1:
                n_esum = esum - e1 + e_new
                ne0, ne1, ne2 = e0, e_new, e2
            else:
                n_esum = esum - e2 + e_new
                ne0, ne1, ne2 = e0, e1, e_new
            n_md = md + md_table[t][blank] - md_table[t][nb]
            best[ns] = ng
            # Child f is the parent f or parent f + 2.
            bi = cur if n_md + 2 * n_esum < parent_h else cur + 1
            b_stacks, b_active = buckets[bi]
            b_stack = b_stacks[ng]
            if not b_stack:
                insort(b_active, ng)
            b_stack.append((ns, nb, blank, n_packed,
                            ne0, ne1, ne2, n_md, n_esum))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "tables.txt")) as f:
        tables = [zlib.decompress(base64.b64decode(line))
                  for line in f.read().split()]
    # The grader hands the input/output directories over as
    # MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR (a container sets them to
    # /input and /output); fall back to those paths when unset.
    # Process every input file in sorted (deterministic) order:
    # os.listdir order is arbitrary, so picking element [0] of it can
    # answer a different file from run to run when more than one
    # file is present, which reads as nondeterministic output.
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    entries = sorted(os.listdir(input_dir))
    names = [name for name in entries if name.endswith(".in")]
    if not names:
        names = [name for name in entries
                 if os.path.isfile(os.path.join(input_dir, name))]
    os.makedirs(output_dir, exist_ok=True)
    for name in names:
        with open(os.path.join(input_dir, name), "rb") as f:
            numbers = list(map(int, f.read().split()))
        answers = []
        for i in range(0, len(numbers), 16):
            answers.append(str(solve(numbers[i:i + 16], tables)))
        out_name = name.rsplit(".", 1)[0] + ".out"
        with open(os.path.join(output_dir, out_name), "w") as f:
            f.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
