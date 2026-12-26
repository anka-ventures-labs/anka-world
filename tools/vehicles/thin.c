/* Thins a mesh one edge at a time, the one first whose loss shows least (Garland and Heckbert 1998). A corner is a point of six numbers, its place and its direction, so a flat panel
   stays flat and a round one round: what is lost is measured in both. Borders between finishes and open edges hold their line by walls that stand on them. */
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { double a[21], b[6], c; } Q;
typedef struct { float cost; int u, v, at; } E;
static int nv, nf; static int *f, *next_, *head, *stamp; static char *gone; static double *x, strict; static Q *q; static E *heap; static long many, room;
static const int I[6][6] = {{0,1,2,3,4,5},{1,6,7,8,9,10},{2,7,11,12,13,14},{3,8,12,15,16,17},{4,9,13,16,18,19},{5,10,14,17,19,20}};
static void add(Q *o, const Q *p) { for (int i = 0; i < 21; i++) o->a[i] += p->a[i]; for (int i = 0; i < 6; i++) o->b[i] += p->b[i]; o->c += p->c; }
static double loss(const Q *o, const double *p) {
  double s = o->c; for (int i = 0; i < 6; i++) { double r = 0; for (int j = 0; j < 6; j++) r += o->a[I[i][j]] * p[j]; s += p[i] * (r + 2 * o->b[i]); } return s > 0 ? s : 0; }
/* the best place and direction for one corner instead of two; drawn a little to the middle, for a flat panel has no best place */
static void best(const Q *o, const double *m, double *p) {
  double t = 0, M[6][7]; for (int i = 0; i < 6; i++) t += o->a[I[i][i]]; double e = t * 1e-4 + 1e-18;
  for (int i = 0; i < 6; i++) { for (int j = 0; j < 6; j++) M[i][j] = o->a[I[i][j]] + (i == j ? e : 0); M[i][6] = -o->b[i] + e * m[i]; }
  for (int i = 0; i < 6; i++) for (int k = i + 1; k < 6; k++) { double r = M[k][i] / M[i][i]; for (int j = i; j < 7; j++) M[k][j] -= r * M[i][j]; }
  for (int i = 5; i >= 0; i--) { double s = M[i][6]; for (int j = i + 1; j < 6; j++) s -= M[i][j] * p[j]; p[i] = s / M[i][i]; } }
static double place(int u, int v, double *p) {
  Q s = q[u]; add(&s, q + v); double m[6], d = 0, l = 0; for (int i = 0; i < 6; i++) m[i] = (x[u * 6 + i] + x[v * 6 + i]) / 2;
  for (int i = 0; i < 3; i++) l += (x[u * 6 + i] - x[v * 6 + i]) * (x[u * 6 + i] - x[v * 6 + i]);
  best(&s, m, p); for (int i = 0; i < 3; i++) d += (p[i] - m[i]) * (p[i] - m[i]);
  if (!(d < l * 1.5)) { double a = loss(&s, x + u * 6), b = loss(&s, x + v * 6), c = loss(&s, m); memcpy(p, a < b && a < c ? x + u * 6 : b < c ? x + v * 6 : m, 48); }
  return loss(&s, p) + l * 1e-9; }
static void push(E e) { if (many == room) { room = room * 2 + 1024; heap = realloc(heap, room * sizeof(E)); } long i = many++; while (i && heap[(i - 1) / 2].cost > e.cost) { heap[i] = heap[(i - 1) / 2]; i = (i - 1) / 2; } heap[i] = e; }
static E pop(void) { E o = heap[0], e = heap[--many]; long i = 0; for (;;) { long k = i * 2 + 1; if (k >= many) break; if (k + 1 < many && heap[k + 1].cost < heap[k].cost) k++; if (heap[k].cost >= e.cost) break; heap[i] = heap[k]; i = k; } heap[i] = e; return o; }
static void edge(int u, int v) { double p[6]; E e = { (float)place(u, v, p), u, v, stamp[u] + stamp[v] }; push(e); }
static void cross(const double *a, const double *b, const double *c, double *n) { double p[3], r[3]; for (int i = 0; i < 3; i++) p[i] = b[i] - a[i], r[i] = c[i] - a[i];
  n[0] = p[1] * r[2] - p[2] * r[1]; n[1] = p[2] * r[0] - p[0] * r[2]; n[2] = p[0] * r[1] - p[1] * r[0]; }
/* would a triangle of u turn over or become a needle, once u lies at p? */
static int folds(int u, int v, const double *p) {
  for (int h = head[u]; h >= 0; h = next_[h]) { int t = h / 3, k = h % 3, a = f[t * 3 + (k + 1) % 3], b = f[t * 3 + (k + 2) % 3]; if (gone[t] || a == v || b == v) continue;
    double o[3], n[3]; cross(x + u * 6, x + a * 6, x + b * 6, o); cross(p, x + a * 6, x + b * 6, n);
    double s = o[0] * n[0] + o[1] * n[1] + o[2] * n[2], lo = sqrt(o[0] * o[0] + o[1] * o[1] + o[2] * o[2]), ln = sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]); if (lo < 1e-12) continue;
    if (s < strict * lo * ln || ln < 1e-12) return 1;
    double e = 0; for (int i = 0; i < 3; i++) e += (p[i] - x[a * 6 + i]) * (p[i] - x[a * 6 + i]) + (p[i] - x[b * 6 + i]) * (p[i] - x[b * 6 + i]) + (x[a * 6 + i] - x[b * 6 + i]) * (x[a * 6 + i] - x[b * 6 + i]);
    if (ln / e < .02) { double g = 0; for (int i = 0; i < 3; i++) g += (x[u * 6 + i] - x[a * 6 + i]) * (x[u * 6 + i] - x[a * 6 + i]) + (x[u * 6 + i] - x[b * 6 + i]) * (x[u * 6 + i] - x[b * 6 + i]) + (x[a * 6 + i] - x[b * 6 + i]) * (x[a * 6 + i] - x[b * 6 + i]); if (lo / g > ln / e) return 1; } }
  return 0; }
/* points: six numbers a corner, directions already multiplied by their weight. weight: what a triangle's loss counts. walls: pairs of corners and the weight of a wall, rows of (u, v, triangle).
   shine: how many times more a triangle's direction counts than its corners' six numbers say, for what mirrors.
   Stops at `most` triangles of a weight above .1, for lighter ones are seen by nobody and go. It stops sooner, but not above `cap`, where the next edge would cost more than `limit`; returns how many are left, moved to the front. lost: the largest loss taken, as metres. */
int thin(int nv_, double *points, int nf_, int *faces, int *labels, const double *weight, const double *shine, int nw, const int *walls, const double *hold, int most, int cap, double limit, double *lost) {
  nv = nv_; nf = nf_; f = faces; x = points; q = calloc(nv, sizeof(Q)); next_ = malloc(nf * 3 * sizeof(int)); head = malloc(nv * sizeof(int)); stamp = calloc(nv, sizeof(int)); gone = calloc(nf, 1);
  many = 0; room = (long)nf * 2; heap = malloc(room * sizeof(E)); for (int i = 0; i < nv; i++) head[i] = -1;
  for (int t = 0; t < nf; t++) {
    double at[3][6], *a = at[0], *b = at[1], *c = at[2], z[6] = {1, 1, 1, shine[t], shine[t], shine[t]}; for (int k = 0; k < 3; k++) for (int i = 0; i < 6; i++) at[k][i] = x[f[t * 3 + k] * 6 + i] * z[i];
    double n[3], e[6], g[6], l = 0, d = 0; cross(a, b, c, n); double w = weight[t] * sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) / 2;
    for (int k = 0; k < 3; k++) { next_[t * 3 + k] = head[f[t * 3 + k]]; head[f[t * 3 + k]] = t * 3 + k; }
    for (int i = 0; i < 6; i++) e[i] = b[i] - a[i], l += e[i] * e[i]; if (l < 1e-20) continue; l = sqrt(l); for (int i = 0; i < 6; i++) e[i] /= l, d += e[i] * (c[i] - a[i]);
    l = 0; for (int i = 0; i < 6; i++) g[i] = c[i] - a[i] - d * e[i], l += g[i] * g[i]; if (l < 1e-20) continue; l = sqrt(l); for (int i = 0; i < 6; i++) g[i] /= l;
    double pe = 0, pg = 0, pp = 0; for (int i = 0; i < 6; i++) pe += a[i] * e[i], pg += a[i] * g[i], pp += a[i] * a[i];
    Q o; for (int i = 0; i < 6; i++) { for (int j = i; j < 6; j++) o.a[I[i][j]] = w * ((i == j) - e[i] * e[j] - g[i] * g[j]) * z[i] * z[j]; o.b[i] = w * (pe * e[i] + pg * g[i] - a[i]) * z[i]; } o.c = w * (pp - pe * pe - pg * pg);
    for (int k = 0; k < 3; k++) add(q + f[t * 3 + k], &o); }
  for (int i = 0; i < nw; i++) { int u = walls[i * 3], v = walls[i * 3 + 1], t = walls[i * 3 + 2]; double n[3], m[3], l = 0; cross(x + f[t * 3] * 6, x + f[t * 3 + 1] * 6, x + f[t * 3 + 2] * 6, n);
    double e[3]; for (int k = 0; k < 3; k++) e[k] = x[v * 6 + k] - x[u * 6 + k], l += e[k] * e[k]; m[0] = e[1] * n[2] - e[2] * n[1]; m[1] = e[2] * n[0] - e[0] * n[2]; m[2] = e[0] * n[1] - e[1] * n[0];
    double s = sqrt(m[0] * m[0] + m[1] * m[1] + m[2] * m[2]); if (s < 1e-20) continue; double d = 0; for (int k = 0; k < 3; k++) m[k] /= s, d -= m[k] * x[u * 6 + k];
    Q o; memset(&o, 0, sizeof o); double w = hold[i] * sqrt(l); for (int a = 0; a < 3; a++) { for (int b = a; b < 3; b++) o.a[I[a][b]] = w * m[a] * m[b]; o.b[a] = w * d * m[a]; } o.c = w * d * d; add(q + u, &o); add(q + v, &o); }
  int left = 0; for (int t = 0; t < nf; t++) left += weight[t] > .1; *lost = 0;
  /* Edges that were refused, since a triangle would have folded, are asked again in up to three more rounds that forgive more. */
  for (strict = .5; strict > -.3 && left > (strict > .4 ? most : cap); strict -= .25) { many = 0;
  for (int t = 0; t < nf; t++) if (!gone[t]) for (int k = 0; k < 3; k++) { int u = f[t * 3 + k], v = f[t * 3 + (k + 1) % 3]; if (u < v) edge(u, v); else { int twin = 0; for (int h = head[v]; h >= 0 && !twin; h = next_[h]) twin = f[h / 3 * 3 + (h % 3 + 1) % 3] == u; if (!twin) edge(v, u); } }
  while (left > most && many) {
    if (left <= cap && (heap[0].cost > limit || strict < .4)) break;
    E e = pop(); if (stamp[e.u] < 0 || stamp[e.v] < 0 || stamp[e.u] + stamp[e.v] != e.at) continue;
    double p[6]; place(e.u, e.v, p); if (folds(e.u, e.v, p) || folds(e.v, e.u, p)) continue;
    if (e.cost > *lost) *lost = e.cost;
    int u = e.u, v = e.v, end = -1; add(q + u, q + v); memcpy(x + u * 6, p, 48);
    for (int h = head[v]; h >= 0; h = next_[h]) { f[h] = u; end = h; }
    if (end >= 0) { next_[end] = head[u]; head[u] = head[v]; } head[v] = -1; stamp[v] = -1; int now = ++stamp[u];
    /* drop triangles that have become lines, and those that lie on another */
    int *link = &head[u]; while (*link >= 0) { int h = *link, t = h / 3, a = f[t * 3], b = f[t * 3 + 1], c = f[t * 3 + 2]; int dead = gone[t] || a == b || b == c || a == c; if (dead) { if (!gone[t]) { gone[t] = 1; left -= weight[t] > .1; } *link = next_[h]; } else link = &next_[h]; }
    for (int h = head[u]; h >= 0; h = next_[h]) for (int g = next_[h]; g >= 0; g = next_[g]) { int s = h / 3, t = g / 3; if (gone[s] || gone[t]) continue; int a = f[s * 3 + (h % 3 + 1) % 3], b = f[s * 3 + (h % 3 + 2) % 3], c = f[t * 3 + (g % 3 + 1) % 3], d = f[t * 3 + (g % 3 + 2) % 3];
      if (a == d && b == c) { gone[s] = gone[t] = 1; left -= (weight[s] > .1) + (weight[t] > .1); } else if (a == c && b == d) { gone[t] = 1; left -= weight[t] > .1; } }
    (void)now; static int *near = 0; static int space = 0; int n = 0;
    for (int h = head[u]; h >= 0; h = next_[h]) { int t = h / 3; if (gone[t]) continue; if (n + 2 > space) near = realloc(near, (space = space * 2 + 64) * sizeof(int)); near[n++] = f[t * 3 + (h % 3 + 1) % 3]; near[n++] = f[t * 3 + (h % 3 + 2) % 3]; }
    for (int i = 0; i < n; i++) { int old = 0; for (int j = 0; j < i && !old; j++) old = near[j] == near[i]; if (!old) edge(u, near[i]); }
  } }
  int o = 0; for (int t = 0; t < nf; t++) if (!gone[t] && weight[t] > .1) { for (int k = 0; k < 3; k++) f[o * 3 + k] = f[t * 3 + k]; labels[o++] = labels[t]; }
  free(q); free(next_); free(head); free(stamp); free(gone); free(heap); return o;
}
/* Adds one to every cube of a grid that one side looks into, past the points that stand in its way. top: a picture of wide columns, how close the nearest point is in each pixel. */
void past(const float *low, float cell, const int *size, const float *way, const float *right, const float *over, int n, const float *points, const float *first, int high, int wide, float *top, unsigned char *air) {
  for (int i = 0; i < high * wide; i++) top[i] = -1e30f;
#define AT(p, d) ((p)[0] * (d)[0] + (p)[1] * (d)[1] + (p)[2] * (d)[2])
  for (int i = 0; i < n; i++) { const float *p = points + i * 3; int a = (int)(AT(p, right) / cell - first[0] + .5f), b = (int)(AT(p, over) / cell - first[1] + .5f); float d = AT(p, way); if (d > top[a * wide + b]) top[a * wide + b] = d; }
  for (int i = 0; i < size[0]; i++) for (int j = 0; j < size[1]; j++) for (int k = 0; k < size[2]; k++, air++) {
    float p[3] = { low[0] + (i + .5f) * cell, low[1] + (j + .5f) * cell, low[2] + (k + .5f) * cell }; int a = (int)floorf(AT(p, right) / cell - first[0] + .5f), b = (int)floorf(AT(p, over) / cell - first[1] + .5f);
    *air += a < 0 || b < 0 || a >= high || b >= wide || AT(p, way) > top[a * wide + b] + cell * .9f; } }
/* Of points on triangles, how often each triangle is seen from one side and how often it could be. at: pixels a point, near: how close it is to the eye, slack: how much deeper than the
   nearest one still counts, NAN where the triangle does not face that side. */
void sight(int n, const int *at, const float *near, const float *slack, const int *of, int size, float *top, double *saw, double *could) {
  for (int i = 0; i < size; i++) top[i] = -1e30f;
  for (int i = 0; i < n; i++) if (near[i] > top[at[i]]) top[at[i]] = near[i];
  for (int i = 0; i < n; i++) { float s = slack[of[i]]; if (s != s) continue; could[of[i]]++; if (near[i] > top[at[i]] - s) saw[of[i]]++; } }
