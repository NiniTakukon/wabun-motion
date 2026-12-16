"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.cdDrawBezier = cdDrawBezier;
exports.cdDrawCurve = cdDrawCurve;
exports.cdDrawLine = cdDrawLine;
var curve_ts_1 = require("../../curve.js");
var polygon_ts_1 = require("../../polygon.js");
var util_ts_1 = require("../../util.js");
var pen_ts_1 = require("../../pen.js");
function cdDrawCurveU(font, polygons, x1, y1, sx1, sy1, sx2, sy2, x2, y2, _ta1, _ta2) {
    // eslint-disable-next-line no-unassigned-vars
    var a1;
    // eslint-disable-next-line no-unassigned-vars
    var a2;
    var delta1 = 0;
    switch (a1 % 10) { // ?????
        case 2:
            delta1 = font.kWidth;
            break;
        case 3:
            delta1 = font.kWidth * font.kKakato;
            break;
    }
    if (delta1 !== 0) {
        var _a = (x1 === sx1 && y1 === sy1)
            ? [0, delta1] // ?????
            : (0, util_ts_1.normalize)([x1 - sx1, y1 - sy1], delta1), dx1 = _a[0], dy1 = _a[1];
        x1 += dx1;
        y1 += dy1;
    }
    var delta2 = 0;
    switch (a2 % 10) { // ?????
        case 2:
            delta2 = font.kWidth;
            break;
        case 3:
            delta2 = font.kWidth * font.kKakato;
            break;
    }
    if (delta2 !== 0) {
        var _b = (sx2 === x2 && sy2 === y2)
            ? [0, -delta2] // ?????
            : (0, util_ts_1.normalize)([x2 - sx2, y2 - sy2], delta2), dx2 = _b[0], dy2 = _b[1];
        x2 += dx2;
        y2 += dy2;
    }
    drawCurveBody(polygons, font, x1, y1, sx1, sy1, sx2, sy2, x2, y2);
}
function drawCurveBody(polygons, font, x1, y1, sx1, sy1, sx2, sy2, x2, y2) {
    var _a = (0, curve_ts_1.generateFattenCurve)(x1, y1, sx1, sy1, sx2, sy2, x2, y2, font.kRate, function () { return font.kWidth; }), left = _a.left, right = _a.right;
    var poly = new polygon_ts_1.Polygon();
    var poly2 = new polygon_ts_1.Polygon();
    // save to polygon
    for (var _i = 0, left_1 = left; _i < left_1.length; _i++) {
        var _b = left_1[_i], x = _b[0], y = _b[1];
        poly.push(x, y);
    }
    for (var _c = 0, right_1 = right; _c < right_1.length; _c++) {
        var _d = right_1[_c], x = _d[0], y = _d[1];
        poly2.push(x, y);
    }
    poly2.reverse();
    poly.concat(poly2);
    polygons.push(poly);
}
function cdDrawBezier(font, polygons, x1, y1, x2, y2, x3, y3, x4, y4, a1, a2) {
    cdDrawCurveU(font, polygons, x1, y1, x2, y2, x3, y3, x4, y4, a1, a2);
}
function cdDrawCurve(font, polygons, x1, y1, x2, y2, x3, y3, a1, a2) {
    cdDrawCurveU(font, polygons, x1, y1, x2, y2, x2, y2, x3, y3, a1, a2);
}
function cdDrawLine(font, polygons, tx1, ty1, tx2, ty2, ta1, ta2) {
    var x1;
    var y1;
    var x2;
    var y2;
    var a1;
    var a2;
    if (tx1 === tx2 && ty1 > ty2 || tx1 > tx2) {
        x1 = tx2;
        y1 = ty2;
        x2 = tx1;
        y2 = ty1;
        a1 = ta2;
        a2 = ta1;
    }
    else {
        x1 = tx1;
        y1 = ty1;
        x2 = tx2;
        y2 = ty2;
        a1 = ta1;
        a2 = ta2;
    }
    var pen1 = new pen_ts_1.Pen(x1, y1);
    var pen2 = new pen_ts_1.Pen(x2, y2);
    if (x1 !== x2 || y1 !== y2) { // ?????
        pen1.setDown(x2, y2);
        pen2.setUp(x1, y1);
    }
    switch (a1 % 10) {
        case 2:
            pen1.move(0, -font.kWidth);
            break;
        case 3:
            pen1.move(0, -font.kWidth * font.kKakato);
            break;
    }
    switch (a2 % 10) {
        case 2:
            pen2.move(0, font.kWidth);
            break;
        case 3:
            pen2.move(0, font.kWidth * font.kKakato);
            break;
    }
    // SUICHOKU NO ICHI ZURASHI HA Math.sin TO Math.cos NO IREKAE + x-axis MAINASU KA
    var poly = new polygon_ts_1.Polygon([
        pen1.getPoint(font.kWidth, 0),
        pen2.getPoint(font.kWidth, 0),
        pen2.getPoint(-font.kWidth, 0),
        pen1.getPoint(-font.kWidth, 0),
    ]);
    if (tx1 === tx2) {
        poly.reverse(); // ?????
    }
    polygons.push(poly);
}
