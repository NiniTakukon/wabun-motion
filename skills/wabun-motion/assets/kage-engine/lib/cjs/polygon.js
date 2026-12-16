"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.Polygon = void 0;
/**
 * Represents a single contour of a rendered glyph.
 *
 * A contour that a Polygon represents is a closed curve made up of straight line
 * segments or quadratic Bézier curve segments. A Polygon is represented as a
 * series of {@link Point}'s, each of which is an on-curve point or an off-curve
 * point. Two consecutive on-curve points form a line segment. A sequence of
 * two on-curve points with an off-curve point in between forms a curve segment.
 * The last point and the first point of a Polygon form a line segment that closes
 * the loop (if the two points differ).
 */
var Polygon = /** @class */ (function () {
    function Polygon(param) {
        this._precision = 10;
        // property
        this._array = [];
        // initialize
        if (param) {
            if (typeof param === "number") {
                for (var i = 0; i < param; i++) {
                    this.push(0, 0, false);
                }
            }
            else {
                for (var _i = 0, param_1 = param; _i < param_1.length; _i++) {
                    var _a = param_1[_i], x = _a.x, y = _a.y, off = _a.off;
                    this.push(x, y, off);
                }
            }
        }
    }
    Object.defineProperty(Polygon.prototype, "array", {
        /**
         * A read-only array consisting of the points in this contour.
         *
         * Modifications to this array do NOT affect the contour;
         * use the {@link set} method to modify the contour.
         *
         * @example
         * ```ts
         * for (const point of polygon.array) {
         * 	// ...
         * }
         * ```
         *
         * Note that the coordinates of all points are computed each time this property
         * is accessed. If you need to access the array repeatedly, consider storing
         * the result in a variable to avoid redundant computation.
         * ```ts
         * // DO:
         * const array = polygon.array;
         * for (let i = 0; i < array.length; i++) {
         * 	const point = array[i];
         * 	// ...
         * }
         *
         * // DON'T:
         * for (let i = 0; i < polygon.array.length; i++) {
         * 	const point = polygon.array[i];
         * 	// ...
         * }
         * ```
         *
         * @see {@link Polygon.length} is faster if you only need the length.
         * @see {@link Polygon.get} is faster if you need just one element.
         */
        get: function () {
            var _this = this;
            return this._array.map(function (_, i) { return _this.get(i); });
        },
        enumerable: false,
        configurable: true
    });
    Object.defineProperty(Polygon.prototype, "length", {
        /** The number of points in this contour. */
        // Added by @kurgm
        get: function () {
            return this._array.length;
        },
        enumerable: false,
        configurable: true
    });
    // method
    /**
     * Appends a point to the end of its contour.
     * @param x - The x-coordinate of the appended point.
     * @param y - The y-coordinate of the appended point.
     * @param off - Whether the appended point is an off-curve point. Defaults to `false`.
     */
    Polygon.prototype.push = function (x, y, off) {
        if (off === void 0) { off = false; }
        this._array.push(this.createInternalPoint(x, y, off));
    };
    /**
     * Appends a point to the end of its contour.
     * @param point - The appended point.
     * @internal
     */
    // Added by @kurgm
    Polygon.prototype.pushPoint = function (point) {
        this.push(point.x, point.y, point.off);
    };
    /**
     * Modifies a point in its contour.
     * @param index - The index in the contour of the point to be modified.
     * @param x - The new x-coordinate of the point.
     * @param y - The new y-coordinate of the point.
     * @param off - Whether the new point is an off-curve point. Defaults to `false`.
     */
    Polygon.prototype.set = function (index, x, y, off) {
        if (off === void 0) { off = false; }
        this._array[index] = this.createInternalPoint(x, y, off);
    };
    /**
     * Modifies a point in its contour.
     * @param index - The index in the contour of the point to be modified.
     * @param point - A point of the new coordinate values. If `off` property is
     * omitted, the point is treated as an on-curve point.
     * @internal
     */
    // Added by @kurgm
    Polygon.prototype.setPoint = function (index, point) {
        this.set(index, point.x, point.y, point.off);
    };
    /**
     * Retrieves a point from its contour. Throws an error if the index is
     * out of bounds.
     * @param index - The index in the contour of the point to be retrieved.
     * @returns A read-only point object. Modifications made to the returned
     * object do NOT affect the values of the point in this Polygon's contour;
     * use the {@link set} method to modify the contour.
     * @example
     * ```ts
     * for (let i = 0; i < polygon.length; i++) {
     * 	const point = polygon.get(i);
     * 	// ...
     * }
     * ```
     */
    // Added by @kurgm
    Polygon.prototype.get = function (index) {
        var _a = this._array[index], x = _a.x, y = _a.y, off = _a.off;
        if (this._precision === 0) {
            return { x: x, y: y, off: off };
        }
        return {
            x: x / this._precision,
            y: y / this._precision,
            off: off,
        };
    };
    /**
     * Reverses the order of points in its contour.
     */
    Polygon.prototype.reverse = function () {
        this._array.reverse();
    };
    /**
     * Appends the points from the contour of another {@link Polygon} to the end of
     * this contour. The other Polygon is not mutated.
     * @param poly - The other {@link Polygon} to be appended.
     */
    Polygon.prototype.concat = function (poly) {
        if (this._precision !== poly._precision) {
            throw new TypeError("Cannot concat polygon's with different precisions");
        }
        this._array = this._array.concat(poly._array);
    };
    /**
     * Removes the first point from its contour. Does nothing if the contour is empty.
     */
    Polygon.prototype.shift = function () {
        this._array.shift();
    };
    /**
     * Inserts a new point at the beginning of its contour.
     * @param x - The x-coordinate of the inserted point.
     * @param y - The y-coordiante of the inserted point.
     * @param off - Whether the inserted point is an off-curve point. Defaults to `false`.
     */
    Polygon.prototype.unshift = function (x, y, off) {
        if (off === void 0) { off = false; }
        this._array.unshift(this.createInternalPoint(x, y, off));
    };
    /**
     * Creates a deep copy of this Polygon.
     * @returns A new {@link Polygon} instance.
     */
    // Added by @kurgm
    Polygon.prototype.clone = function () {
        return new Polygon(this.array);
    };
    Polygon.prototype.createInternalPoint = function (x, y, off) {
        if (off === void 0) { off = false; }
        if (this._precision === 0) {
            return { x: x, y: y, off: off };
        }
        return {
            x: x * this._precision,
            y: y * this._precision,
            off: off,
        };
    };
    /**
     * Translates the whole polygon by the given amount.
     * @param dx - The x-amount of translation.
     * @param dy - The y-amount of translation.
     * @returns This object (for chaining).
     * @internal
     */
    // Added by @kurgm
    Polygon.prototype.translate = function (dx, dy) {
        if (this._precision !== 0) {
            dx *= this._precision;
            dy *= this._precision;
        }
        for (var _i = 0, _a = this._array; _i < _a.length; _i++) {
            var point = _a[_i];
            point.x += dx;
            point.y += dy;
        }
        return this;
    };
    /**
     * Flips the sign of the x-coordinate of each point in the contour.
     * @returns This object (for chaining).
     * @internal
     */
    // Added by @kurgm
    Polygon.prototype.reflectX = function () {
        for (var _i = 0, _a = this._array; _i < _a.length; _i++) {
            var point = _a[_i];
            point.x *= -1;
        }
        return this;
    };
    /**
     * Flips the sign of the y-coordinate of each point in the contour.
     * @returns This object (for chaining).
     * @internal
     */
    // Added by @kurgm
    Polygon.prototype.reflectY = function () {
        for (var _i = 0, _a = this._array; _i < _a.length; _i++) {
            var point = _a[_i];
            point.y *= -1;
        }
        return this;
    };
    /**
     * Rotates the whole polygon by 90 degrees clockwise.
     * @returns This object (for chaining).
     * @internal
     */
    // Added by @kurgm
    Polygon.prototype.rotate90 = function () {
        for (var _i = 0, _a = this._array; _i < _a.length; _i++) {
            var point = _a[_i];
            var x = point.x, y = point.y;
            point.x = -y;
            point.y = x;
        }
        return this;
    };
    /**
     * Rotates the whole polygon by 180 degrees.
     * @returns This object (for chaining).
     * @internal
     */
    // Added by @kurgm
    Polygon.prototype.rotate180 = function () {
        for (var _i = 0, _a = this._array; _i < _a.length; _i++) {
            var point = _a[_i];
            point.x *= -1;
            point.y *= -1;
        }
        return this;
    };
    /**
     * Rotates the whole polygon by 270 degrees clockwise.
     * @returns This object (for chaining).
     * @internal
     */
    // Added by @kurgm
    Polygon.prototype.rotate270 = function () {
        for (var _i = 0, _a = this._array; _i < _a.length; _i++) {
            var point = _a[_i];
            var x = point.x, y = point.y;
            point.x = y;
            point.y = -x;
        }
        return this;
    };
    /**
     * @returns This object (for chaining).
     * @internal
     */
    // Added by @kurgm
    Polygon.prototype.floor = function () {
        if (this._precision === 0) {
            return this;
        }
        for (var _i = 0, _a = this._array; _i < _a.length; _i++) {
            var point = _a[_i];
            var x = point.x, y = point.y;
            point.x = Math.floor(x);
            point.y = Math.floor(y);
        }
        return this;
    };
    return Polygon;
}());
exports.Polygon = Polygon;
Symbol.iterator;
(function () {
    if (typeof Symbol !== "undefined" && Symbol.iterator) {
        Polygon.prototype[Symbol.iterator] = function () {
            var _this = this;
            var i = 0;
            return {
                next: function () {
                    if (i < _this._array.length) {
                        return {
                            done: false,
                            value: _this.get(i++),
                        };
                    }
                    return { done: true, value: undefined };
                },
            };
        };
    }
})();
