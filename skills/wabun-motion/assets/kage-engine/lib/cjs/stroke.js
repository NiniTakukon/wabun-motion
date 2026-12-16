"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.Stroke = void 0;
exports.stretch = stretch;
var _2d_ts_1 = require("./2d.js");
function stretch(dp, sp, p, min, max) {
    var p1;
    var p2;
    var p3;
    var p4;
    if (p < sp + 100) {
        p1 = min;
        p3 = min;
        p2 = sp + 100;
        p4 = dp + 100;
    }
    else {
        p1 = sp + 100;
        p3 = dp + 100;
        p2 = max;
        p4 = max;
    }
    return Math.floor(((p - p1) / (p2 - p1)) * (p4 - p3) + p3);
}
/** @internal */
var Stroke = /** @class */ (function () {
    function Stroke(data) {
        this.a1_100 = data[0], this.a2_100 = data[1], this.a3_100 = data[2], this.x1 = data[3], this.y1 = data[4], this.x2 = data[5], this.y2 = data[6], this.x3 = data[7], this.y3 = data[8], this.x4 = data[9], this.y4 = data[10];
        this.a1_opt = Math.floor(this.a1_100 / 100);
        this.a1_100 %= 100;
        this.a2_opt = Math.floor(this.a2_100 / 100);
        this.a2_100 %= 100;
        this.a2_opt_1 = this.a2_opt % 10;
        this.a2_opt_2 = Math.floor(this.a2_opt / 10) % 10;
        this.a2_opt_3 = Math.floor(this.a2_opt / 100);
        this.a3_opt = Math.floor(this.a3_100 / 100);
        this.a3_100 %= 100;
        this.a3_opt_1 = this.a3_opt % 10;
        this.a3_opt_2 = Math.floor(this.a3_opt / 10);
    }
    Stroke.prototype.getControlSegments = function () {
        var res = [];
        var a1 = this.a1_opt === 0
            ? this.a1_100
            : 1; // ?????
        switch (a1) {
            case 0:
            case 8:
            case 9:
                break;
            case 6:
            case 7:
                res.unshift([this.x3, this.y3, this.x4, this.y4]);
            // falls through
            case 2:
            case 12:
            case 3:
            case 4:
                res.unshift([this.x2, this.y2, this.x3, this.y3]);
            // falls through
            default:
                res.unshift([this.x1, this.y1, this.x2, this.y2]);
        }
        return res;
    };
    Stroke.prototype.isCross = function (bx1, by1, bx2, by2) {
        return this.getControlSegments().some(function (_a) {
            var x1 = _a[0], y1 = _a[1], x2 = _a[2], y2 = _a[3];
            return ((0, _2d_ts_1.isCross)(x1, y1, x2, y2, bx1, by1, bx2, by2));
        });
    };
    Stroke.prototype.isCrossBox = function (bx1, by1, bx2, by2) {
        return this.getControlSegments().some(function (_a) {
            var x1 = _a[0], y1 = _a[1], x2 = _a[2], y2 = _a[3];
            return ((0, _2d_ts_1.isCrossBox)(x1, y1, x2, y2, bx1, by1, bx2, by2));
        });
    };
    Stroke.prototype.stretch = function (sx, sx2, sy, sy2, bminX, bmaxX, bminY, bmaxY) {
        this.x1 = stretch(sx, sx2, this.x1, bminX, bmaxX);
        this.y1 = stretch(sy, sy2, this.y1, bminY, bmaxY);
        this.x2 = stretch(sx, sx2, this.x2, bminX, bmaxX);
        this.y2 = stretch(sy, sy2, this.y2, bminY, bmaxY);
        if (!(this.a1_100 === 99 && this.a1_opt === 0)) { // always true
            this.x3 = stretch(sx, sx2, this.x3, bminX, bmaxX);
            this.y3 = stretch(sy, sy2, this.y3, bminY, bmaxY);
            this.x4 = stretch(sx, sx2, this.x4, bminX, bmaxX);
            this.y4 = stretch(sy, sy2, this.y4, bminY, bmaxY);
        }
    };
    Stroke.prototype.getBox = function () {
        var minX = Infinity;
        var minY = Infinity;
        var maxX = -Infinity;
        var maxY = -Infinity;
        var a1 = this.a1_opt === 0
            ? this.a1_100
            : 6; // ?????
        switch (a1) {
            default:
                minX = Math.min(minX, this.x4);
                maxX = Math.max(maxX, this.x4);
                minY = Math.min(minY, this.y4);
                maxY = Math.max(maxY, this.y4);
            // falls through
            case 2:
            case 3:
            case 4:
                minX = Math.min(minX, this.x3);
                maxX = Math.max(maxX, this.x3);
                minY = Math.min(minY, this.y3);
                maxY = Math.max(maxY, this.y3);
            // falls through
            case 1:
            case 99: // unnecessary?
                minX = Math.min(minX, this.x1, this.x2);
                maxX = Math.max(maxX, this.x1, this.x2);
                minY = Math.min(minY, this.y1, this.y2);
                maxY = Math.max(maxY, this.y1, this.y2);
            // falls through
            case 0:
        }
        return { minX: minX, maxX: maxX, minY: minY, maxY: maxY };
    };
    return Stroke;
}());
exports.Stroke = Stroke;
