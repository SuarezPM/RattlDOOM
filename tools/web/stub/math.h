/* The mathematics of audio.h for a browser, where a call of JavaScript's Math for each sample costs too much. Right to about 1e-11, far past a float. */
#pragma once
#include <stdint.h>
#define floor __builtin_floor
#define fabsf __builtin_fabsf
#define LOG2E 1.4426950408889634
static double web_exp2(double x) {
    if (x < -1000) return 0;
    if (x > 1000) x = 1000;
    double n = floor(x + .5), f = x - n;
    double r = 1 + f * (0.6931471805599453 + f * (0.2402265069591007 + f * (0.055504108664821576 + f * (0.009618129107628477 + f * (0.0013333558146428441 + f * (0.00015403530393381606 + f * (1.5252733804059838e-05 + f * (1.3215486790144305e-06 + f * 1.0178086009239696e-07))))))));      /* ln(2)^k / k! */
    union { uint64_t bits; double d; } two = {(uint64_t)((int64_t)n + 1023) << 52};
    return r * two.d;
}
static double web_log2(double x) {      /* of a positive, normal number */
    union { double d; uint64_t bits; } u = {x};
    int64_t e = (int64_t)(u.bits >> 52) - 1023;
    u.bits = (u.bits & 0xfffffffffffff) | 0x3ff0000000000000;
    if (u.d > 1.4142135623730951) { u.d /= 2; e++; }
    double s = (u.d - 1) / (u.d + 1), q = s * s, r = 0;
    for (int k = 17; k > 0; k -= 2) r = r * q + 1. / k;
    return (double)e + 2 * s * r * LOG2E;
}
static double web_sin(double x) {
    double t = x * .15915494309189535; t -= floor(t + .5);
    t = t > .25 ? .5 - t : t < -.25 ? -.5 - t : t;
    double y = t * 6.283185307179586, q = y * y;
    return y * (1 + q * (-1. / 6 + q * (1. / 120 + q * (-1. / 5040 + q * (1. / 362880 + q * (-1. / 39916800 + q * (1. / 6227020800 + q * (-1. / 1307674368000))))))));
}
static double web_tanh(double x) { double a = web_exp2(2 * x * LOG2E); return (a - 1) / (a + 1); }
#define log2 web_log2
/* The bases of audio.h are 2 and 10. */
#define pow(b, x) web_exp2((x) * ((b) == 2 ? 1 : 3.321928094887362))
#define powf(b, x) ((float)pow(b, (double)(x)))
#define sinf(x) ((float)web_sin(x))
#define tanhf(x) ((float)web_tanh(x))
