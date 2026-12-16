"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.Polygons = void 0;
/**
 * Represents a rendered glyph.
 *
 * A glyph is represented as a series of {@link Polygon} instances.
 * The contained {@link Polygon}'s can be accessed by the {@link array} property.
 */
var Polygons = /** @class */ (function () {
    function Polygons() {
        // property
        this.array = [];
    }
    // method
    /** Clears the content. */
    Polygons.prototype.clear = function () {
        this.array = [];
    };
    /**
     * Appends a new {@link Polygon} to the end of the array.
     * Does nothing if `polygon` is not a valid polygon.
     * @param polygon - A {@link Polygon} instance to be appended.
     */
    Polygons.prototype.push = function (polygon) {
        // only a simple check
        var minx = 200;
        var maxx = 0;
        var miny = 200;
        var maxy = 0;
        if (polygon.length < 3) {
            return;
        }
        polygon.floor();
        for (var _i = 0, _a = polygon.array; _i < _a.length; _i++) {
            var _b = _a[_i], x = _b.x, y = _b.y;
            if (x < minx) {
                minx = x;
            }
            if (x > maxx) {
                maxx = x;
            }
            if (y < miny) {
                miny = y;
            }
            if (y > maxy) {
                maxy = y;
            }
            if (isNaN(x) || isNaN(y)) {
                return;
            }
        }
        if (minx !== maxx && miny !== maxy) {
            this.array.push(polygon);
        }
    };
    /**
     * Reverses the vertex order of any contour whose signed area does not match
     * the requested {@link WindingDirection}, so all contours share a single
     * winding orientation.
     *
     * KAGE assembles each stroke as an independent closed polygon and pushes it
     * onto {@link array} without normalizing winding. This is invisible in
     * environments that fill with `evenodd` rules, but produces white-out
     * artefacts at stroke intersections under non-zero filling — which is the
     * default for both SVG `<path>` (when no `fill-rule` is set) and TrueType
     * `glyf`. Calling this method before passing the polygons to such a
     * renderer ensures overlapping strokes render as a single filled shape.
     *
     * @param direction - Target winding direction. Defaults to `"cw"`, which
     * matches the convention used by TrueType `glyf` outer contours when the
     * coordinates are flipped to a y-up system. Use `"ccw"` for renderers that
     * follow the SVG / KAGE-internal y-down convention.
     *
     * @example
     * Preparing polygons for a TrueType `glyf` writer (y-up):
     * ```ts
     * const polygons = new Polygons();
     * kage.makeGlyph(polygons, "u9f8d");
     * polygons.normalizeWinding("ccw"); // KAGE-internal y-down "ccw"
     *                                   // → glyf y-up "cw" outer contours
     * ```
     *
     * @example
     * Producing an SVG `<path>` with non-zero filling:
     * ```ts
     * polygons.normalizeWinding();
     * const svg = polygons.generateSVG(true);
     * ```
     */
    Polygons.prototype.normalizeWinding = function (direction) {
        if (direction === void 0) { direction = "cw"; }
        for (var _i = 0, _a = this.array; _i < _a.length; _i++) {
            var polygon = _a[_i];
            var area = signedArea(polygon);
            // Empty / degenerate polygons (area === 0) are left untouched —
            // reversing them has no observable effect.
            if (area === 0)
                continue;
            // KAGE uses a y-axis-down coordinate system (see signedArea).
            var isCw = area > 0;
            var wantCw = direction === "cw";
            if (isCw !== wantCw)
                polygon.reverse();
        }
    };
    /**
     * Generates a string in SVG format that represents the rendered glyph.
     * @param curve - Set to true to use the `<path />` format, or set to false to
     * use the `<polygon />` format. Must be set to true if the glyph was rendered
     * with `kage.kFont.kUseCurve = true`. Defaults to false (the `<polygon />` format
     * is used).
     * @returns The string representation of the rendered glyph in SVG format.
     */
    Polygons.prototype.generateSVG = function (curve) {
        var buffer = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            + 'version="1.1" baseProfile="full" viewBox="0 0 200 200" width="200" height="200">\n';
        if (curve) {
            for (var _i = 0, _a = this.array; _i < _a.length; _i++) {
                var array = _a[_i].array;
                var mode = "L";
                buffer += '<path d="';
                for (var j = 0; j < array.length; j++) {
                    if (j === 0) {
                        buffer += "M ";
                    }
                    else if (array[j].off) {
                        buffer += "Q ";
                        mode = "Q";
                    }
                    else if (mode === "Q" && !array[j - 1].off) {
                        buffer += "L ";
                    }
                    else if (mode === "L" && j === 1) {
                        buffer += "L ";
                    }
                    buffer += "".concat(array[j].x, ",").concat(array[j].y, " ");
                }
                buffer += 'Z" fill="black" />\n';
            }
        }
        else {
            buffer += '<g fill="black">\n';
            buffer += this.array.map(function (_a) {
                var array = _a.array;
                return "<polygon points=\"".concat(array.map(function (_a) {
                    var x = _a.x, y = _a.y;
                    return "".concat(x, ",").concat(y, " ");
                }).join(""), "\" />\n");
            }).join("");
            buffer += "</g>\n";
        }
        buffer += "</svg>\n";
        return buffer;
    };
    /**
     * Generates a string in EPS format that represents the rendered glyph.
     * @returns The string representation of the rendered glyph in EPS format.
     */
    Polygons.prototype.generateEPS = function () {
        var buffer = "";
        buffer += "%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 -208 1024 816\n%%Pages: 0\n%%Title: Kanji glyph\n%%Creator: GlyphWiki powered by KAGE system\n%%CreationDate: ".concat(new Date().toString(), "\n%%EndComments\n%%EndProlog\n");
        for (var _i = 0, _a = this.array; _i < _a.length; _i++) {
            var array = _a[_i].array;
            for (var j = 0; j < array.length; j++) {
                buffer += "".concat(array[j].x * 5, " ").concat(1000 - array[j].y * 5 - 200, " ");
                if (j === 0) {
                    buffer += "newpath\nmoveto\n";
                }
                else {
                    buffer += "lineto\n";
                }
            }
            buffer += "closepath\nfill\n";
        }
        buffer += "%%EOF\n";
        return buffer;
    };
    return Polygons;
}());
exports.Polygons = Polygons;
Symbol.iterator;
(function () {
    if (typeof Symbol !== "undefined" && Symbol.iterator) {
        Polygons.prototype[Symbol.iterator] = function () {
            return this.array[Symbol.iterator]();
        };
    }
})();
/**
 * Twice the signed area of a polygon, computed via the shoelace formula on the
 * on-curve / off-curve vertex sequence. Off-curve points are included as if
 * they were on-curve; this is sufficient for orientation detection (the sign
 * of the result is unchanged by treating control points as polygon vertices)
 * and avoids depending on the curve flattening machinery.
 *
 * In KAGE's y-axis-down coordinate system:
 *   - positive result → clockwise vertex order
 *   - negative result → counter-clockwise vertex order
 *   - zero result     → degenerate polygon (collinear or empty)
 */
function signedArea(polygon) {
    var pts = polygon.array;
    var n = pts.length;
    if (n < 3)
        return 0;
    var s = 0;
    for (var i = 0; i < n; i++) {
        var a = pts[i];
        var b = pts[(i + 1) % n];
        s += (b.x - a.x) * (b.y + a.y);
    }
    return s;
}
