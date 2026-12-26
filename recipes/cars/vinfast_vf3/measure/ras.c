// Triangles into a picture with a depth buffer. cc -O2 -shared -fPIC -o ras.so ras.c
#include <math.h>
void draw(int n, const float *p, const unsigned char *c, int w, int h, float *z, unsigned char *im) {
  for (int i = 0; i < n; i++, p += 9, c += 3) {
    float x0 = p[0], y0 = p[1], x1 = p[3], y1 = p[4], x2 = p[6], y2 = p[7], a = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0);
    if (fabsf(a) < 1e-9f) continue;
    int l = fmaxf(0, ceilf(fminf(x0, fminf(x1, x2)) - .5f)), r = fminf(w - 1, floorf(fmaxf(x0, fmaxf(x1, x2)) - .5f)), t = fmaxf(0, ceilf(fminf(y0, fminf(y1, y2)) - .5f)), b = fminf(h - 1, floorf(fmaxf(y0, fmaxf(y1, y2)) - .5f));
    for (int y = t; y <= b; y++) for (int x = l; x <= r; x++) {
      float X = x + .5f, Y = y + .5f, u = ((x1 - X) * (y2 - Y) - (x2 - X) * (y1 - Y)) / a, v = ((x2 - X) * (y0 - Y) - (x0 - X) * (y2 - Y)) / a, s = 1 - u - v;
      if (u < 0 || v < 0 || s < 0) continue;
      float d = u * p[2] + v * p[5] + s * p[8]; int k = y * w + x;
      if (d > z[k]) { z[k] = d; im[k * 3] = c[0]; im[k * 3 + 1] = c[1]; im[k * 3 + 2] = c[2]; }
    }
  }
}
