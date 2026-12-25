"""The ways of an assassin over walls, rebuilt from two functions of the base game (Ghidra export):
    updatePathLinkageLayerBasedOnBuildingsUnk @ 004999c0 lines 32-222  (onto which neighbour tile one can walk)
    pathFindingWithBuildingsIncluded @ 00498400 lines 88-184           (an assassin's search: those steps and climbing)
Written by the checker of 25.12.2026, used by test_army_rules.py: the entry on low walls was wrong twice before it was run through this."""
from collections import deque

WALL, MERLON, KEEPBIT, TOWERCORNER, MOAT, STAIR = 0x100, 0x400000, 0x10000000, 0x400, 0x40000000, 0x800
DIRS = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]   # 0..7, even = straight


class Map:
    def __init__(self, w=60, h=40):
        self.w, self.h = w, h
        self.logic = {(x, y): 0 for x in range(w) for y in range(h)}
        self.height = {k: 8 for k in self.logic}
        self.bld = {k: 0 for k in self.logic}
        self.damage = {k: 0 for k in self.logic}
        self.bheight = {}

    def wall(self, tiles, add, extra=0):
        for t in tiles:
            self.logic[t] = WALL | extra
            self.height[t] = 8 + add

    def crenel(self, tiles):
        for (x, y) in tiles:
            self.logic[(x, y)] = WALL | 0x200 | (MERLON if (x & 1) != (y & 1) else 0)
            self.height[(x, y)] = 8 + 0x62

    def tower(self, x0, y0, size, bid, bheight):
        """placeTower @ 00507130: four corner tiles 0x400, the rest 0x10000000; ground height stays."""
        self.bheight[bid] = bheight
        for x in range(x0, x0 + size):
            for y in range(y0, y0 + size):
                corner = x in (x0, x0 + size - 1) and y in (y0, y0 + size - 1)
                self.logic[(x, y)] = TOWERCORNER if corner else KEEPBIT
                self.bld[(x, y)] = bid

    def gatehouse(self, x0, y0, size, bid):
        """placeGatehouseSmall @ 00507420: every tile 0x100, height + 0x5a."""
        self.bheight[bid] = 0x80
        for x in range(x0, x0 + size):
            for y in range(y0, y0 + size):
                self.logic[(x, y)] = WALL
                self.height[(x, y)] = 8 + 0x5a
                self.bld[(x, y)] = bid

    def links(self, t):
        """lines 32-222 of 004999c0"""
        u8 = self.logic[t]
        h = self.height[t] + (self.bheight[self.bld[t]] if u8 & KEEPBIT else 0)
        hi, lo = h + 0x10, h - 0x10
        b3 = b4 = b5 = b6 = False
        i13 = 0
        if not u8 & 0x800000:
            if not u8 & KEEPBIT:
                done = False
                if not u8 & 2 and not u8 & 0x200000:
                    if u8 & STAIR:
                        b5 = done = True
                    elif u8 & MERLON:
                        return 0
                    elif u8 & WALL:
                        b4 = done = True
                        if self.bld[t]:
                            i13 = 2
                    elif u8 & 0x4a5014b1:
                        return 0
                if not done:
                    b6 = True
            else:
                b3, i13 = True, 1
        res = b10 = 0
        l20 = []
        for i, (dx, dy) in enumerate(DIRS):
            n = (t[0] + dx, t[1] + dy)
            if n not in self.logic:
                l20.append(0)
                continue
            u = self.logic[n]
            l20.append(u)
            go = False
            if u & 0x200000:
                go = True
            elif u & STAIR:
                go = not (i13 == 1 or self.damage[n] > 0x14)
            elif u & 2:
                if not b3:
                    go = not (u & 0x400 and self.bld[n] != 0)
            elif u & 0x400:
                b10 |= 1 << i          # field17 is not read here; it never sets a link
            elif u & KEEPBIT:
                b10 |= 1 << i
                go = True
            elif u & MERLON:
                b10 |= 1 << i
            elif u & WALL:
                b10 |= 1 << i
                go = True
            elif u & 0x30:
                b10 |= 1 << i
            else:
                go = (u & 0x4a5014b1) == 0
            if not go:
                continue
            if not u & KEEPBIT:
                if not u & WALL or i13 == 0:
                    if (b4 or b5) and u & WALL and self.bld[n] != 0:
                        ok = self.damage[t] <= 0x14
                    else:
                        ok = lo <= self.height[n] <= hi
                else:
                    ok = self.damage[n] <= 0x14
            elif not b3:
                ok = b4 and self.damage[t] <= 0x14
            else:
                ok = True
            if ok:
                res |= 1 << i
        if b6:
            if not res & 1 and b10 & 1:
                if not res & 4 and b10 & 4:
                    res &= 0xfd
                if not res & 0x40 and b10 & 0x40:
                    res &= 0x7f
            if not res & 0x10 and b10 & 0x10:
                if not res & 4 and b10 & 4:
                    res &= 0xf7
                if not res & 0x40 and b10 & 0x40:
                    res &= 0xdf
        else:
            for d, a, b in ((1, 0, 2), (7, 0, 6), (3, 4, 2), (5, 4, 6)):
                if l20[a] & 0x10000100 and l20[b] & 0x10000100 and not l20[d] & 0x10000100 \
                        and not l20[d] & 2 and not l20[a] & STAIR and not l20[b] & STAIR:
                    res &= ~(1 << d)
        return res

    def way(self, start, goal, climb=True):
        """breadth search as in 00498400 lines 88-184; returns the path"""
        link = {}
        prev = {start: None}
        q = deque([start])
        while q:
            t = q.popleft()
            if t == goal:
                path = []
                while t:
                    path.append(t)
                    t = prev[t]
                return path[::-1]
            if t not in link:
                link[t] = self.links(t)
            for i, (dx, dy) in enumerate(DIRS):
                n = (t[0] + dx, t[1] + dy)
                if n not in self.logic or n in prev:
                    continue
                ok = bool(link[t] >> i & 1)
                if not ok and climb and i % 2 == 0:
                    a, b = self.logic[t], self.logic[n]
                    ok = (b & 0x4a5014b1) == 0 and self.bld[t] == 0 and self.bld[n] == 0 \
                        and bool(a & WALL) != bool(b & WALL)
                if ok:
                    prev[n] = t
                    q.append(n)
        return None


def ring(m, x0, y0, x1, y1):
    return [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
            if x in (x0, x1) or y in (y0, y1)]


def castle(low=True, gap=None):
    """A stone wall in a square and, if asked for, a closed low wall on the tiles right outside it."""
    m = Map()
    m.wall(ring(m, 20, 10, 40, 30), 0x5A)
    if low:
        m.wall([t for t in ring(m, 19, 9, 41, 31) if t != gap], 0x3C)
    return m


def gets_in(m, climb=True):
    return m.way((2, 2), (30, 20), climb) is not None
