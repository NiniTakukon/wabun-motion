"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.Kage = void 0;
var buhin_ts_1 = require("./buhin.js");
var polygons_ts_1 = require("./polygons.js");
var stroke_ts_1 = require("./stroke.js");
var index_ts_1 = require("./font/index.js");
/**
 * The entry point for the KAGE engine (Kanji-glyph Automatic Generating Engine).
 * It generates glyph outlines from kanji stroke data described in a dedicated
 * intermediate format called {@link https://glyphwiki.org/wiki/GlyphWiki:KAGE%e3%83%87%e3%83%bc%e3%82%bf%e4%bb%95%e6%a7%98 | KAGE data}.
 *
 * KAGE data may contain references to other glyphs (components), which are
 * resolved using a storage in its {@link kBuhin} property. The data for the
 * referenced glyphs must be registered in the storage prior to generating the outline.
 *
 * The font (mincho or gothic) can be changed using the {@link kShotai} property.
 * Font parameters (stroke width, etc.) can be configured using properties of
 * {@link kFont}.
 *
 * @see {@link Kage.makeGlyph}, {@link Kage.makeGlyph2}, {@link Kage.makeGlyph3} and
 * {@link Kage.makeGlyphSeparated} for usage examples.
 */
var Kage = /** @class */ (function () {
    function Kage(size) {
        /**
         * An alias for {@link KShotai.kMincho}.
         * @see {@link Kage.kShotai} for usage.
         */
        this.kMincho = index_ts_1.KShotai.kMincho;
        /**
         * An alias for {@link KShotai.kGothic}.
         * @see {@link Kage.kShotai} for usage.
         */
        this.kGothic = index_ts_1.KShotai.kGothic;
        /**
         * Allows configuration of the parameters for the currently selected font.
         * Its parameters reset to their default values when {@link Kage.kShotai} is set.
         * @example
         * ```ts
         * const kage = new Kage();
         * kage.kFont.kRate = 50;
         * kage.kFont.kWidth = 3;
         * ```
         */
        this.kFont = (0, index_ts_1.select)(index_ts_1.KShotai.kMincho);
        // Probably this can be removed. Keeping here just in case someone is using it...
        /** @internal */
        this.stretch = stroke_ts_1.stretch;
        this.kFont.setSize(size);
        this.kBuhin = new buhin_ts_1.Buhin();
    }
    Object.defineProperty(Kage.prototype, "kShotai", {
        // properties
        /**
         * Gets or sets the font as {@link KShotai}. Setting this property resets all
         * font parameters in {@link Kage.kFont}. Defaults to {@link KShotai.kMincho}.
         * @example
         * ```ts
         * const kage = new Kage();
         * kage.kShotai = kage.kGothic;
         * ```
         */
        get: function () {
            return this.kFont.shotai;
        },
        set: function (shotai) {
            this.kFont = (0, index_ts_1.select)(shotai);
        },
        enumerable: false,
        configurable: true
    });
    Object.defineProperty(Kage.prototype, "kUseCurve", {
        /**
         * Whether to generate contours with off-curve points.
         * An alias of {@link Kage.kFont}.kUseCurve.
         */
        get: function () {
            return this.kFont.kUseCurve;
        },
        set: function (value) {
            this.kFont.kUseCurve = value;
        },
        enumerable: false,
        configurable: true
    });
    // method
    /**
     * Renders the glyph of the given name. Existing data in `polygons` (if any) are
     * NOT cleared; the new glyph is "overprinted".
     * @example
     * ```ts
     * const kage = new Kage();
     * kage.kBuhin.push("uXXXX", "1:0:2:32:31:176:31$2:22:7:176:31:170:43:156:63");
     * const polygons = new Polygons();
     * kage.makeGlyph(polygons, "uXXXX");
     * const svg = polygons.generateSVG(); // now `svg` has the string of the rendered glyph
     * ```
     * @param polygons - A {@link Polygons} instance on which the glyph is rendered.
     * @param buhin - The name of the glyph to be rendered.
     */
    Kage.prototype.makeGlyph = function (polygons, buhin) {
        var glyphData = this.kBuhin.search(buhin);
        this.makeGlyph2(polygons, glyphData);
    };
    /**
     * Renders the glyph of the given KAGE data. Existing data in `polygons` (if any) are
     * NOT cleared; the new glyph is "overprinted".
     * @example
     * ```ts
     * const kage = new Kage();
     * const polygons = new Polygons();
     * kage.makeGlyph2(polygons, "1:0:2:32:31:176:31$2:22:7:176:31:170:43:156:63");
     * const svg = polygons.generateSVG(); // now `svg` has the string of the rendered glyph
     * ```
     * @param polygons - A {@link Polygons} instance on which the glyph is rendered.
     * @param data - The KAGE data to be rendered (in which lines are delimited by `"$"`).
     */
    Kage.prototype.makeGlyph2 = function (polygons, data) {
        if (data !== "") {
            var strokesArray = this.getEachStrokes(data);
            var drawers = this.kFont.getDrawers(strokesArray);
            for (var _i = 0, drawers_1 = drawers; _i < drawers_1.length; _i++) {
                var draw = drawers_1[_i];
                draw(polygons);
            }
        }
    };
    /**
     * Renders each stroke of the given KAGE data on separate instances of {@link Polygons}.
     * @example
     * ```ts
     * const kage = new Kage();
     * const array = kage.makeGlyph3("1:0:2:32:31:176:31$2:22:7:176:31:170:43:156:63");
     * console.log(array.length); // => 2
     * console.log(array[0] instanceof Polygons); // => true
     * ```
     * @param data - The KAGE data to be rendered (in which lines are delimited by `"$"`).
     * @returns An array of {@link Polygons} instances holding the rendered data
     * of each stroke in the glyph.
     */
    Kage.prototype.makeGlyph3 = function (data) {
        var result = [];
        if (data !== "") {
            var strokesArray = this.getEachStrokes(data);
            var drawers = this.kFont.getDrawers(strokesArray);
            for (var _i = 0, drawers_2 = drawers; _i < drawers_2.length; _i++) {
                var draw = drawers_2[_i];
                var polygons = new polygons_ts_1.Polygons();
                draw(polygons);
                result.push(polygons);
            }
        }
        return result;
    };
    /**
     * Renders each KAGE data fragment in the given array on separate instances of
     * {@link Polygons}, with stroke parameters adjusted as if all fragments together
     * compose a single glyph.
     * @example
     * ```ts
     * const kage = new Kage();
     * const array = kage.makeGlyphSeparated([
     * 	"2:7:8:31:16:32:53:16:65",
     * 	"1:2:2:32:31:176:31$2:22:7:176:31:170:43:156:63",
     * ]);
     * console.log(array.length); // => 2
     * console.log(array[0] instanceof Polygons); // => true
     * ```
     * @param data - An array of KAGE data fragments (in which lines are delimited by `"$"`)
     * to be rendered.
     * @returns An array of {@link Polygons} instances holding the rendered data
     * of each KAGE data fragment.
     */
    // Added by @kurgm
    Kage.prototype.makeGlyphSeparated = function (data) {
        var _this = this;
        var strokesArrays = data.map(function (subdata) { return _this.getEachStrokes(subdata); });
        var drawers = this.kFont.getDrawers(strokesArrays.reduce(function (left, right) { return left.concat(right); }, []));
        var polygons = new polygons_ts_1.Polygons();
        var strokeIndex = 0;
        return strokesArrays.map(function (_a) {
            var strokeCount = _a.length;
            var startIndex = polygons.array.length;
            for (var _i = 0, _b = drawers.slice(strokeIndex, strokeIndex + strokeCount); _i < _b.length; _i++) {
                var draw = _b[_i];
                draw(polygons);
            }
            strokeIndex += strokeCount;
            var result = new polygons_ts_1.Polygons();
            result.array = polygons.array.slice(startIndex);
            return result;
        });
    };
    Kage.prototype.getEachStrokes = function (glyphData) {
        var strokesArray = [];
        var strokes = glyphData.split("$");
        for (var _i = 0, strokes_1 = strokes; _i < strokes_1.length; _i++) {
            var stroke = strokes_1[_i];
            var columns = stroke.split(":");
            if (Math.floor(+columns[0]) !== 99) {
                strokesArray.push(new stroke_ts_1.Stroke([
                    Math.floor(+columns[0]),
                    Math.floor(+columns[1]),
                    Math.floor(+columns[2]),
                    Math.floor(+columns[3]),
                    Math.floor(+columns[4]),
                    Math.floor(+columns[5]),
                    Math.floor(+columns[6]),
                    Math.floor(+columns[7]),
                    Math.floor(+columns[8]),
                    Math.floor(+columns[9]),
                    Math.floor(+columns[10]),
                ]));
            }
            else {
                var buhin = this.kBuhin.search(columns[7]);
                if (buhin !== "") {
                    strokesArray = strokesArray.concat(this.getEachStrokesOfBuhin(buhin, Math.floor(+columns[3]), Math.floor(+columns[4]), Math.floor(+columns[5]), Math.floor(+columns[6]), Math.floor(+columns[1]), Math.floor(+columns[2]), Math.floor(+columns[9]), Math.floor(+columns[10])));
                }
            }
        }
        return strokesArray;
    };
    Kage.prototype.getEachStrokesOfBuhin = function (buhin, x1, y1, x2, y2, sx, sy, sx2, sy2) {
        var strokes = this.getEachStrokes(buhin);
        var box = this.getBox(strokes);
        if (sx !== 0 || sy !== 0) {
            if (sx > 100) {
                sx -= 200;
            }
            else {
                sx2 = 0;
                sy2 = 0;
            }
        }
        for (var _i = 0, strokes_2 = strokes; _i < strokes_2.length; _i++) {
            var stroke = strokes_2[_i];
            if (sx !== 0 || sy !== 0) {
                stroke.stretch(sx, sx2, sy, sy2, box.minX, box.maxX, box.minY, box.maxY);
            }
            stroke.x1 = x1 + stroke.x1 * (x2 - x1) / 200;
            stroke.y1 = y1 + stroke.y1 * (y2 - y1) / 200;
            stroke.x2 = x1 + stroke.x2 * (x2 - x1) / 200;
            stroke.y2 = y1 + stroke.y2 * (y2 - y1) / 200;
            stroke.x3 = x1 + stroke.x3 * (x2 - x1) / 200;
            stroke.y3 = y1 + stroke.y3 * (y2 - y1) / 200;
            stroke.x4 = x1 + stroke.x4 * (x2 - x1) / 200;
            stroke.y4 = y1 + stroke.y4 * (y2 - y1) / 200;
        }
        return strokes;
    };
    Kage.prototype.getBox = function (strokes) {
        var minX = 200;
        var minY = 200;
        var maxX = 0;
        var maxY = 0;
        for (var _i = 0, strokes_3 = strokes; _i < strokes_3.length; _i++) {
            var stroke = strokes_3[_i];
            var _a = stroke.getBox(), sminX = _a.minX, smaxX = _a.maxX, sminY = _a.minY, smaxY = _a.maxY;
            minX = Math.min(minX, sminX);
            maxX = Math.max(maxX, smaxX);
            minY = Math.min(minY, sminY);
            maxY = Math.max(maxY, smaxY);
        }
        return { minX: minX, maxX: maxX, minY: minY, maxY: maxY };
    };
    /** An alias for Buhin constructor. */
    Kage.Buhin = buhin_ts_1.Buhin;
    /** An alias for Polygons constructor. */
    Kage.Polygons = polygons_ts_1.Polygons;
    return Kage;
}());
exports.Kage = Kage;
