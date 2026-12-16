"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.dfTransform = dfTransform;
var util_ts_1 = require("../../util.js");
var shotai_ts_1 = require("../shotai.js");
var cd_ts_1 = require("./cd.js");
function selectPolygonsRect(polygons, x1, y1, x2, y2) {
    return polygons.array.filter(function (polygon) { return (polygon.array.every(function (_a) {
        var x = _a.x, y = _a.y;
        return x1 <= x && x <= x2 && y1 <= y && y <= y2;
    })); });
}
/** @internal */
function dfTransform(polygons, x1, y1, x2, y2, a2_100, a3_100, a2_opt, a3_opt) {
    if (a2_100 === 98 && a2_opt === 0) {
        var dx = x1 + x2, dy = 0;
        for (var _i = 0, _a = selectPolygonsRect(polygons, x1, y1, x2, y2); _i < _a.length; _i++) {
            var polygon = _a[_i];
            polygon.reflectX().translate(dx, dy).floor();
        }
    }
    else if (a2_100 === 97 && a2_opt === 0) {
        var dx = 0, dy = y1 + y2;
        for (var _b = 0, _c = selectPolygonsRect(polygons, x1, y1, x2, y2); _b < _c.length; _b++) {
            var polygon = _c[_b];
            polygon.reflectY().translate(dx, dy).floor();
        }
    }
    else if (a2_100 === 99 && a2_opt === 0) {
        if (a3_100 === 1 && a3_opt === 0) {
            var dx = x1 + y2, dy = y1 - x1;
            for (var _d = 0, _e = selectPolygonsRect(polygons, x1, y1, x2, y2); _d < _e.length; _d++) {
                var polygon = _e[_d];
                // polygon.translate(-x1, -y2).rotate90().translate(x1, y1);
                polygon.rotate90().translate(dx, dy).floor();
            }
        }
        else if (a3_100 === 2 && a3_opt === 0) {
            var dx = x1 + x2, dy = y1 + y2;
            for (var _f = 0, _g = selectPolygonsRect(polygons, x1, y1, x2, y2); _f < _g.length; _f++) {
                var polygon = _g[_f];
                polygon.rotate180().translate(dx, dy).floor();
            }
        }
        else if (a3_100 === 3 && a3_opt === 0) {
            var dx = x1 - y1, dy = y2 + x1;
            for (var _h = 0, _j = selectPolygonsRect(polygons, x1, y1, x2, y2); _h < _j.length; _h++) {
                var polygon = _j[_h];
                // polygon.translate(-x1, -y1).rotate270().translate(x1, y2);
                polygon.rotate270().translate(dx, dy).floor();
            }
        }
    }
}
function dfDrawFont(font, polygons, _a) {
    var _b = _a.stroke, a1_100 = _b.a1_100, a2_100 = _b.a2_100, a2_opt = _b.a2_opt, a2_opt_1 = _b.a2_opt_1, a2_opt_2 = _b.a2_opt_2, a2_opt_3 = _b.a2_opt_3, a3_100 = _b.a3_100, a3_opt = _b.a3_opt, a3_opt_1 = _b.a3_opt_1, a3_opt_2 = _b.a3_opt_2, x1 = _b.x1, y1 = _b.y1, x2 = _b.x2, y2 = _b.y2, x3 = _b.x3, y3 = _b.y3, x4 = _b.x4, y4 = _b.y4, kirikuchiAdjustment = _a.kirikuchiAdjustment, tateAdjustment = _a.tateAdjustment, haneAdjustment = _a.haneAdjustment, urokoAdjustment = _a.urokoAdjustment, kakatoAdjustment = _a.kakatoAdjustment, mageAdjustment = _a.mageAdjustment;
    switch (a1_100) { // ... no need to divide
        case 0:
            dfTransform(polygons, x1, y1, x2, y2, a2_100, a3_100, a2_opt, a3_opt);
            break;
        case 1: {
            if (a3_100 === 4) {
                var _c = (x1 === x2 && y1 === y2)
                    ? [0, font.kMage] // ?????
                    : (0, util_ts_1.normalize)([x1 - x2, y1 - y2], font.kMage), dx1 = _c[0], dy1 = _c[1];
                var tx1 = x2 + dx1;
                var ty1 = y2 + dy1;
                (0, cd_ts_1.cdDrawLine)(font, polygons, x1, y1, tx1, ty1, a2_100 + a2_opt_1 * 100, 1, tateAdjustment, 0, 0);
                (0, cd_ts_1.cdDrawCurve)(font, polygons, tx1, ty1, x2, y2, x2 - font.kMage * (((font.kAdjustTateStep + 4) - tateAdjustment) / (font.kAdjustTateStep + 4)), y2, 1, 14, tateAdjustment % 10, haneAdjustment, Math.floor(tateAdjustment / 10), a3_opt_2);
            }
            else {
                (0, cd_ts_1.cdDrawLine)(font, polygons, x1, y1, x2, y2, a2_100 + a2_opt_1 * 100, a3_100, tateAdjustment, urokoAdjustment, kakatoAdjustment);
            }
            break;
        }
        case 2: {
            // case 12: // ... no need
            if (a3_100 === 4) {
                var _d = (x2 === x3)
                    ? [0, -font.kMage] // ?????
                    : (y2 === y3)
                        ? [-font.kMage, 0] // ?????
                        : (0, util_ts_1.normalize)([x2 - x3, y2 - y3], font.kMage), dx1 = _d[0], dy1 = _d[1];
                var tx1 = x3 + dx1;
                var ty1 = y3 + dy1;
                (0, cd_ts_1.cdDrawCurve)(font, polygons, x1, y1, x2, y2, tx1, ty1, a2_100 + kirikuchiAdjustment * 100, 0, a2_opt_2, 0, a2_opt_3, 0);
                (0, cd_ts_1.cdDrawCurve)(font, polygons, tx1, ty1, x3, y3, x3 - font.kMage, y3, 2, 14, a2_opt_2, haneAdjustment, 0, a3_opt_2);
            }
            else {
                (0, cd_ts_1.cdDrawCurve)(font, polygons, x1, y1, x2, y2, x3, y3, a2_100 + kirikuchiAdjustment * 100, (a3_100 === 5 && a3_opt === 0) ? 15 : a3_100, a2_opt_2, a3_opt_1, a2_opt_3, a3_opt_2);
            }
            break;
        }
        case 3: {
            var _e = (x1 === x2 && y1 === y2)
                ? [0, font.kMage] // ?????
                : (0, util_ts_1.normalize)([x1 - x2, y1 - y2], font.kMage), dx1 = _e[0], dy1 = _e[1];
            var tx1 = x2 + dx1;
            var ty1 = y2 + dy1;
            var _f = (x2 === x3 && y2 === y3)
                ? [0, -font.kMage] // ?????
                : (0, util_ts_1.normalize)([x3 - x2, y3 - y2], font.kMage), dx2 = _f[0], dy2 = _f[1];
            var tx2 = x2 + dx2;
            var ty2 = y2 + dy2;
            (0, cd_ts_1.cdDrawLine)(font, polygons, x1, y1, tx1, ty1, a2_100 + a2_opt_1 * 100, 1, tateAdjustment, 0, 0);
            (0, cd_ts_1.cdDrawCurve)(font, polygons, tx1, ty1, x2, y2, tx2, ty2, 1, 1, 0, 0, tateAdjustment, mageAdjustment);
            if (!(a3_100 === 5 && a3_opt_1 === 0 && !((x2 < x3 && x3 - tx2 > 0) || (x2 > x3 && tx2 - x3 > 0)))) { // for closer position
                var opt2 = (a3_100 === 5 && a3_opt_1 === 0) ? 0 : a3_opt_1 + mageAdjustment * 10;
                (0, cd_ts_1.cdDrawLine)(font, polygons, tx2, ty2, x3, y3, 6, a3_100, mageAdjustment, opt2, opt2); // bolder by force
            }
            break;
        }
        case 12: {
            (0, cd_ts_1.cdDrawCurve)(font, polygons, x1, y1, x2, y2, x3, y3, a2_100 + a2_opt_1 * 100, 1, a2_opt_2, 0, a2_opt_3, 0);
            (0, cd_ts_1.cdDrawLine)(font, polygons, x3, y3, x4, y4, 6, a3_100, 0, a3_opt, a3_opt);
            break;
        }
        case 4: {
            var rate = (0, util_ts_1.hypot)(x3 - x2, y3 - y2) / 120 * 6;
            if (rate > 6) {
                rate = 6;
            }
            var _g = (x1 === x2 && y1 === y2)
                ? [0, font.kMage * rate] // ?????
                : (0, util_ts_1.normalize)([x1 - x2, y1 - y2], font.kMage * rate), dx1 = _g[0], dy1 = _g[1];
            var tx1 = x2 + dx1;
            var ty1 = y2 + dy1;
            var _h = (x2 === x3 && y2 === y3)
                ? [0, -font.kMage * rate] // ?????
                : (0, util_ts_1.normalize)([x3 - x2, y3 - y2], font.kMage * rate), dx2 = _h[0], dy2 = _h[1];
            var tx2 = x2 + dx2;
            var ty2 = y2 + dy2;
            (0, cd_ts_1.cdDrawLine)(font, polygons, x1, y1, tx1, ty1, a2_100 + a2_opt_1 * 100, 1, a2_opt_2 + a2_opt_3 * 10, 0, 0);
            (0, cd_ts_1.cdDrawCurve)(font, polygons, tx1, ty1, x2, y2, tx2, ty2, 1, 1, 0, 0, 0, 0);
            if (!(a3_100 === 5 && a3_opt === 0 && x3 - tx2 <= 0)) { // for closer position
                (0, cd_ts_1.cdDrawLine)(font, polygons, tx2, ty2, x3, y3, 6, a3_100, 0, a3_opt, a3_opt); // bolder by force
            }
            break;
        }
        case 6: {
            if (a3_100 === 4) {
                var _j = (x3 === x4)
                    ? [0, -font.kMage] // ?????
                    : (y3 === y4)
                        ? [-font.kMage, 0] // ?????
                        : (0, util_ts_1.normalize)([x3 - x4, y3 - y4], font.kMage), dx1 = _j[0], dy1 = _j[1];
                var tx1 = x4 + dx1;
                var ty1 = y4 + dy1;
                (0, cd_ts_1.cdDrawBezier)(font, polygons, x1, y1, x2, y2, x3, y3, tx1, ty1, a2_100 + a2_opt_1 * 100, 1, a2_opt_2, 0, a2_opt_3, 0);
                (0, cd_ts_1.cdDrawCurve)(font, polygons, tx1, ty1, x4, y4, x4 - font.kMage, y4, 1, 14, 0, haneAdjustment, 0, a3_opt_2);
            }
            else {
                (0, cd_ts_1.cdDrawBezier)(font, polygons, x1, y1, x2, y2, x3, y3, x4, y4, a2_100 + a2_opt_1 * 100, (a3_100 === 5 && a3_opt === 0) ? 15 : a3_100, a2_opt_2, a3_opt_1, a2_opt_3, a3_opt_2);
            }
            break;
        }
        case 7: {
            (0, cd_ts_1.cdDrawLine)(font, polygons, x1, y1, x2, y2, a2_100 + a2_opt_1 * 100, 1, tateAdjustment, 0, 0);
            (0, cd_ts_1.cdDrawCurve)(font, polygons, x2, y2, x3, y3, x4, y4, 1, a3_100, tateAdjustment % 10, a3_opt_1, Math.floor(tateAdjustment / 10), a3_opt_2);
            break;
        }
        case 9: // may not be exist ... no need
            // kageCanvas[y1][x1] = 0;
            // kageCanvas[y2][x2] = 0;
            break;
        default:
            break;
    }
}
/** Mincho-style font (明朝体). */
var Mincho = /** @class */ (function () {
    function Mincho() {
        this.shotai = shotai_ts_1.KShotai.kMincho;
        /**
         * Precision for polygon approximation of curving strokes.
         * It must be a positive divisor of 1000. A smaller `kRate` will result in
         * smoother curves approximated with a larger number of points (roughly
         * 2 × 1000 / `kRate` per curve stroke).
         */
        this.kRate = 100; // must divide 1000
        this.setSize();
    }
    Mincho.prototype.setSize = function (size) {
        if (size === 1) {
            this.kMinWidthY = 1.2;
            this.kMinWidthT = 3.6;
            this.kWidth = 3;
            this.kKakato = 1.8;
            this.kL2RDfatten = 1.1;
            this.kMage = 6;
            this.kUseCurve = false;
            this.kAdjustKakatoL = [8, 5, 3, 1, 0];
            this.kAdjustKakatoR = [4, 3, 2, 1];
            this.kAdjustKakatoRangeX = 12;
            this.kAdjustKakatoRangeY = [1, 11, 14, 18];
            this.kAdjustKakatoStep = 3;
            this.kAdjustUrokoX = [14, 12, 9, 7];
            this.kAdjustUrokoY = [7, 6, 5, 4];
            this.kAdjustUrokoLength = [13, 21, 30];
            this.kAdjustUrokoLengthStep = 3;
            this.kAdjustUrokoLine = [13, 15, 18];
        }
        else {
            this.kMinWidthY = 2;
            this.kMinWidthU = 2;
            this.kMinWidthT = 6;
            this.kWidth = 5;
            this.kKakato = 3;
            this.kL2RDfatten = 1.1;
            this.kMage = 10;
            this.kUseCurve = false;
            this.kAdjustKakatoL = [14, 9, 5, 2, 0];
            this.kAdjustKakatoR = [8, 6, 4, 2];
            this.kAdjustKakatoRangeX = 20;
            this.kAdjustKakatoRangeY = [1, 19, 24, 30];
            this.kAdjustKakatoStep = 3;
            this.kAdjustUrokoX = [24, 20, 16, 12];
            this.kAdjustUrokoY = [12, 11, 9, 8];
            this.kAdjustUrokoLength = [22, 36, 50];
            this.kAdjustUrokoLengthStep = 3;
            this.kAdjustUrokoLine = [22, 26, 30];
            this.kAdjustUroko2Step = 3;
            this.kAdjustUroko2Length = 40;
            this.kAdjustTateStep = 4;
            this.kAdjustMageStep = 5;
        }
    };
    /** @internal */
    Mincho.prototype.getDrawers = function (strokesArray) {
        var _this = this;
        return this.adjustStrokes(strokesArray).map(function (adjStroke) { return function (polygons) {
            dfDrawFont(_this, polygons, adjStroke);
        }; });
    };
    /** @internal */
    Mincho.prototype.adjustStrokes = function (strokesArray) {
        var adjustedStrokes = strokesArray.map(function (stroke) {
            var a2_opt_1 = stroke.a2_opt_1, a2_opt_2 = stroke.a2_opt_2, a2_opt_3 = stroke.a2_opt_3, a3_opt = stroke.a3_opt, a3_opt_1 = stroke.a3_opt_1, a3_opt_2 = stroke.a3_opt_2;
            return {
                stroke: stroke,
                // a2:
                // - 100s place: adjustKirikuchi (when 2:X32);
                // - 1000s place: adjustTate (when {1,3,7})
                kirikuchiAdjustment: a2_opt_1,
                tateAdjustment: a2_opt_2 + a2_opt_3 * 10,
                // a3:
                // - 100s place: adjustHane (when {1,2,6}::X04), adjustUroko/adjustUroko2 (when 1::X00),
                //               adjustKakato (when 1::X{13,23});
                // - 1000s place: adjustMage (when 3)
                haneAdjustment: a3_opt_1,
                urokoAdjustment: a3_opt,
                kakatoAdjustment: a3_opt,
                mageAdjustment: a3_opt_2,
            };
        });
        this.adjustHane(adjustedStrokes);
        this.adjustMage(adjustedStrokes);
        this.adjustTate(adjustedStrokes);
        this.adjustKakato(adjustedStrokes);
        this.adjustUroko(adjustedStrokes);
        this.adjustUroko2(adjustedStrokes);
        this.adjustKirikuchi(adjustedStrokes);
        return adjustedStrokes;
    };
    Mincho.prototype.adjustHane = function (adjStrokes) {
        var vertSegments = [];
        for (var _i = 0, adjStrokes_1 = adjStrokes; _i < adjStrokes_1.length; _i++) {
            var stroke = adjStrokes_1[_i].stroke;
            if (stroke.a1_100 === 1 && stroke.a1_opt === 0 && stroke.x1 === stroke.x2) {
                vertSegments.push({
                    stroke: stroke,
                    x: stroke.x1,
                    y1: stroke.y1,
                    y2: stroke.y2,
                });
            }
        }
        for (var _a = 0, adjStrokes_2 = adjStrokes; _a < adjStrokes_2.length; _a++) {
            var adjStroke = adjStrokes_2[_a];
            var stroke = adjStroke.stroke;
            if ((stroke.a1_100 === 1 || stroke.a1_100 === 2 || stroke.a1_100 === 6) && stroke.a1_opt === 0
                && stroke.a3_100 === 4 && stroke.a3_opt === 0) {
                var lpx = // lastPointX
                 void 0; // lastPointX
                var lpy = // lastPointY
                 void 0; // lastPointY
                if (stroke.a1_100 === 1) {
                    lpx = stroke.x2;
                    lpy = stroke.y2;
                }
                else if (stroke.a1_100 === 2) {
                    lpx = stroke.x3;
                    lpy = stroke.y3;
                }
                else {
                    lpx = stroke.x4;
                    lpy = stroke.y4;
                }
                var mn = Infinity; // mostNear
                if (lpx + 18 < 100) {
                    mn = lpx + 18;
                }
                for (var _b = 0, vertSegments_1 = vertSegments; _b < vertSegments_1.length; _b++) {
                    var _c = vertSegments_1[_b], stroke2 = _c.stroke, x = _c.x, y1 = _c.y1, y2 = _c.y2;
                    if (stroke !== stroke2
                        && lpx - x < 100 && x < lpx
                        && y1 <= lpy && y2 >= lpy) {
                        mn = Math.min(mn, lpx - x);
                    }
                }
                if (mn !== Infinity) {
                    adjStroke.haneAdjustment += 7 - Math.floor(mn / 15);
                }
            }
        }
        return adjStrokes;
    };
    Mincho.prototype.adjustMage = function (adjStrokes) {
        var horiSegments = [];
        for (var _i = 0, adjStrokes_3 = adjStrokes; _i < adjStrokes_3.length; _i++) {
            var adjStroke = adjStrokes_3[_i];
            var stroke = adjStroke.stroke;
            if (stroke.a1_100 === 1 && stroke.a1_opt === 0 && stroke.y1 === stroke.y2) {
                horiSegments.push({
                    stroke: stroke,
                    adjStroke: adjStroke,
                    isTarget: false,
                    y: stroke.y2,
                    x1: stroke.x1,
                    x2: stroke.x2,
                });
            }
            else if (stroke.a1_100 === 3 && stroke.a1_opt === 0 && stroke.y2 === stroke.y3) {
                horiSegments.push({
                    stroke: stroke,
                    adjStroke: adjStroke,
                    isTarget: true,
                    y: stroke.y2,
                    x1: stroke.x2,
                    x2: stroke.x3,
                });
            }
        }
        for (var _a = 0, horiSegments_1 = horiSegments; _a < horiSegments_1.length; _a++) {
            var _b = horiSegments_1[_a], adjStroke = _b.adjStroke, stroke = _b.stroke, isTarget = _b.isTarget, y = _b.y, x1 = _b.x1, x2 = _b.x2;
            if (isTarget) {
                for (var _c = 0, horiSegments_2 = horiSegments; _c < horiSegments_2.length; _c++) {
                    var _d = horiSegments_2[_c], stroke2 = _d.stroke, other_y = _d.y, other_x1 = _d.x1, other_x2 = _d.x2;
                    if (stroke !== stroke2
                        && !(x1 + 1 > other_x2 || x2 - 1 < other_x1)
                        && (0, util_ts_1.round)(Math.abs(y - other_y)) < this.kMinWidthT * this.kAdjustMageStep) {
                        adjStroke.mageAdjustment += this.kAdjustMageStep - Math.floor(Math.abs(y - other_y) / this.kMinWidthT);
                        if (adjStroke.mageAdjustment > this.kAdjustMageStep) {
                            adjStroke.mageAdjustment = this.kAdjustMageStep;
                        }
                    }
                }
            }
        }
        return adjStrokes;
    };
    Mincho.prototype.adjustTate = function (adjStrokes) {
        var vertSegments = [];
        for (var _i = 0, adjStrokes_4 = adjStrokes; _i < adjStrokes_4.length; _i++) {
            var adjStroke = adjStrokes_4[_i];
            var stroke = adjStroke.stroke;
            if ((stroke.a1_100 === 1 || stroke.a1_100 === 3 || stroke.a1_100 === 7) && stroke.a1_opt === 0 && stroke.x1 === stroke.x2) {
                vertSegments.push({
                    stroke: stroke,
                    adjStroke: adjStroke,
                    x: stroke.x1,
                    y1: stroke.y1,
                    y2: stroke.y2,
                });
            }
        }
        for (var _a = 0, vertSegments_2 = vertSegments; _a < vertSegments_2.length; _a++) {
            var _b = vertSegments_2[_a], adjStroke = _b.adjStroke, stroke = _b.stroke, x = _b.x, y1 = _b.y1, y2 = _b.y2;
            for (var _c = 0, vertSegments_3 = vertSegments; _c < vertSegments_3.length; _c++) {
                var _d = vertSegments_3[_c], stroke2 = _d.stroke, other_x = _d.x, other_y1 = _d.y1, other_y2 = _d.y2;
                if (stroke !== stroke2
                    && !(y1 + 1 > other_y2 || y2 - 1 < other_y1)
                    && (0, util_ts_1.round)(Math.abs(x - other_x)) < this.kMinWidthT * this.kAdjustTateStep) {
                    adjStroke.tateAdjustment += this.kAdjustTateStep - Math.floor(Math.abs(x - other_x) / this.kMinWidthT);
                    if (adjStroke.tateAdjustment > this.kAdjustTateStep
                        || adjStroke.tateAdjustment === this.kAdjustTateStep && (stroke.a2_opt_1 !== 0 || stroke.a2_100 !== 0)) {
                        adjStroke.tateAdjustment = this.kAdjustTateStep;
                    }
                }
            }
        }
        return adjStrokes;
    };
    Mincho.prototype.adjustKakato = function (adjStrokes) {
        var _this = this;
        var _loop_1 = function (adjStroke) {
            var stroke = adjStroke.stroke;
            if (stroke.a1_100 === 1 && stroke.a1_opt === 0
                && (stroke.a3_100 === 13 || stroke.a3_100 === 23) && stroke.a3_opt === 0) {
                var _loop_2 = function (k) {
                    if (adjStrokes.some(function (_a) {
                        var stroke2 = _a.stroke;
                        return stroke !== stroke2 &&
                            stroke2.isCrossBox(stroke.x2 - _this.kAdjustKakatoRangeX / 2, stroke.y2 + _this.kAdjustKakatoRangeY[k], stroke.x2 + _this.kAdjustKakatoRangeX / 2, stroke.y2 + _this.kAdjustKakatoRangeY[k + 1]);
                    })
                        || (0, util_ts_1.round)(stroke.y2 + this_1.kAdjustKakatoRangeY[k + 1]) > 200 // adjust for baseline
                        || (0, util_ts_1.round)(stroke.y2 - stroke.y1) < this_1.kAdjustKakatoRangeY[k + 1] // for thin box
                    ) {
                        adjStroke.kakatoAdjustment = 3 - k;
                        return "break";
                    }
                };
                for (var k = 0; k < this_1.kAdjustKakatoStep; k++) {
                    var state_1 = _loop_2(k);
                    if (state_1 === "break")
                        break;
                }
            }
        };
        var this_1 = this;
        for (var _i = 0, adjStrokes_5 = adjStrokes; _i < adjStrokes_5.length; _i++) {
            var adjStroke = adjStrokes_5[_i];
            _loop_1(adjStroke);
        }
        return adjStrokes;
    };
    Mincho.prototype.adjustUroko = function (adjStrokes) {
        var _loop_3 = function (adjStroke) {
            var stroke = adjStroke.stroke;
            if (stroke.a1_100 === 1 && stroke.a1_opt === 0
                && stroke.a3_100 === 0 && stroke.a3_opt === 0) { // no operation for TATE
                var _loop_4 = function (k) {
                    var _a = (stroke.y1 === stroke.y2) // YOKO
                        ? [1, 0] // ?????
                        : (stroke.x2 - stroke.x1 < 0)
                            ? (0, util_ts_1.normalize)([stroke.x1 - stroke.x2, stroke.y1 - stroke.y2]) // for backward compatibility...
                            : (0, util_ts_1.normalize)([stroke.x2 - stroke.x1, stroke.y2 - stroke.y1]), cosrad = _a[0], sinrad = _a[1];
                    var tx = stroke.x2 - this_2.kAdjustUrokoLine[k] * cosrad - 0.5 * sinrad; // typo? (sinrad should be -sinrad ?)
                    var ty = stroke.y2 - this_2.kAdjustUrokoLine[k] * sinrad - 0.5 * cosrad;
                    var tlen = (stroke.y1 === stroke.y2) // YOKO
                        ? stroke.x2 - stroke.x1 // should be Math.abs(...)?
                        : (0, util_ts_1.hypot)(stroke.y2 - stroke.y1, stroke.x2 - stroke.x1);
                    if ((0, util_ts_1.round)(tlen) < this_2.kAdjustUrokoLength[k]
                        || adjStrokes.some(function (_a) {
                            var stroke2 = _a.stroke;
                            return stroke !== stroke2 && stroke2.isCross(tx, ty, stroke.x2, stroke.y2);
                        })) {
                        adjStroke.urokoAdjustment = this_2.kAdjustUrokoLengthStep - k;
                        return "break";
                    }
                };
                for (var k = 0; k < this_2.kAdjustUrokoLengthStep; k++) {
                    var state_2 = _loop_4(k);
                    if (state_2 === "break")
                        break;
                }
            }
        };
        var this_2 = this;
        for (var _i = 0, adjStrokes_6 = adjStrokes; _i < adjStrokes_6.length; _i++) {
            var adjStroke = adjStrokes_6[_i];
            _loop_3(adjStroke);
        }
        return adjStrokes;
    };
    Mincho.prototype.adjustUroko2 = function (adjStrokes) {
        var horiSegments = [];
        for (var _i = 0, adjStrokes_7 = adjStrokes; _i < adjStrokes_7.length; _i++) {
            var adjStroke = adjStrokes_7[_i];
            var stroke = adjStroke.stroke;
            if (stroke.a1_100 === 1 && stroke.a1_opt === 0
                && stroke.y1 === stroke.y2) {
                horiSegments.push({
                    stroke: stroke,
                    adjStroke: adjStroke,
                    isTarget: stroke.a3_100 === 0 && stroke.a3_opt === 0 && adjStroke.urokoAdjustment === 0,
                    y: stroke.y1,
                    x1: stroke.x1,
                    x2: stroke.x2,
                });
            }
            else if (stroke.a1_100 === 3 && stroke.a1_opt === 0
                && stroke.y2 === stroke.y3) {
                horiSegments.push({
                    stroke: stroke,
                    adjStroke: adjStroke,
                    isTarget: false,
                    y: stroke.y2,
                    x1: stroke.x2,
                    x2: stroke.x3,
                });
            }
        }
        for (var _a = 0, horiSegments_3 = horiSegments; _a < horiSegments_3.length; _a++) {
            var _b = horiSegments_3[_a], adjStroke = _b.adjStroke, stroke = _b.stroke, isTarget = _b.isTarget, y = _b.y, x1 = _b.x1, x2 = _b.x2;
            if (isTarget) {
                var pressure = 0;
                for (var _c = 0, horiSegments_4 = horiSegments; _c < horiSegments_4.length; _c++) {
                    var _d = horiSegments_4[_c], stroke2 = _d.stroke, other_y = _d.y, other_x1 = _d.x1, other_x2 = _d.x2;
                    if (stroke !== stroke2
                        && !(x1 + 1 > other_x2 || x2 - 1 < other_x1)
                        && (0, util_ts_1.round)(Math.abs(y - other_y)) < this.kAdjustUroko2Length) {
                        pressure += Math.pow((this.kAdjustUroko2Length - Math.abs(y - other_y)), 1.1);
                    }
                }
                // const result = Math.min(Math.floor(pressure / this.kAdjustUroko2Length), this.kAdjustUroko2Step) * 100;
                // if (stroke.a3 < result) {
                adjStroke.urokoAdjustment = Math.min(Math.floor(pressure / this.kAdjustUroko2Length), this.kAdjustUroko2Step);
                // }
            }
        }
        return adjStrokes;
    };
    Mincho.prototype.adjustKirikuchi = function (adjStrokes) {
        var horiSegments = [];
        for (var _i = 0, adjStrokes_8 = adjStrokes; _i < adjStrokes_8.length; _i++) {
            var stroke = adjStrokes_8[_i].stroke;
            if (stroke.a1_100 === 1 && stroke.a1_opt === 0 && stroke.y1 === stroke.y2) {
                horiSegments.push({
                    y: stroke.y1,
                    x1: stroke.x1,
                    x2: stroke.x2,
                });
            }
        }
        var _loop_5 = function (adjStroke) {
            var stroke = adjStroke.stroke;
            if (stroke.a1_100 === 2 && stroke.a1_opt === 0
                && stroke.a2_100 === 32 && stroke.a2_opt === 0
                && stroke.x1 > stroke.x2 && stroke.y1 < stroke.y2
                && horiSegments.some(function (_a) {
                    var y = _a.y, x1 = _a.x1, x2 = _a.x2;
                    return ( // no need to skip when i == j
                    x1 < stroke.x1 && x2 > stroke.x1 && y === stroke.y1);
                })) {
                adjStroke.kirikuchiAdjustment = 1;
            }
        };
        for (var _a = 0, adjStrokes_9 = adjStrokes; _a < adjStrokes_9.length; _a++) {
            var adjStroke = adjStrokes_9[_a];
            _loop_5(adjStroke);
        }
        return adjStrokes;
    };
    return Mincho;
}());
exports.default = Mincho;
