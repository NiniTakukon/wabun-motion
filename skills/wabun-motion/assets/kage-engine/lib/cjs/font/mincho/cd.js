"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.cdDrawBezier = cdDrawBezier;
exports.cdDrawCurve = cdDrawCurve;
exports.cdDrawLine = cdDrawLine;
var curve_ts_1 = require("../../curve.js");
var polygon_ts_1 = require("../../polygon.js");
var util_ts_1 = require("../../util.js");
var pen_ts_1 = require("../../pen.js");
function cdDrawCurveU(font, polygons, x1_, y1_, sx1, sy1, sx2, sy2, x2_, y2_, ta1, ta2, opt1, haneAdjustment, opt3, opt4) {
    var a1 = ta1;
    var a2 = ta2;
    var kMinWidthT = font.kMinWidthT - opt1 / 2;
    var x1 = x1_;
    var y1 = y1_;
    var delta1 = undefined;
    switch (a1 % 100) {
        case 0:
        case 7:
        case 27:
            delta1 = -1 * font.kMinWidthY * 0.5;
            break;
        case 1:
        case 2: // ... must be 32
        case 6:
        case 22:
        case 32: // changed
            delta1 = 0;
            break;
        case 12:
            // case 32:
            delta1 = font.kMinWidthY;
            break;
        default:
            break;
    }
    if (delta1 === undefined) {
        x1 = y1 = undefined; // ????? (was NaN in original code)
    }
    else if (delta1 !== 0) {
        var _a = (x1 === sx1 && y1 === sy1)
            ? [0, delta1] // ?????
            : (0, util_ts_1.normalize)([x1 - sx1, y1 - sy1], delta1), dx1 = _a[0], dy1 = _a[1];
        x1 += dx1;
        y1 += dy1;
    }
    var cornerOffset = 0;
    if (x1 !== undefined && y1 !== undefined && (a1 === 22 || a1 === 27) && a2 === 7 && kMinWidthT > 6) {
        var contourLength = (0, util_ts_1.hypot)(sx1 - x1, sy1 - y1) + (0, util_ts_1.hypot)(sx2 - sx1, sy2 - sy1) + (0, util_ts_1.hypot)(x2_ - sx2, y2_ - sy2);
        if (contourLength < 100) {
            cornerOffset = (kMinWidthT - 6) * ((100 - contourLength) / 100);
            x1 += cornerOffset;
        }
    }
    var x2 = x2_;
    var y2 = y2_;
    var delta2;
    switch (a2 % 100) {
        case 0:
        case 1:
        case 7:
        case 9:
        case 15: // it can change to 15->5
        case 14: // it can change to 14->4
        case 17: // no need
        case 5:
            delta2 = 0;
            break;
        case 8: // get shorten for tail's circle
            delta2 = -1 * kMinWidthT * 0.5;
            break;
        default:
            delta2 = delta1; // ?????
            break;
    }
    if (delta2 === undefined) {
        x2 = y2 = undefined; // ????? (was NaN in original code)
    }
    else if (delta2 !== 0) {
        var _b = (sx2 === x2 && sy2 === y2)
            ? [0, -delta2] // ?????
            : (0, util_ts_1.normalize)([x2 - sx2, y2 - sy2], delta2), dx2 = _b[0], dy2 = _b[1];
        x2 += dx2;
        y2 += dy2;
    }
    if (x1 !== undefined && y1 !== undefined && x2 !== undefined && y2 !== undefined) {
        drawCurveBody(font, polygons, x1, y1, sx1, sy1, sx2, sy2, x2, y2, a1, a2, kMinWidthT, opt3, opt4);
    }
    if (x1 !== undefined && y1 !== undefined) {
        var isUpToBottom = y2 === undefined ? false : y1 <= y2;
        drawCurveHead(polygons, font, x1, y1, sx1, sy1, a1, kMinWidthT, isUpToBottom, cornerOffset);
    }
    if (x2 !== undefined && y2 !== undefined) {
        var isBottomToUp = y1 === undefined ? false : y2 <= y1;
        drawCurveTail(polygons, font, sx2, sy2, x2, y2, a1, a2, kMinWidthT, haneAdjustment, opt4, isBottomToUp);
    }
}
function drawCurveBody(font, polygons, x1, y1, sx1, sy1, sx2, sy2, x2, y2, a1, a2, kMinWidthT, opt3, opt4) {
    var isQuadratic = sx1 === sx2 && sy1 === sy2;
    // ---------------------------------------------------------------
    if (isQuadratic && font.kUseCurve) {
        // Spline
        // generating fatten curve -- begin
        var hosomi_1 = 0.5;
        var deltadFunc_1 = (a1 === 7 && a2 === 0) // L2RD: fatten
            ? function (t) { return Math.pow(t, hosomi_1) * 1.1; } // should be font.kL2RDfatten ?
            : (a1 === 7)
                ? function (t) { return Math.pow(t, hosomi_1); }
                : (a2 === 7)
                    ? function (t) { return Math.pow((1 - t), hosomi_1); }
                    : (opt3 > 0) // should be (opt3 > 0 || opt4 > 0) ?
                        ? function (t) { return 1 - opt3 / 2 / (kMinWidthT - opt4 / 2) + opt3 / 2 / (kMinWidthT - opt4) * t; } // ??????
                        : function () { return 1; };
        var _a = (0, curve_ts_1.generateFattenCurve)(x1, y1, sx1, sy1, sx1, sy1, x2, y2, 10, function (t) {
            var deltad = deltadFunc_1(t);
            if (deltad < 0.15) {
                deltad = 0.15;
            }
            return kMinWidthT * deltad;
        }), curveL = _a.left, curveR = _a.right; // L and R
        var _b = (0, curve_ts_1.divide_curve)(x1, y1, sx1, sy1, x2, y2, curveL), _c = _b.off, offL1 = _c[0], offL2 = _c[1], indexL = _b.index;
        var curveL1 = curveL.slice(0, indexL + 1);
        var curveL2 = curveL.slice(indexL);
        var _d = (0, curve_ts_1.divide_curve)(x1, y1, sx1, sy1, x2, y2, curveR), _e = _d.off, offR1 = _e[0], offR2 = _e[1], indexR = _d.index;
        var ncl1 = (0, curve_ts_1.find_offcurve)(curveL1, offL1[2], offL1[3]);
        var ncl2 = (0, curve_ts_1.find_offcurve)(curveL2, offL2[2], offL2[3]);
        var poly = new polygon_ts_1.Polygon([
            { x: ncl1[0], y: ncl1[1] },
            { x: ncl1[2], y: ncl1[3], off: true },
            { x: ncl1[4], y: ncl1[5] },
            { x: ncl2[2], y: ncl2[3], off: true },
            { x: ncl2[4], y: ncl2[5] },
        ]);
        var poly2 = new polygon_ts_1.Polygon([
            { x: curveR[0][0], y: curveR[0][1] },
            {
                x: offR1[2] - (ncl1[2] - offL1[2]),
                y: offR1[3] - (ncl1[3] - offL1[3]),
                off: true,
            },
            { x: curveR[indexR][0], y: curveR[indexR][1] },
            {
                x: offR2[2] - (ncl2[2] - offL2[2]),
                y: offR2[3] - (ncl2[3] - offL2[3]),
                off: true,
            },
            { x: curveR[curveR.length - 1][0], y: curveR[curveR.length - 1][1] },
        ]);
        poly2.reverse();
        poly.concat(poly2);
        polygons.push(poly);
        // generating fatten curve -- end
    }
    else {
        var hosomi_2 = 0.5;
        if ((0, util_ts_1.hypot)(x2 - x1, y2 - y1) < 50) {
            hosomi_2 += 0.4 * (1 - (0, util_ts_1.hypot)(x2 - x1, y2 - y1) / 50);
        }
        var deltadFunc_2 = (a1 === 7 || a1 === 27) && a2 === 0 // L2RD: fatten
            ? function (t) { return Math.pow(t, hosomi_2) * font.kL2RDfatten; }
            : (a1 === 7 || a1 === 27)
                ? (isQuadratic) // ?????
                    ? function (t) { return Math.pow(t, hosomi_2); }
                    : function (t) { return Math.pow((Math.pow(t, hosomi_2)), 0.7); } // make fatten
                : a2 === 7
                    ? function (t) { return Math.pow((1 - t), hosomi_2); }
                    : isQuadratic && (opt3 > 0 || opt4 > 0) // ?????
                        ? function (t) { return ((font.kMinWidthT - opt3 / 2) - (opt4 - opt3) / 2 * t) / font.kMinWidthT; }
                        : function () { return 1; };
        var _f = (0, curve_ts_1.generateFattenCurve)(x1, y1, sx1, sy1, sx2, sy2, x2, y2, font.kRate, function (t) {
            var deltad = deltadFunc_2(t);
            if (deltad < 0.15) {
                deltad = 0.15;
            }
            return kMinWidthT * deltad;
        }), left = _f.left, right = _f.right;
        var poly = new polygon_ts_1.Polygon();
        var poly2 = new polygon_ts_1.Polygon();
        // copy to polygon structure
        for (var _i = 0, left_1 = left; _i < left_1.length; _i++) {
            var _g = left_1[_i], x = _g[0], y = _g[1];
            poly.push(x, y);
        }
        for (var _h = 0, right_1 = right; _h < right_1.length; _h++) {
            var _j = right_1[_h], x = _j[0], y = _j[1];
            poly2.push(x, y);
        }
        // suiheisen ni setsuzoku
        if (a1 === 132 || a1 === 22 && (isQuadratic ? (y1 > y2) : (x1 > sx1))) { // ?????
            poly.floor();
            poly2.floor();
            for (var index = 0, length = poly2.length; index + 1 < length; index++) {
                var point1 = poly2.get(index);
                var point2 = poly2.get(index + 1);
                if (point1.y <= y1 && y1 <= point2.y) {
                    var newx1 = point2.x + (point1.x - point2.x) * (y1 - point2.y) / (point1.y - point2.y);
                    var newy1 = y1;
                    var point3 = poly.get(0);
                    var point4 = poly.get(1);
                    var newx2 = (a1 === 132) // ?????
                        ? point3.x + (point4.x - point3.x) * (y1 - point3.y) / (point4.y - point3.y)
                        : point3.x + (point4.x - point3.x + 1) * (y1 - point3.y) / (point4.y - point3.y); // "+ 1"?????
                    var newy2 = (a1 === 132) // ?????
                        ? y1
                        : y1 + 1; // "+ 1"?????
                    for (var i = 0; i < index; i++) {
                        poly2.shift();
                    }
                    poly2.set(0, newx1, newy1);
                    poly.unshift(newx2, newy2);
                    break;
                }
            }
        }
        poly2.reverse();
        poly.concat(poly2);
        polygons.push(poly);
    }
}
function drawCurveHead(polygons, font, x1, y1, sx1, sy1, a1, kMinWidthT, isUpToBottom, cornerOffset) {
    // process for head of stroke
    switch (a1) {
        case 12: {
            var pen1 = new pen_ts_1.Pen(x1, y1);
            if (x1 !== sx1) { // ?????
                pen1.setDown(sx1, sy1);
            }
            var poly = pen1.getPolygon([
                { x: -kMinWidthT, y: 0 },
                { x: +kMinWidthT, y: 0 },
                { x: -kMinWidthT, y: -kMinWidthT },
            ]);
            polygons.push(poly);
            break;
        }
        case 0: {
            if (isUpToBottom) { // from up to bottom
                var pen1 = new pen_ts_1.Pen(x1, y1);
                if (x1 !== sx1) { // ?????
                    pen1.setDown(sx1, sy1);
                }
                var type = Math.atan2(Math.abs(y1 - sy1), Math.abs(x1 - sx1)) / Math.PI * 2 - 0.4;
                if (type > 0) {
                    type *= 2;
                }
                else {
                    type *= 16;
                }
                var pm = type < 0 ? -1 : 1;
                var poly = pen1.getPolygon([
                    { x: -kMinWidthT, y: 1 }, // 1 ???
                    { x: +kMinWidthT, y: 0 },
                    { x: -pm * kMinWidthT, y: -font.kMinWidthY * Math.abs(type) },
                ]);
                // if(x1 > x2){
                //  poly.reverse();
                // }
                polygons.push(poly);
                // beginning of the stroke
                var move = type < 0 ? -type * font.kMinWidthY : 0;
                var poly2 = pen1.getPolygon((x1 === sx1 && y1 === sy1) // ?????
                    ? [
                        { x: kMinWidthT, y: -move },
                        { x: kMinWidthT * 1.5, y: font.kMinWidthY - move },
                        { x: kMinWidthT - 2, y: font.kMinWidthY * 2 + 1 },
                    ]
                    : [
                        { x: kMinWidthT, y: -move },
                        { x: kMinWidthT * 1.5, y: font.kMinWidthY - move * 1.2 },
                        { x: kMinWidthT - 2, y: font.kMinWidthY * 2 - move * 0.8 + 1 },
                        // if(x1 < x2){
                        //  poly2.reverse();
                        // }
                    ]);
                polygons.push(poly2);
            }
            else { // bottom to up
                var pen1 = new pen_ts_1.Pen(x1, y1);
                if (x1 === sx1) {
                    pen1.setMatrix2(0, 1); // ?????
                }
                else {
                    pen1.setRight(sx1, sy1);
                }
                var poly = pen1.getPolygon([
                    { x: 0, y: +kMinWidthT },
                    { x: 0, y: -kMinWidthT },
                    { x: -font.kMinWidthY, y: -kMinWidthT },
                ]);
                // if(x1 < x2){
                //  poly.reverse();
                // }
                polygons.push(poly);
                // beginning of the stroke
                var poly2 = pen1.getPolygon([
                    { x: 0, y: +kMinWidthT },
                    { x: +font.kMinWidthY, y: +kMinWidthT * 1.5 },
                    { x: +font.kMinWidthY * 3, y: +kMinWidthT * 0.5 },
                ]);
                // if(x1 < x2){
                //  poly2.reverse();
                // }
                polygons.push(poly2);
            }
            break;
        }
        case 22:
        case 27: { // box's up-right corner, any time same degree
            var poly = new pen_ts_1.Pen(x1 - cornerOffset, y1).getPolygon([
                { x: -kMinWidthT, y: -font.kMinWidthY },
                { x: 0, y: -font.kMinWidthY - font.kWidth },
                { x: +kMinWidthT + font.kWidth, y: +font.kMinWidthY },
                { x: +kMinWidthT, y: +kMinWidthT - 1 },
            ].concat((a1 === 27)
                ? [
                    { x: 0, y: +kMinWidthT + 2 },
                    { x: 0, y: 0.5 },
                ]
                : [
                    { x: -kMinWidthT, y: +kMinWidthT + 4 },
                ]));
            polygons.push(poly);
            break;
        }
    }
}
function drawCurveTail(polygons, font, sx2, sy2, x2, y2, a1, a2, kMinWidthT, haneAdjustment, opt4, isBottomToUp) {
    // process for tail
    switch (a2) {
        case 1:
        case 8:
        case 15: { // the last filled circle ... it can change 15->5
            var kMinWidthT2 = font.kMinWidthT - opt4 / 2;
            var pen2 = new pen_ts_1.Pen(x2, y2);
            if (sx2 === x2) {
                pen2.setMatrix2(0, 1); // ?????
            }
            else if (sy2 !== y2) { // ?????
                pen2.setLeft(sx2, sy2);
            }
            var poly = pen2.getPolygon((font.kUseCurve)
                ? // by curve path
                    [
                        { x: 0, y: -kMinWidthT2 },
                        { x: +kMinWidthT2 * 0.9, y: -kMinWidthT2 * 0.9, off: true },
                        { x: +kMinWidthT2, y: 0 },
                        { x: +kMinWidthT2 * 0.9, y: +kMinWidthT2 * 0.9, off: true },
                        { x: 0, y: +kMinWidthT2 },
                    ]
                : // by polygon
                    [
                        { x: 0, y: -kMinWidthT2 },
                        { x: +kMinWidthT2 * 0.7, y: -kMinWidthT2 * 0.7 },
                        { x: +kMinWidthT2, y: 0 },
                        { x: +kMinWidthT2 * 0.7, y: +kMinWidthT2 * 0.7 },
                        { x: 0, y: +kMinWidthT2 },
                    ]);
            if (sx2 === x2) {
                poly.reverse();
            }
            polygons.push(poly);
            if (a2 === 15) { // jump up ... it can change 15->5
                // anytime same degree
                var pen2_r = new pen_ts_1.Pen(x2, y2);
                if (isBottomToUp) {
                    pen2_r.setMatrix2(-1, 0);
                }
                var poly_1 = pen2_r.getPolygon([
                    { x: 0, y: -kMinWidthT + 1 },
                    { x: +2, y: -kMinWidthT - font.kWidth * 5 },
                    { x: 0, y: -kMinWidthT - font.kWidth * 5 },
                    { x: -kMinWidthT, y: -kMinWidthT + 1 },
                ]);
                polygons.push(poly_1);
            }
            break;
        }
        case 0:
            if (!(a1 === 7 || a1 === 27)) {
                break;
            }
        // fall through
        case 9: { // Math.sinnyu & L2RD Harai ... no need for a2=9
            var type = Math.atan2(Math.abs(y2 - sy2), Math.abs(x2 - sx2)) / Math.PI * 2 - 0.6;
            if (type > 0) {
                type *= 8;
            }
            else {
                type *= 3;
            }
            var pm = type < 0 ? -1 : 1;
            var pen2 = new pen_ts_1.Pen(x2, y2);
            if (sy2 === y2) {
                pen2.setMatrix2(1, 0); // ?????
            }
            else if (sx2 === x2) {
                pen2.setMatrix2(0, y2 > sy2 ? -1 : 1); // for backward compatibility...
            }
            else {
                pen2.setLeft(sx2, sy2);
            }
            var poly = pen2.getPolygon([
                { x: 0, y: +kMinWidthT * font.kL2RDfatten },
                { x: 0, y: -kMinWidthT * font.kL2RDfatten },
                { x: Math.abs(type) * kMinWidthT * font.kL2RDfatten, y: pm * kMinWidthT * font.kL2RDfatten },
            ]);
            polygons.push(poly);
            break;
        }
        case 14: { // jump to left, allways go left
            var jumpFactor = kMinWidthT > 6 ? 6.0 / kMinWidthT : 1.0;
            var haneLength = font.kWidth * 4 * Math.min(1 - haneAdjustment / 10, Math.pow((kMinWidthT / font.kMinWidthT), 3)) * jumpFactor;
            var poly = new pen_ts_1.Pen(x2, y2).getPolygon([
                { x: 0, y: 0 },
                { x: 0, y: -kMinWidthT },
                { x: -haneLength, y: -kMinWidthT },
                { x: -haneLength, y: -kMinWidthT * 0.5 },
            ]);
            // poly.reverse();
            polygons.push(poly);
            break;
        }
    }
}
function cdDrawBezier(font, polygons, x1, y1, x2, y2, x3, y3, x4, y4, a1, a2, opt1, haneAdjustment, opt3, opt4) {
    cdDrawCurveU(font, polygons, x1, y1, x2, y2, x3, y3, x4, y4, a1, a2, opt1, haneAdjustment, opt3, opt4);
}
function cdDrawCurve(font, polygons, x1, y1, x2, y2, x3, y3, a1, a2, opt1, haneAdjustment, opt3, opt4) {
    cdDrawCurveU(font, polygons, x1, y1, x2, y2, x2, y2, x3, y3, a1, a2, opt1, haneAdjustment, opt3, opt4);
}
function cdDrawLine(font, polygons, tx1, ty1, tx2, ty2, ta1, ta2, opt1, urokoAdjustment, kakatoAdjustment) {
    var x1 = tx1;
    var y1 = ty1;
    var x2 = tx2;
    var y2 = ty2;
    var a1 = ta1;
    var a2 = ta2;
    var kMinWidthT = font.kMinWidthT - opt1 / 2;
    if (x1 === x2 || y1 !== y2 && (x1 > x2 || Math.abs(y2 - y1) >= Math.abs(x2 - x1) || a1 === 6 || a2 === 6)) {
        // if TATE stroke, use y-axis
        // for others, use x-axis
        // KAKUDO GA FUKAI or KAGI NO YOKO BOU
        var _a = (x1 === x2)
            ? [0, 1] // ?????
            : (0, util_ts_1.normalize)([x2 - x1, y2 - y1]), cosrad = _a[0], sinrad = _a[1];
        var pen1 = new pen_ts_1.Pen(x1, y1);
        var pen2 = new pen_ts_1.Pen(x2, y2);
        // if (x1 !== x2) { // ?????
        // 	pen1.setDown(x2, y2);
        // 	pen2.setUp(x1, y1);
        // }
        pen1.setMatrix2(sinrad, -cosrad);
        pen2.setMatrix2(sinrad, -cosrad);
        var poly0 = new polygon_ts_1.Polygon(4);
        switch (a1) {
            case 0:
                poly0.setPoint(0, pen1.getPoint(kMinWidthT, font.kMinWidthY / 2));
                poly0.setPoint(3, pen1.getPoint(-kMinWidthT, -font.kMinWidthY / 2));
                break;
            case 1:
            case 6: // ... no need
                poly0.setPoint(0, pen1.getPoint(kMinWidthT, 0));
                poly0.setPoint(3, pen1.getPoint(-kMinWidthT, 0));
                break;
            case 12:
                poly0.setPoint(0, pen1.getPoint(kMinWidthT, -font.kMinWidthY));
                poly0.setPoint(3, pen1.getPoint(-kMinWidthT, -font.kMinWidthY - kMinWidthT));
                break;
            case 22:
                if (x1 === x2) {
                    poly0.set(0, x1 + kMinWidthT, y1);
                    poly0.set(3, x1 - kMinWidthT, y1);
                }
                else {
                    var v = x1 > x2 ? -1 : 1;
                    // TODO: why " + v", " + 1" ???
                    poly0.set(0, x1 + (kMinWidthT + v) / sinrad, y1 + 1);
                    poly0.set(3, x1 - kMinWidthT / sinrad, y1);
                }
                break;
            case 32:
                if (x1 === x2) {
                    poly0.set(0, x1 + kMinWidthT, y1 - font.kMinWidthY);
                    poly0.set(3, x1 - kMinWidthT, y1 - font.kMinWidthY);
                }
                else {
                    poly0.set(0, x1 + kMinWidthT / sinrad, y1);
                    poly0.set(3, x1 - kMinWidthT / sinrad, y1);
                }
                break;
        }
        switch (a2) {
            case 0:
                if (a1 === 6) { // KAGI's tail ... no need
                    poly0.setPoint(1, pen2.getPoint(kMinWidthT, 0));
                    poly0.setPoint(2, pen2.getPoint(-kMinWidthT, 0));
                }
                else {
                    poly0.setPoint(1, pen2.getPoint(kMinWidthT, -kMinWidthT / 2));
                    poly0.setPoint(2, pen2.getPoint(-kMinWidthT, kMinWidthT / 2));
                }
                break;
            case 5:
                if (x1 === x2) {
                    break;
                }
            // falls through
            case 1: // is needed?
                poly0.setPoint(1, pen2.getPoint(kMinWidthT, 0));
                poly0.setPoint(2, pen2.getPoint(-kMinWidthT, 0));
                break;
            case 13:
                poly0.setPoint(1, pen2.getPoint(kMinWidthT, font.kAdjustKakatoL[kakatoAdjustment]));
                poly0.setPoint(2, pen2.getPoint(-kMinWidthT, font.kAdjustKakatoL[kakatoAdjustment] + kMinWidthT));
                break;
            case 23:
                poly0.setPoint(1, pen2.getPoint(kMinWidthT, font.kAdjustKakatoR[kakatoAdjustment]));
                poly0.setPoint(2, pen2.getPoint(-kMinWidthT, font.kAdjustKakatoR[kakatoAdjustment] + kMinWidthT));
                break;
            case 24: // for T/H design
            case 32:
                if (x1 === x2) {
                    poly0.set(1, x2 + kMinWidthT, y2 + font.kMinWidthY);
                    poly0.set(2, x2 - kMinWidthT, y2 + font.kMinWidthY);
                }
                else {
                    poly0.set(1, x2 + kMinWidthT / sinrad, y2);
                    poly0.set(2, x2 - kMinWidthT / sinrad, y2);
                }
                break;
        }
        polygons.push(poly0);
        switch (a2) {
            case 24: { // for T design
                var poly = new pen_ts_1.Pen(x2, y2).getPolygon([
                    { x: 0, y: +font.kMinWidthY },
                    (x1 === x2) // ?????
                        ? { x: +kMinWidthT, y: -font.kMinWidthY * 3 }
                        : { x: +kMinWidthT * 0.5, y: -font.kMinWidthY * 4 },
                    { x: +kMinWidthT * 2, y: -font.kMinWidthY },
                    { x: +kMinWidthT * 2, y: +font.kMinWidthY },
                ]);
                polygons.push(poly);
                break;
            }
            case 13:
                if (kakatoAdjustment === 4) { // for new GTH box's left bottom corner
                    if (x1 === x2) {
                        var poly = new pen_ts_1.Pen(x2, y2).getPolygon([
                            { x: -kMinWidthT, y: -font.kMinWidthY * 3 },
                            { x: -kMinWidthT * 2, y: 0 },
                            { x: -font.kMinWidthY, y: +font.kMinWidthY * 5 },
                            { x: +kMinWidthT, y: +font.kMinWidthY },
                        ]);
                        polygons.push(poly);
                    }
                    else { // MUKI KANKEINASHI
                        var m = (x1 > x2 && y1 !== y2)
                            ? Math.floor((x1 - x2) / (y2 - y1) * 3)
                            : 0;
                        var poly = new pen_ts_1.Pen(x2 + m, y2).getPolygon([
                            { x: 0, y: -font.kMinWidthY * 5 },
                            { x: -kMinWidthT * 2, y: 0 },
                            { x: -font.kMinWidthY, y: +font.kMinWidthY * 5 },
                            { x: +kMinWidthT, y: +font.kMinWidthY },
                            { x: 0, y: 0 },
                        ]);
                        polygons.push(poly);
                    }
                }
                break;
        }
        switch (a1) {
            case 22:
            case 27: {
                // box's right top corner
                // SHIKAKU MIGIUE UROKO NANAME DEMO MASSUGU MUKI
                var poly = new pen_ts_1.Pen(x1, y1).getPolygon([
                    { x: -kMinWidthT, y: -font.kMinWidthY },
                    { x: 0, y: -font.kMinWidthY - font.kWidth },
                    { x: +kMinWidthT + font.kWidth, y: +font.kMinWidthY },
                ].concat((x1 === x2)
                    ? [
                        { x: +kMinWidthT, y: +kMinWidthT },
                        { x: -kMinWidthT, y: 0 },
                    ]
                    : (a1 === 27)
                        ? [
                            { x: +kMinWidthT, y: +kMinWidthT - 1 },
                            { x: 0, y: +kMinWidthT + 2 },
                            { x: 0, y: 0 },
                        ]
                        : [
                            { x: +kMinWidthT, y: +kMinWidthT - 1 },
                            { x: -kMinWidthT, y: +kMinWidthT + 4 },
                        ]));
                polygons.push(poly);
                break;
            }
            case 0: { // beginning of the stroke
                var poly = pen1.getPolygon([
                    { x: kMinWidthT, y: font.kMinWidthY * 0.5 },
                    { x: kMinWidthT + kMinWidthT * 0.5, y: font.kMinWidthY * 0.5 + font.kMinWidthY },
                    { x: kMinWidthT - 2, y: font.kMinWidthY * 0.5 + font.kMinWidthY * 2 + 1 },
                ]);
                if (x1 !== x2) { // ?????
                    poly.set(2, x1 + (kMinWidthT - 2) * sinrad + (font.kMinWidthY * 0.5 + font.kMinWidthY * 2) * cosrad, y1 + (kMinWidthT + 1) * -cosrad + (font.kMinWidthY * 0.5 + font.kMinWidthY * 2) * sinrad); // ?????
                }
                polygons.push(poly);
                break;
            }
        }
        if (x1 === x2 && a2 === 1 || a1 === 6 && (a2 === 0 || x1 !== x2 && a2 === 5)) {
            // KAGI NO YOKO BOU NO SAIGO NO MARU ... no need only used at 1st=yoko
            var poly = new polygon_ts_1.Polygon();
            if (font.kUseCurve) {
                poly.pushPoint(pen2.getPoint(kMinWidthT, 0));
                poly.push(x2 - cosrad * kMinWidthT * 0.9 + -sinrad * -kMinWidthT * 0.9, // typo? (- cosrad should be + cosrad)
                y2 + sinrad * kMinWidthT * 0.9 + cosrad * -kMinWidthT * 0.9, true);
                poly.pushPoint(pen2.getPoint(0, kMinWidthT));
                poly.pushPoint(pen2.getPoint(-kMinWidthT * 0.9, kMinWidthT * 0.9, true));
                poly.pushPoint(pen2.getPoint(-kMinWidthT, 0));
            }
            else {
                var r = (x1 === x2 && (a1 === 6 && a2 === 0 || a2 === 1))
                    ? 0.6
                    : 0.8; // ?????
                poly.pushPoint(pen2.getPoint(kMinWidthT, 0));
                poly.pushPoint(pen2.getPoint(kMinWidthT * 0.6, kMinWidthT * r));
                poly.pushPoint(pen2.getPoint(0, kMinWidthT));
                poly.pushPoint(pen2.getPoint(-kMinWidthT * 0.6, kMinWidthT * r));
                poly.pushPoint(pen2.getPoint(-kMinWidthT, 0));
            }
            if (x1 === x2 && (a1 === 6 && a2 === 0 || a2 === 1)) {
                // for backward compatibility
                poly.reverse();
            }
            // poly.reverse(); // for fill-rule
            polygons.push(poly);
            if (x1 !== x2 && a1 === 6 && a2 === 5) {
                // KAGI NO YOKO BOU NO HANE
                var haneLength = font.kWidth * 5;
                var rv = x1 < x2 ? 1 : -1;
                var poly_2 = pen2.getPolygon([
                    { x: rv * (kMinWidthT - 1), y: 0 },
                    { x: rv * (kMinWidthT + haneLength), y: 2 },
                    { x: rv * (kMinWidthT + haneLength), y: 0 },
                    { x: kMinWidthT - 1, y: -kMinWidthT }, // rv ?????
                ]);
                polygons.push(poly_2);
            }
        }
    }
    else if (y1 === y2 && a1 === 6) {
        // if it is YOKO stroke, use x-axis
        // if it is KAGI's YOKO stroke, get bold
        // x1 !== x2 && y1 === y2 && a1 === 6
        var pen1_r = new pen_ts_1.Pen(x1, y1);
        var pen2_r = new pen_ts_1.Pen(x2, y2);
        var poly0 = new polygon_ts_1.Polygon([
            pen1_r.getPoint(0, -kMinWidthT),
            pen2_r.getPoint(0, -kMinWidthT),
            pen2_r.getPoint(0, +kMinWidthT),
            pen1_r.getPoint(0, +kMinWidthT),
        ]);
        polygons.push(poly0);
        switch (a2) {
            case 1:
            case 0:
            case 5: { // no need a2=1
                // KAGI NO YOKO BOU NO SAIGO NO MARU
                var pen2 = new pen_ts_1.Pen(x2, y2);
                if (x1 > x2) {
                    pen2.setMatrix2(-1, 0);
                }
                var r = 0.6;
                var poly = pen2.getPolygon((font.kUseCurve)
                    ? [
                        { x: 0, y: -kMinWidthT },
                        { x: +kMinWidthT * 0.9, y: -kMinWidthT * 0.9, off: true },
                        { x: +kMinWidthT, y: 0 },
                        { x: +kMinWidthT * 0.9, y: +kMinWidthT * 0.9, off: true },
                        { x: 0, y: +kMinWidthT },
                    ]
                    : [
                        { x: 0, y: -kMinWidthT },
                        { x: +kMinWidthT * r, y: -kMinWidthT * 0.6 },
                        { x: +kMinWidthT, y: 0 },
                        { x: +kMinWidthT * r, y: +kMinWidthT * 0.6 },
                        { x: 0, y: +kMinWidthT },
                    ]);
                if (x1 >= x2) {
                    poly.reverse();
                }
                polygons.push(poly);
                if (a2 === 5) {
                    var haneLength = font.kWidth * (4 * (1 - opt1 / font.kAdjustMageStep) + 1);
                    // KAGI NO YOKO BOU NO HANE
                    var rv = x1 < x2 ? 1 : -1;
                    var poly_3 = pen2.getPolygon([
                        // { x: 0, y: rv * (-kMinWidthT + 1) },
                        { x: 0, y: rv * -kMinWidthT },
                        { x: 2, y: rv * (-kMinWidthT - haneLength) },
                        { x: 0, y: rv * (-kMinWidthT - haneLength) },
                        // { x: -kMinWidthT, y: rv * (-kMinWidthT + 1) },
                        { x: -kMinWidthT, y: rv * -kMinWidthT },
                    ]);
                    // poly2.reverse(); // for fill-rule
                    polygons.push(poly_3);
                }
                break;
            }
        }
    }
    else {
        // for others, use x-axis
        // ASAI KAUDO
        var _b = (y1 === y2)
            ? [1, 0] // ?????
            : (0, util_ts_1.normalize)([x2 - x1, y2 - y1]), cosrad = _b[0], sinrad = _b[1];
        // always same
        var pen1 = new pen_ts_1.Pen(x1, y1);
        var pen2 = new pen_ts_1.Pen(x2, y2);
        // if (y1 !== y2) { // ?????
        // 	pen1.setRight(x2, y2);
        // 	pen2.setLeft(x1, y1);
        // }
        pen1.setMatrix2(cosrad, sinrad);
        pen2.setMatrix2(cosrad, sinrad);
        var poly = new polygon_ts_1.Polygon([
            pen1.getPoint(0, -font.kMinWidthY),
            pen2.getPoint(0, -font.kMinWidthY),
            pen2.getPoint(0, font.kMinWidthY),
            pen1.getPoint(0, font.kMinWidthY),
        ]);
        polygons.push(poly);
        switch (a2) {
            // UROKO
            case 0: {
                var urokoScale = (font.kMinWidthU / font.kMinWidthY - 1.0) / 4.0 + 1.0;
                var poly2 = pen2.getPolygon([
                    { x: 0, y: -font.kMinWidthY },
                    { x: -font.kAdjustUrokoX[urokoAdjustment] * urokoScale, y: 0 },
                ]);
                poly2.push(x2 - (cosrad - sinrad) * font.kAdjustUrokoX[urokoAdjustment] * urokoScale / 2, y2 - (sinrad + cosrad) * font.kAdjustUrokoY[urokoAdjustment] * urokoScale);
                polygons.push(poly2);
                break;
            }
        }
    }
}
