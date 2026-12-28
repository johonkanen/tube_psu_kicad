// Grid router for the low-voltage nets of the PFC plug-in board: A* per net, negotiated congestion between nets (PathFinder).
//   maze PROBLEM RESULT      (both written / read by route_logic.py)
// Shapes carry the spacing each layer needs against a signal net, so the 2.5 mm / 1.0 mm / 0.5 mm rules hold by construction.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <queue>
#include <vector>
using namespace std;
const double G = 0.05, CL = 0.132, VR = 0.2, VH = 0.1, EPS = 0.004;
const int NX = 1101, NY = 921, NL = 6, NP = NX * NY;
struct Shape { int net, kind, layers; double need[NL]; vector<pair<double, double>> p; double x0, y0, x1, y1; };  // kind 0 copper, 1 plane, 2 soft plane, 3 keep-out, 4 edge
struct Net { int id, w; double lc[NL]; vector<int> term; };                                                          // w: index of the width
struct Hole { int net; double x, y, r; };
vector<Shape> S; vector<Net> N; vector<Hole> H; vector<double> WID; double VIA; int iters;
static double segd(double x, double y, pair<double, double> a, pair<double, double> b) {
    double dx = b.first - a.first, dy = b.second - a.second, l = dx * dx + dy * dy, t = l ? ((x - a.first) * dx + (y - a.second) * dy) / l : 0;
    t = max(0., min(1., t));
    return hypot(x - a.first - t * dx, y - a.second - t * dy);
}
static bool inside(const Shape &s, double x, double y) {
    bool in = false; size_t n = s.p.size();
    if (n < 3) return false;
    for (size_t i = 0, j = n - 1; i < n; j = i++)
        if ((s.p[i].second > y) != (s.p[j].second > y) && x < (s.p[j].first - s.p[i].first) * (y - s.p[i].second) / (s.p[j].second - s.p[i].second) + s.p[i].first) in = !in;
    return in;
}
static double edged(const Shape &s, double x, double y) {
    double d = 1e9; size_t n = s.p.size();
    if (n == 2) return segd(x, y, s.p[0], s.p[1]);
    for (size_t i = 0, j = n - 1; i < n; j = i++) d = min(d, segd(x, y, s.p[j], s.p[i]));
    return d;
}
template <class F> void cells(const Shape &s, double r, F f) {                                         // cells closer than r to the shape
    int i0 = max(0, (int)floor((s.x0 - r) / G)), i1 = min(NX - 1, (int)ceil((s.x1 + r) / G)), j0 = max(0, (int)floor((s.y0 - r) / G)), j1 = min(NY - 1, (int)ceil((s.y1 + r) / G));
    for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { double x = i * G, y = j * G; if (inside(s, x, y) || edged(s, x, y) < r) f(j * NX + i); }
}
vector<vector<short>> own;                                                                            // [width][layer * NP + cell], 0 free, id, -1 several
vector<short> ownV; vector<float> soft;
static void claim(short &o, int id) { o = o == 0 || o == id ? id : -1; }
struct Use { vector<vector<unsigned char>> t; vector<unsigned char> v; } U;
vector<vector<float>> hist; vector<float> histV;
struct Route { vector<vector<int>> t; vector<int> v; vector<vector<int>> paths; };
vector<Route> R;
static vector<pair<int, int>> disc(double r) { vector<pair<int, int>> o; int k = (int)ceil(r / G); for (int j = -k; j <= k; j++) for (int i = -k; i <= k; i++) if (hypot(i, j) * G < r - 1e-9) o.push_back({i, j}); return o; }
int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "r"); int nw, ns, nn, nh; if (!f || fscanf(f, "%d", &nw) != 1) return 2;
    WID.resize(nw); for (auto &w : WID) if (fscanf(f, "%lf", &w) != 1) return 2;
    if (fscanf(f, "%lf %d %d", &VIA, &iters, &ns) != 3) return 2;
    S.resize(ns);
    for (auto &s : S) {
        int n; if (fscanf(f, "%d %d %d", &s.net, &s.kind, &s.layers) != 3) return 2;
        for (double &d : s.need) if (fscanf(f, "%lf", &d) != 1) return 2;
        if (fscanf(f, "%d", &n) != 1) return 2;
        s.p.resize(n); s.x0 = s.y0 = 1e9; s.x1 = s.y1 = -1e9;
        for (auto &q : s.p) { if (fscanf(f, "%lf %lf", &q.first, &q.second) != 2) return 2; s.x0 = min(s.x0, q.first); s.x1 = max(s.x1, q.first); s.y0 = min(s.y0, q.second); s.y1 = max(s.y1, q.second); }
    }
    if (fscanf(f, "%d", &nh) != 1) return 2;
    H.resize(nh); for (auto &h : H) if (fscanf(f, "%d %lf %lf %lf", &h.net, &h.x, &h.y, &h.r) != 4) return 2;
    if (fscanf(f, "%d", &nn) != 1) return 2;
    N.resize(nn);
    for (auto &n : N) { int k; if (fscanf(f, "%d %d", &n.id, &n.w) != 2) return 2; for (double &c : n.lc) if (fscanf(f, "%lf", &c) != 1) return 2; if (fscanf(f, "%d", &k) != 1) return 2; n.term.resize(k); for (int &t : n.term) if (fscanf(f, "%d", &t) != 1) return 2; }
    fclose(f);
    own.assign(nw, vector<short>(NL * NP, 0)); ownV.assign(NP, 0); soft.assign(NL * NP, 1);
#pragma omp parallel for
    for (int w = 0; w < nw; w++) for (auto &s : S) for (int l = 0; l < NL; l++) if (s.layers >> l & 1) {
        if (s.kind == 2) { if (w == 0) cells(s, 0, [&](int c) { soft[l * NP + c] = 2.5; }); continue; }
        cells(s, s.need[l] + WID[w] / 2 + EPS, [&](int c) { claim(own[w][l * NP + c], s.net); });
    }
    for (auto &s : S) if (s.kind == 0 || s.kind >= 3) { double d = 0; for (int l = 0; l < NL; l++) if (s.layers >> l & 1) d = max(d, s.need[l]); cells(s, d + VR + EPS, [&](int c) { claim(ownV[c], s.net); }); }
    for (auto &h : H) for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) if (hypot(i * G - h.x, j * G - h.y) < h.r + VH + 0.2 + EPS) ownV[j * NX + i] = -1;
    U.t.assign(nw, vector<unsigned char>(NL * NP, 0)); U.v.assign(NP, 0); hist.assign(nw, vector<float>(NL * NP, 0)); histV.assign(NP, 0); R.resize(nn);
    vector<vector<vector<pair<int, int>>>> dt(nw); vector<vector<pair<int, int>>> dv(nw), dvt(nw);
    for (int a = 0; a < nw; a++) { for (int k = 0; k < nw; k++) dt[a].push_back(disc(WID[a] / 2 + WID[k] / 2 + CL)); dv[a] = disc(WID[a] / 2 + VR + CL); }
    auto dvv = disc(2 * VR + CL);
    // connected groups of the terminals: shapes of the net that touch
    auto touch = [&](const Shape &a, const Shape &b) {
        if (!(a.layers & b.layers) || a.x0 > b.x1 || b.x0 > a.x1 || a.y0 > b.y1 || b.y0 > a.y1) return false;
        for (auto &q : a.p) if (inside(b, q.first, q.second) || edged(b, q.first, q.second) < 1e-3) return true;
        for (auto &q : b.p) if (inside(a, q.first, q.second) || edged(a, q.first, q.second) < 1e-3) return true;
        double cx = (a.x0 + a.x1) / 2, cy = (a.y0 + a.y1) / 2, dx = (b.x0 + b.x1) / 2, dy = (b.y0 + b.y1) / 2;
        return inside(b, cx, cy) || inside(a, dx, dy);
    };
    vector<vector<vector<int>>> grp(nn);                                                               // [net][group] -> nodes
    for (int n = 0; n < nn; n++) {
        auto &t = N[n].term; vector<int> p(t.size()); for (size_t i = 0; i < p.size(); i++) p[i] = i;
        auto root = [&](int i) { while (p[i] != i) i = p[i]; return i; };
        for (size_t i = 0; i < t.size(); i++) for (size_t j = 0; j < i; j++) if (touch(S[t[i]], S[t[j]])) p[root(i)] = root(j);
        vector<vector<int>> g(t.size());
        for (size_t i = 0; i < t.size(); i++) {
            const Shape &s = S[t[i]]; double in = s.kind ? 0.35 : 0.06; auto &o = g[root(i)]; size_t before = o.size();
            for (int l = 0; l < NL; l++) if (s.layers >> l & 1) for (int j = max(0., s.y0 / G); j <= min(NY - 1., s.y1 / G); j++) for (int k = max(0., s.x0 / G); k <= min(NX - 1., s.x1 / G); k++)
                if (inside(s, k * G, j * G) && edged(s, k * G, j * G) > in) o.push_back(l * NP + j * NX + k);
            if (o.size() == before && !s.kind) { int c = (int)round((s.y0 + s.y1) / 2 / G) * NX + (int)round((s.x0 + s.x1) / 2 / G); for (int l = 0; l < NL; l++) if (s.layers >> l & 1) o.push_back(l * NP + c); }
        }
        for (auto &o : g) if (!o.empty()) grp[n].push_back(o);
    }
    vector<float> cost(NL * NP, 1e18f); vector<int> from(NL * NP, -1), touched; vector<char> goal(NL * NP, 0);
    const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1}, DY[8] = {0, 1, 1, 1, 0, -1, -1, -1};
    vector<vector<char>> dead(nn); vector<char> ban(NP, 0); auto near = disc(2 * VH + 0.2 + EPS);
    auto stamp = [&](int n, int sg) { for (int k = 0; k < nw; k++) for (int c : R[n].t[k]) U.t[k][c] += sg; for (int c : R[n].v) U.v[c] += sg; };
    auto route = [&](int n, double pres) {
        int w = N[n].w, id = N[n].id; auto &r = R[n]; r = Route(); r.t.resize(nw); auto g = grp[n]; int failed = 0;
        const auto &O = own[w]; const auto &UT = U.t[w]; const auto &HT = hist[w];
        // a net with a plane starts from each pad; otherwise the tree grows from the first group
        vector<int> nogo; size_t big = 0;                                                              // own vias keep the drill distance too
 for (size_t i = 1; i < g.size(); i++) if (g[i].size() > g[big].size()) big = i;
        vector<int> idx(g.size()); for (size_t i = 0; i < g.size(); i++) idx[i] = i;
        if (g.size() > 1) swap(g[0], g[big]), swap(idx[0], idx[big]);
        vector<int> tree = g.empty() ? vector<int>() : g[0]; vector<char> done(g.size(), 0); if (!done.empty()) done[0] = 1;
        int tx0 = NX, tx1 = 0, ty0 = NY, ty1 = 0;
        auto grow = [&](const vector<int> &o) { for (int c : o) { goal[c] = 1; int q = c % NP, x = q % NX, y = q / NX; tx0 = min(tx0, x); tx1 = max(tx1, x); ty0 = min(ty0, y); ty1 = max(ty1, y); } };
        grow(tree);
        for (size_t left = g.size(); left > 1; left--) {
            // take the open group nearest to the tree (first: by distance between bounding boxes), search from it to the tree
            size_t best = 0; double bd = 1e18;
            for (size_t i = 1; i < g.size(); i++) if (!done[i]) { double m = 1e18; int q = g[i][0] % NP, x = q % NX, y = q / NX; if (tree.size() < 4000) { for (int c : tree) { int z = c % NP; m = min(m, hypot(z % NX - x, z / NX - y)); } } else m = i; if (m < bd) bd = m, best = i; }
            done[best] = 1;
            if (!dead[n].empty() && dead[n][idx[best]]) { failed++; continue; }                          // blocked by fixed copper: that does not change
            auto h = [&](int c) { int q = c % NP, x = q % NX, y = q / NX; double dx = max({tx0 - x, x - tx1, 0}), dy = max({ty0 - y, y - ty1, 0}); return 1.3 * (max(dx, dy) + 0.414 * min(dx, dy)) * G; };
            priority_queue<pair<float, int>, vector<pair<float, int>>, greater<>> Q;
            for (int c : g[best]) { cost[c] = 0; from[c] = -1; touched.push_back(c); Q.push({(float)h(c), c}); }
            int end = -1;
            while (!Q.empty()) {
                auto [fc, c] = Q.top(); Q.pop(); if (fc > cost[c] + h(c) + 1e-4) continue;
                if (goal[c]) { end = c; break; }
                int l = c / NP, q = c % NP, x = q % NX, y = q / NX, pd = -1;
                if (from[c] >= 0 && from[c] / NP == l) { int z = from[c] % NP; for (int d = 0; d < 8; d++) if (DX[d] == x - z % NX && DY[d] == y - z / NX) pd = d; }
                for (int d = 0; d < 8; d++) {
                    int a = x + DX[d], b = y + DY[d]; if (a < 0 || b < 0 || a >= NX || b >= NY) continue;
                    int m = l * NP + b * NX + a; short o = O[m]; if (o && o != id && !goal[m]) continue;
                    int turn = pd < 0 ? 0 : min((d - pd + 8) % 8, (pd - d + 8) % 8); if (turn > 2) continue;
                    double k = (d & 1 ? 1.4142 : 1) * G * N[n].lc[l] * soft[m] * (1 + HT[m]) * (1 + pres * UT[m]) + turn * 0.04;
                    if (cost[c] + k < cost[m] - 1e-6) { cost[m] = cost[c] + k; from[m] = c; touched.push_back(m); Q.push({(float)(cost[m] + h(m)), m}); }
                }
                if ((!ownV[q] || ownV[q] == id) && !ban[q]) for (int z = 0; z < NL; z++) if (z != l) {
                    int m = z * NP + q; if (O[m] && O[m] != id && !goal[m]) continue;
                    double k = VIA * (1 + histV[q]) * (1 + pres * U.v[q]); if (cost[c] + k < cost[m] - 1e-6) { cost[m] = cost[c] + k; from[m] = c; touched.push_back(m); Q.push({(float)(cost[m] + h(m)), m}); }
                }
            }
            if (end < 0) { failed++; if (dead[n].size() < grp[n].size()) dead[n].resize(grp[n].size(), 0); dead[n][idx[best]] = 1; int c = g[best][0]; if (getenv("MAZE_LOG")) fprintf(stderr, "blocked: net %d at %.2f %.2f layer %d\n", id, c % NP % NX * G, c % NP / NX * G, c / NP); }
            else {
                vector<int> p; for (int c = end; c >= 0; c = from[c]) p.push_back(c);
                for (size_t i = 1; i < p.size(); i++) if (p[i] / NP != p[i - 1] / NP) { int q = p[i] % NP; for (auto [a, b] : near) if (a || b) { int z = q + b * NX + a; if (z >= 0 && z < NP) ban[z] = 1, nogo.push_back(z); } } r.paths.push_back(p); for (auto *o : {&p, &g[best]}) { grow(*o); tree.insert(tree.end(), o->begin(), o->end()); } }
            for (int c : touched) cost[c] = 1e18f, from[c] = -1; touched.clear();
        }
        for (int c : tree) goal[c] = 0;
        for (int c : nogo) ban[c] = 0;
        for (auto &p : r.paths) for (size_t i = 0; i < p.size(); i++) {
            int l = p[i] / NP, q = p[i] % NP, x = q % NX, y = q / NX;
            auto put = [&](vector<int> &o, const vector<pair<int, int>> &D, int base) { for (auto [a, b] : D) if (x + a >= 0 && x + a < NX && y + b >= 0 && y + b < NY) o.push_back(base + (y + b) * NX + x + a); };
            for (int k = 0; k < nw; k++) put(r.t[k], dt[w][k], l * NP);
            put(r.v, dv[w], 0);
            if (i && p[i - 1] / NP != l) { for (int k = 0; k < nw; k++) for (int z = 0; z < NL; z++) put(r.t[k], dv[k], z * NP); put(r.v, dvv, 0); }
        }
        for (auto &o : r.t) { sort(o.begin(), o.end()); o.erase(unique(o.begin(), o.end()), o.end()); }
        sort(r.v.begin(), r.v.end()); r.v.erase(unique(r.v.begin(), r.v.end()), r.v.end());
        return failed;
    };
    // variant 0 as given, others with another net order and pressure; the same variant always gives the same result
    int seed = argc > 3 ? atoi(argv[3]) : 0; double growth = 1.25 + 0.05 * (seed % 3), learn = 0.5 + 0.4 * (seed / 3 % 3); vector<int> order(nn);
    unsigned rnd = 1000 + seed; for (int i = 0; i < nn; i++) order[i] = i;
    if (seed) for (int i = nn - 1; i > 0; i--) { rnd = rnd * 1103515245u + 12345u; swap(order[i], order[(rnd >> 16) % (i + 1)]); }
    auto t0 = chrono::steady_clock::now(); int best = 1 << 30; vector<Route> keep; vector<int> fails(nn, 0), bad;
    int now = 0;
    auto conflicts = [&](int n, bool mark) {                                                          // cells of net n that lie in another net's clearance
        int k = 0, w = N[n].w;
        for (auto &p : R[n].paths) for (size_t i = 0; i < p.size(); i++) {
            if (U.t[w][p[i]] > 1) { k++; if (mark) hist[w][p[i]] += learn * (1 + now * now / 100.); }
            if (i && p[i - 1] / NP != p[i] / NP && U.v[p[i] % NP] > 1) { k++; if (mark) histV[p[i] % NP] += learn * (1 + now * now / 100.); }
        }
        return k;
    };
    for (int it = 0; it < iters; it++) {
        now = it; double pres = min(0.3 * pow(growth, it), 1000.); int fail = 0, conf = 0;
        for (int n : order) { if (it > 3 && it % 8 && !fails[n] && !conflicts(n, false)) continue; if (it) stamp(n, -1); fails[n] = route(n, pres); stamp(n, 1); }
        bad.clear();
        for (int n = 0; n < nn; n++) { int c = conflicts(n, true); fail += fails[n]; conf += c; if (c || fails[n]) bad.push_back(N[n].id); }
        if (getenv("MAZE_LOG")) { fprintf(stderr, "%d: %.1f s, %d open, %d conflicts:", it, chrono::duration<double>(chrono::steady_clock::now() - t0).count(), fail, conf); if (bad.size() < 25) for (int b : bad) fprintf(stderr, " %d", b); fprintf(stderr, "\n"); }
        if (fail * 100000 + conf < best) best = fail * 100000 + conf, keep = R;
        if (!conf && it > 1) break;
    }
    R = keep; f = fopen(argv[2], "w");
    double len = 0; int nv = 0; for (auto &r : R) for (auto &p : r.paths) for (size_t i = 1; i < p.size(); i++) { if (p[i] / NP != p[i - 1] / NP) nv++; else len += G * hypot(p[i] % NX - p[i - 1] % NX, p[i] % NP / NX - p[i - 1] % NP / NX); }
    printf("%d open, %d conflicting cells, %.0f mm, %d vias", best / 100000, best % 100000, len, nv);
    if (best) { printf("; nets"); for (int b : bad) printf(" #%d", b); }
    printf("\n");
    for (int n = 0; n < nn; n++) for (auto &p : R[n].paths) { fprintf(f, "%d %g %zu", N[n].id, WID[N[n].w], p.size()); for (int c : p) fprintf(f, " %d %d %d", c / NP, c % NP % NX, c % NP / NX); fprintf(f, "\n"); }
    fclose(f);
}
