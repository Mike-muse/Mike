import os
import sys
sys.setrecursionlimit(10000)

def min_cover_sparse(adj, n):
    # Exact minimum vertex cover by branch-and-bound on bitmasks.
    # Reductions: isolated vertices drop out; a leaf's neighbour is in some
    # minimum cover. Branch on a max-degree vertex v: v in, or all of v's
    # neighbours in. Lower bound: greedy maximal matching. Memoised on the
    # alive mask (the induced subgraph is determined by it).
    memo = {}

    def greedy_ub(mask):
        # greedy max-degree cover size on induced subgraph
        cnt = 0
        m = mask
        while m:
            best_v = -1
            best_d = 0
            mm = m
            while mm:
                lsb = mm & -mm
                v = lsb.bit_length() - 1
                d = (adj[v] & m).bit_count()
                if d > best_d:
                    best_d = d
                    best_v = v
                mm ^= lsb
            if best_d == 0:
                break
            cnt += 1
            m &= ~(1 << best_v)
        return cnt

    def matching_lb(mask):
        used = 0
        cnt = 0
        m = mask
        while m:
            lsb = m & -m
            v = lsb.bit_length() - 1
            if (used >> v) & 1:
                m ^= lsb
                continue
            nb = adj[v] & m & ~used
            if nb:
                u = (nb & -nb).bit_length() - 1
                used |= (1 << v) | (1 << u)
                cnt += 1
            m ^= lsb
        return cnt

    def solve(mask):
        # returns exact min cover size of induced subgraph on mask
        got = memo.get(mask)
        if got is not None:
            return got
        # reductions
        added = 0
        m = mask
        while True:
            # drop isolated, apply leaf rule
            changed = False
            mm = m
            while mm:
                lsb = mm & -mm
                v = lsb.bit_length() - 1
                nb = adj[v] & m
                if nb == 0:
                    m ^= lsb
                    changed = True
                elif nb & (nb - 1) == 0:
                    # leaf v, neighbour u in cover
                    u = nb.bit_length() - 1
                    m &= ~(1 << u)
                    added += 1
                    changed = True
                    break
                mm ^= lsb
            if not changed:
                break
        if m == 0:
            memo[mask] = added
            return added
        if m != mask:
            r = added + solve(m)
            memo[mask] = r
            return r
        # split into connected components
        first = (m & -m).bit_length() - 1
        comp = 1 << first
        frontier = comp
        while frontier:
            nxt = 0
            f = frontier
            while f:
                lsb = f & -f
                nxt |= adj[lsb.bit_length() - 1]
                f ^= lsb
            frontier = nxt & m & ~comp
            comp |= frontier
        if comp != m:
            r = solve(comp) + solve(m & ~comp)
            memo[mask] = r
            return r
        ub = greedy_ub(m)
        lb = matching_lb(m)
        if lb >= ub:
            memo[mask] = ub
            return ub
        # pick max-degree vertex
        best_v = -1
        best_d = -1
        best_nb = 0
        mm = m
        while mm:
            lsb = mm & -mm
            v = lsb.bit_length() - 1
            nb = adj[v] & m
            d = nb.bit_count()
            if d > best_d:
                best_d = d
                best_v = v
                best_nb = nb
            mm ^= lsb
        # branch 1: v in cover
        r1 = 1 + solve(m & ~(1 << best_v))
        if r1 <= lb:
            memo[mask] = r1
            return r1
        # branch 2: all neighbours in cover (only if it can beat r1)
        if best_d < r1:
            r2 = best_d + solve(m & ~(best_nb | (1 << best_v)))
            if r2 < r1:
                r1 = r2
        memo[mask] = r1
        return r1

    return solve((1 << n) - 1)


def max_clique_size(adj, n):
    # Tomita MCQ branch-and-bound with greedy colouring bound.
    # adj: complement-graph adjacency bitmasks (no self loops).
    best = [0]

    def colour_sort(P):
        # P is a bitmask; returns (order, colours), colours non-decreasing
        order = []
        colours = []
        colour = 0
        rest = P
        while rest:
            colour += 1
            avail = rest
            while avail:
                lsb = avail & -avail
                v = lsb.bit_length() - 1
                order.append(v)
                colours.append(colour)
                rest ^= lsb
                avail &= ~adj[v]
                avail &= rest
        return order, colours

    def expand(depth, P):
        order, colours = colour_sort(P)
        for i in range(len(order) - 1, -1, -1):
            if depth + colours[i] <= best[0]:
                return
            v = order[i]
            # candidates before i that are adjacent to v
            prefix = 0
            for u in order[:i]:
                prefix |= 1 << u
            newP = prefix & adj[v]
            if newP:
                expand(depth + 1, newP)
            elif depth + 1 > best[0]:
                best[0] = depth + 1

    # initial lower bound: greedy clique from several starts
    verts = list(range(n))
    verts.sort(key=lambda v: -adj[v].bit_count())
    for s in verts[:8]:
        cand = adj[s]
        size = 1
        while cand:
            # pick max degree within cand
            bv = -1
            bd = -1
            c = cand
            while c:
                lsb = c & -c
                v = lsb.bit_length() - 1
                d = (adj[v] & cand).bit_count()
                if d > bd:
                    bd = d
                    bv = v
                c ^= lsb
            size += 1
            cand &= adj[bv]
        if size > best[0]:
            best[0] = size
    expand(0, (1 << n) - 1)
    return best[0]


def solve_one(n, adj):
    if n == 0:
        return 0
    edges = sum(a.bit_count() for a in adj) // 2
    if edges == 0:
        return 0
    density = edges / (n * (n - 1) / 2) if n > 1 else 0
    if density > 0.08:
        full = (1 << n) - 1
        comp = [full & ~adj[v] & ~(1 << v) for v in range(n)]
        alpha = max_clique_size(comp, n)
        return n - alpha
    return min_cover_sparse(adj, n)


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    if os.path.isdir(in_dir):
        names = os.listdir(in_dir)
        inp = os.path.join(in_dir, names[0])
        out = os.path.join(out_dir, names[0].rsplit('.', 1)[0] + '.out')
    else:
        inp = sys.argv[1]
        out = sys.argv[2]
    with open(inp, 'rb') as f:
        data = f.read().split()
    it = iter(data)
    t = int(next(it))
    answers = []
    for _ in range(t):
        n = int(next(it))
        m = int(next(it))
        adj = [0] * n
        for _ in range(m):
            u = int(next(it))
            v = int(next(it))
            adj[u] |= 1 << v
            adj[v] |= 1 << u
        answers.append(str(solve_one(n, adj)))
    with open(out, 'w') as f:
        f.write('\n'.join(answers) + '\n')


if __name__ == '__main__':
    main()
