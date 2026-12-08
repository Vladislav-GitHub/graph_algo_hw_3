from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from typing import Iterable


@dataclass
class Result:
    flow: int
    pushes: int
    relabels: int
    global_relabels: int
    gaps: int
    elapsed_ms: float


class PushRelabel:
    def __init__(self, n: int, edges: Iterable[tuple[int, int, int]], s: int, t: int,
                 highest_label: bool = False, global_relabel: bool = False,
                 gap_relabel: bool = False, global_freq: float = 1.0):
        self.n, self.s, self.t = n, s, t
        self.highest_label = highest_label
        self.use_global = global_relabel
        self.use_gap = gap_relabel
        self.global_freq = global_freq
        self.g = [[] for _ in range(n)]
        
        for u, v, c in edges:
            a = [v, c, len(self.g[v])]
            b = [u, 0, len(self.g[u])]
            self.g[u].append(a)
            self.g[v].append(b)

        self.h = [0] * n
        self.excess = [0] * n
        self.cur = [0] * n
        self.height_count = [0] * (2 * n + 3)
        self.height_vertices = [set() for _ in range(2 * n + 3)] if gap_relabel else None
        self.pushes = 0
        self.relabels = 0
        self.global_relabels = 0
        self.gaps = 0
        self.work = 0
        self.work_limit = max(1, int(self.global_freq * (sum(map(len, self.g)) + n)))

    def _global_relabel(self):
        n, t, g = self.n, self.t, self.g
        h = [n + 1] * n
        h[t] = 0
        q = deque([t])
        
        while q:
            v = q.popleft()
            hv = h[v] + 1
            
            for e in g[v]:
                u, rev = e[0], e[2]
                
                if h[u] == n + 1 and g[u][rev][1] > 0:
                    h[u] = hv
                    q.append(u)
                    
        h[self.s] = n
        self.h = h
        self.cur = [0] * n
        self.height_count = [0] * (2 * n + 3)
        self.height_vertices = [set() for _ in range(2 * n + 3)] if self.use_gap else None
        
        for v, hv in enumerate(h):
            self.height_count[hv] += 1
            
            if self.use_gap:
                self.height_vertices[hv].add(v)
        self.work = 0
        self.global_relabels += 1

    def _rebuild_active(self):
        if self.highest_label:
            self.buckets = [[] for _ in range(self.n + 1)]
            self.max_height = -1
            
            for v in range(self.n):
                if v != self.s and v != self.t and self.excess[v] > 0 and self.h[v] < self.n:
                    hv = self.h[v]
                    self.buckets[hv].append(v)
                    
                    if hv > self.max_height:
                        self.max_height = hv
        else:
            self.queue = deque(v for v in range(self.n)
                               if v != self.s and v != self.t
                               and self.excess[v] > 0 and self.h[v] < self.n)

    def _pop_active(self):
        if self.highest_label:
            while self.max_height >= 0:
                while self.buckets[self.max_height]:
                    v = self.buckets[self.max_height].pop()
                    
                    if self.excess[v] > 0 and self.h[v] == self.max_height and self.h[v] < self.n:    
                        return v
                self.max_height -= 1
                
            return None
        
        while self.queue:
            v = self.queue.popleft()
            
            if self.excess[v] > 0 and self.h[v] < self.n:
                return v
            
        return None

    def _activate(self, v):
        if v == self.s or v == self.t or self.excess[v] <= 0 or self.h[v] >= self.n:
            return
        
        if self.highest_label:
            hv = self.h[v]
            self.buckets[hv].append(v)
            
            if hv > self.max_height:
                self.max_height = hv
        else:
            self.queue.append(v)

    def _relabel(self, u):
        old = self.h[u]
        best = 2 * self.n
        
        for e in self.g[u]:
            self.work += 1
            
            if e[1] > 0 and self.h[e[0]] < best:
                best = self.h[e[0]]
                
        if best == 2 * self.n:
            self.h[u] = 2 * self.n
        else:
            self.h[u] = best + 1
        
        self.cur[u] = 0
        self.height_count[old] -= 1
        self.height_count[self.h[u]] += 1
        
        if self.use_gap:
            self.height_vertices[old].discard(u)
            self.height_vertices[self.h[u]].add(u)
        self.relabels += 1

        if self.use_gap and old < self.n and self.height_count[old] == 0:
            changed = False
            
            for level in range(old + 1, self.n):
                vertices = self.height_vertices[level]
                
                if not vertices:
                    continue
                
                for v in list(vertices):
                    if v != self.s and v != self.t:
                        self.height_count[level] -= 1
                        self.height_count[self.n + 1] += 1
                        self.h[v] = self.n + 1
                        self.cur[v] = 0
                        self.height_vertices[self.n + 1].add(v)
                        changed = True
                vertices.difference_update(v for v in list(vertices) if self.h[v] == self.n + 1)
                
            if changed:
                self.gaps += 1

    def solve(self) -> Result:
        started = time.perf_counter()
        n, s, t, g = self.n, self.s, self.t, self.g
        self.h[s] = n
        self.height_count = [0] * (2 * n + 3)
        self.height_vertices = [set() for _ in range(2 * n + 3)] if self.use_gap else None
        self.height_count[0] = n - 1
        self.height_count[n] = 1
        
        if self.use_gap:
            self.height_vertices[0].update(v for v in range(n) if v != s)
            self.height_vertices[n].add(s)
            
        for e in g[s]:
            v, cap, rev = e
            
            if cap <= 0:
                continue
            
            e[1] = 0
            g[v][rev][1] += cap
            self.excess[s] -= cap
            self.excess[v] += cap
            self.pushes += 1

        if self.use_global:
            self._global_relabel()
        self._rebuild_active()

        while True:
            u = self._pop_active()
            
            if u is None:
                break
            
            if self.excess[u] <= 0 or self.h[u] >= n:
                continue

            while self.excess[u] > 0 and self.h[u] < n:
                if self.cur[u] >= len(g[u]):
                    self._relabel(u)
                    continue

                e = g[u][self.cur[u]]
                v, cap, rev = e
                self.work += 1
                
                if cap > 0 and self.h[u] == self.h[v] + 1:
                    delta = min(self.excess[u], cap)
                    e[1] -= delta
                    g[v][rev][1] += delta
                    self.excess[u] -= delta
                    self.excess[v] += delta
                    self.pushes += 1
                    
                    if self.excess[v] == delta:
                        self._activate(v)
                else:
                    self.cur[u] += 1

            self._activate(u)

            if self.use_global and self.work >= self.work_limit:
                self._global_relabel()
                self._rebuild_active()

        elapsed = (time.perf_counter() - started) * 1000.0
        
        return Result(
            flow=self.excess[t], pushes=self.pushes, relabels=self.relabels,
            global_relabels=self.global_relabels, gaps=self.gaps,
            elapsed_ms=elapsed,
        )


def max_flow(n: int, edges: list[tuple[int, int, int]], s: int, t: int,
             highest_label: bool = False, global_relabel: bool = False,
             gap_relabel: bool = False, global_freq: float = 1.0) -> Result:
    started = time.perf_counter()
    solver = PushRelabel(n, edges, s, t, highest_label, global_relabel,
                         gap_relabel, global_freq)
    result = solver.solve()
    result.elapsed_ms = (time.perf_counter() - started) * 1000.0
    
    return result
