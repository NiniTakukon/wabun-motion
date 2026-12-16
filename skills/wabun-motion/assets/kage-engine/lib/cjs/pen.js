"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.Pen = void 0;
var polygon_ts_1 = require("./polygon.js");
var util_ts_1 = require("./util.js");
/**
 * Calculates global coordinates from local coordinates around a pen
 * based on its position and direction.
 * @internal
 */
var Pen = /** @class */ (function () {
    function Pen(x, y) {
        this.cos_theta = 1;
        this.sin_theta = 0;
        this.x = x;
        this.y = y;
    }
    Pen.prototype.setMatrix2 = function (cos_theta, sin_theta) {
        this.cos_theta = cos_theta;
        this.sin_theta = sin_theta;
        return this;
    };
    Pen.prototype.setLeft = function (otherX, otherY) {
        var _a = (0, util_ts_1.normalize)([otherX - this.x, otherY - this.y]), dx = _a[0], dy = _a[1];
        // Given: rotate(theta)((-1, 0)) = (dx, dy)
        // Determine: (cos theta, sin theta) = rotate(theta)((1, 0))
        // = (-dx, -dy)
        this.setMatrix2(-dx, -dy);
        return this;
    };
    Pen.prototype.setRight = function (otherX, otherY) {
        var _a = (0, util_ts_1.normalize)([otherX - this.x, otherY - this.y]), dx = _a[0], dy = _a[1];
        this.setMatrix2(dx, dy);
        return this;
    };
    Pen.prototype.setUp = function (otherX, otherY) {
        var _a = (0, util_ts_1.normalize)([otherX - this.x, otherY - this.y]), dx = _a[0], dy = _a[1];
        // Given: rotate(theta)((0, -1)) = (dx, dy)
        // Determine: (cos theta, sin theta) = rotate(theta)((1, 0))
        // = (-dy, dx)
        this.setMatrix2(-dy, dx);
        return this;
    };
    Pen.prototype.setDown = function (otherX, otherY) {
        var _a = (0, util_ts_1.normalize)([otherX - this.x, otherY - this.y]), dx = _a[0], dy = _a[1];
        this.setMatrix2(dy, -dx);
        return this;
    };
    Pen.prototype.move = function (localDx, localDy) {
        var _a;
        (_a = this.getPoint(localDx, localDy), this.x = _a.x, this.y = _a.y);
        return this;
    };
    Pen.prototype.getPoint = function (localX, localY, off) {
        if (off === void 0) { off = false; }
        return {
            x: this.x + this.cos_theta * localX + -this.sin_theta * localY,
            y: this.y + this.sin_theta * localX + this.cos_theta * localY,
            off: off,
        };
    };
    Pen.prototype.getPolygon = function (localPoints) {
        var _this = this;
        return new polygon_ts_1.Polygon(localPoints.map(function (_a) {
            var x = _a.x, y = _a.y, off = _a.off;
            return _this.getPoint(x, y, off);
        }));
    };
    return Pen;
}());
exports.Pen = Pen;
