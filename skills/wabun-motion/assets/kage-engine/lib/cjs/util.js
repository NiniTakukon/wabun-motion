"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.hypot = void 0;
exports.normalize = normalize;
exports.quadraticBezier = quadraticBezier;
exports.quadraticBezierDeriv = quadraticBezierDeriv;
exports.cubicBezier = cubicBezier;
exports.cubicBezierDeriv = cubicBezierDeriv;
exports.ternarySearchMin = ternarySearchMin;
exports.ternarySearchMax = ternarySearchMax;
exports.round = round;
/** @internal */
// eslint-disable-next-line @typescript-eslint/ban-ts-comment
// @ts-ignore Math.hypot is not defined in es5
// eslint-disable-next-line @typescript-eslint/no-unsafe-assignment, @typescript-eslint/no-unsafe-call, @typescript-eslint/no-unsafe-member-access
exports.hypot = Math.hypot ? Math.hypot.bind(Math) : (function (x, y) { return Math.sqrt(x * x + y * y); });
/**
 * Calculates a new vector with the same angle and a new magnitude.
 * @internal
 */
function normalize(_a, magnitude) {
    var x = _a[0], y = _a[1];
    if (magnitude === void 0) { magnitude = 1; }
    if (x === 0 && y === 0) {
        // Angle is the same as Math.atan2(y, x)
        return [1 / x === Infinity ? magnitude : -magnitude, 0];
    }
    var k = magnitude / (0, exports.hypot)(x, y);
    return [x * k, y * k];
}
/** @internal */
function quadraticBezier(p1, p2, p3, t) {
    var s = 1 - t;
    return (s * s) * p1 + 2 * (s * t) * p2 + (t * t) * p3;
}
/**
 * Returns d/dt(quadraticBezier)
 * @internal
 */
function quadraticBezierDeriv(p1, p2, p3, t) {
    // const s = 1 - t;
    // ds/dt = -1
    // return (-2 * s) * p1 + 2 * (s - t) * p2 + (2 * t) * p3;
    return 2 * (t * (p1 - 2 * p2 + p3) - p1 + p2);
}
/** @internal */
function cubicBezier(p1, p2, p3, p4, t) {
    var s = 1 - t;
    return (s * s * s) * p1 + 3 * (s * s * t) * p2 + 3 * (s * t * t) * p3 + (t * t * t) * p4;
}
/**
 * Returns d/dt(cubicBezier)
 * @internal
 */
function cubicBezierDeriv(p1, p2, p3, p4, t) {
    // const s = 1 - t;
    // ds/dt = -1
    // const ss = s * s;
    // const st = s * t;
    // const tt = t * t;
    // return (-3 * ss) * p1 + 3 * (ss - 2 * st) * p2 + 3 * (2 * st - tt) * p3 + (3 * tt) * p4;
    return 3 * (t * (t * (-p1 + 3 * p2 - 3 * p3 + p4) + 2 * (p1 - 2 * p2 + p3)) - p1 + p2);
}
/**
 * Finds the minimum of a function using ternary search.
 * @internal
 */
function ternarySearchMin(func, left, right, eps) {
    if (eps === void 0) { eps = 1E-5; }
    while (left + eps < right) {
        var x1 = left + (right - left) / 3;
        var x2 = right - (right - left) / 3;
        var y1 = func(x1);
        var y2 = func(x2);
        if (y1 < y2) {
            right = x2;
        }
        else {
            left = x1;
        }
    }
    return left + (right - left) / 2;
}
/**
 * Finds the maximum of a function using ternary search.
 * @internal
 */
function ternarySearchMax(func, left, right, eps) {
    return ternarySearchMin(function (x) { return -func(x); }, left, right, eps);
}
/** @internal */
function round(v, rate) {
    if (rate === void 0) { rate = 1E8; }
    return Math.round(v * rate) / rate;
}
