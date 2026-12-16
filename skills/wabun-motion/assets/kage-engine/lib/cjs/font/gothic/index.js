"use strict";
var __extends = (this && this.__extends) || (function () {
    var extendStatics = function (d, b) {
        extendStatics = Object.setPrototypeOf ||
            ({ __proto__: [] } instanceof Array && function (d, b) { d.__proto__ = b; }) ||
            function (d, b) { for (var p in b) if (Object.prototype.hasOwnProperty.call(b, p)) d[p] = b[p]; };
        return extendStatics(d, b);
    };
    return function (d, b) {
        if (typeof b !== "function" && b !== null)
            throw new TypeError("Class extends value " + String(b) + " is not a constructor or null");
        extendStatics(d, b);
        function __() { this.constructor = d; }
        d.prototype = b === null ? Object.create(b) : (__.prototype = b.prototype, new __());
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
var util_ts_1 = require("../../util.js");
var shotai_ts_1 = require("../shotai.js");
var cd_ts_1 = require("./cd.js");
var index_ts_1 = require("../mincho/index.js");
function dfDrawFont(font, polygons, _a) {
    var a1_100 = _a.a1_100, a2_100 = _a.a2_100, a2_opt = _a.a2_opt, a3_100 = _a.a3_100, a3_opt = _a.a3_opt, a3_opt_1 = _a.a3_opt_1, x1 = _a.x1, y1 = _a.y1, x2 = _a.x2, y2 = _a.y2, x3 = _a.x3, y3 = _a.y3, x4 = _a.x4, y4 = _a.y4;
    switch (a1_100) {
        case 0:
            (0, index_ts_1.dfTransform)(polygons, x1, y1, x2, y2, a2_100, a3_100, a2_opt, a3_opt);
            break;
        case 1: {
            if (a3_100 === 4) {
                var _b = (x1 === x2 && y1 === y2)
                    ? [0, font.kMage] // ?????
                    : (0, util_ts_1.normalize)([x1 - x2, y1 - y2], font.kMage), dx1 = _b[0], dy1 = _b[1];
                var tx1 = x2 + dx1;
                var ty1 = y2 + dy1;
                (0, cd_ts_1.cdDrawLine)(font, polygons, x1, y1, tx1, ty1, a2_100, 1);
                (0, cd_ts_1.cdDrawCurve)(font, polygons, tx1, ty1, x2, y2, x2 - font.kMage * 2, y2 - font.kMage * 0.5, 1, 0);
            }
            else {
                (0, cd_ts_1.cdDrawLine)(font, polygons, x1, y1, x2, y2, a2_100, a3_100);
            }
            break;
        }
        case 2:
        case 12: {
            if (a3_100 === 4) {
                var _c = (x2 === x3)
                    ? [0, -font.kMage] // ?????
                    : (y2 === y3)
                        ? [-font.kMage, 0] // ?????
                        : (0, util_ts_1.normalize)([x2 - x3, y2 - y3], font.kMage), dx1 = _c[0], dy1 = _c[1];
                var tx1 = x3 + dx1;
                var ty1 = y3 + dy1;
                (0, cd_ts_1.cdDrawCurve)(font, polygons, x1, y1, x2, y2, tx1, ty1, a2_100, 1);
                (0, cd_ts_1.cdDrawCurve)(font, polygons, tx1, ty1, x3, y3, x3 - font.kMage * 2, y3 - font.kMage * 0.5, 1, 0);
            }
            else if (a3_100 === 5 && a3_opt === 0) {
                var tx1 = x3 + font.kMage;
                var ty1 = y3;
                var tx2 = tx1 + font.kMage * 0.5;
                var ty2 = y3 - font.kMage * 2;
                (0, cd_ts_1.cdDrawCurve)(font, polygons, x1, y1, x2, y2, x3, y3, a2_100, 1);
                (0, cd_ts_1.cdDrawCurve)(font, polygons, x3, y3, tx1, ty1, tx2, ty2, 1, 0);
            }
            else {
                (0, cd_ts_1.cdDrawCurve)(font, polygons, x1, y1, x2, y2, x3, y3, a2_100, a3_100);
            }
            break;
        }
        case 3: {
            var _d = (x1 === x2 && y1 === y2)
                ? [0, font.kMage] // ?????
                : (0, util_ts_1.normalize)([x1 - x2, y1 - y2], font.kMage), dx1 = _d[0], dy1 = _d[1];
            var tx1 = x2 + dx1;
            var ty1 = y2 + dy1;
            var _e = (x2 === x3 && y2 === y3)
                ? [0, -font.kMage] // ?????
                : (0, util_ts_1.normalize)([x3 - x2, y3 - y2], font.kMage), dx2 = _e[0], dy2 = _e[1];
            var tx2 = x2 + dx2;
            var ty2 = y2 + dy2;
            (0, cd_ts_1.cdDrawLine)(font, polygons, x1, y1, tx1, ty1, a2_100, 1);
            (0, cd_ts_1.cdDrawCurve)(font, polygons, tx1, ty1, x2, y2, tx2, ty2, 1, 1);
            if (a3_100 === 5 && a3_opt_1 === 0) {
                var tx3 = x3 - font.kMage;
                var ty3 = y3;
                var tx4 = x3 + font.kMage * 0.5;
                var ty4 = y3 - font.kMage * 2;
                (0, cd_ts_1.cdDrawLine)(font, polygons, tx2, ty2, tx3, ty3, 1, 1);
                (0, cd_ts_1.cdDrawCurve)(font, polygons, tx3, ty3, x3, y3, tx4, ty4, 1, 0);
            }
            else {
                (0, cd_ts_1.cdDrawLine)(font, polygons, tx2, ty2, x3, y3, 1, a3_100);
            }
            break;
        }
        case 4: {
            var rate = (0, util_ts_1.hypot)(x3 - x2, y3 - y2) / 120 * 6;
            if (rate > 6) {
                rate = 6;
            }
            var _f = (x1 === x2 && y1 === y2)
                ? [0, font.kMage * rate] // ?????
                : (0, util_ts_1.normalize)([x1 - x2, y1 - y2], font.kMage * rate), dx1 = _f[0], dy1 = _f[1];
            var tx1 = x2 + dx1;
            var ty1 = y2 + dy1;
            var _g = (x2 === x3 && y2 === y3)
                ? [0, -font.kMage * rate] // ?????
                : (0, util_ts_1.normalize)([x3 - x2, y3 - y2], font.kMage * rate), dx2 = _g[0], dy2 = _g[1];
            var tx2 = x2 + dx2;
            var ty2 = y2 + dy2;
            (0, cd_ts_1.cdDrawLine)(font, polygons, x1, y1, tx1, ty1, a2_100, 1);
            (0, cd_ts_1.cdDrawCurve)(font, polygons, tx1, ty1, x2, y2, tx2, ty2, 1, 1);
            if (a3_100 === 5 && a3_opt === 0) {
                var tx3 = x3 - font.kMage;
                var ty3 = y3;
                var tx4 = x3 + font.kMage * 0.5;
                var ty4 = y3 - font.kMage * 2;
                (0, cd_ts_1.cdDrawLine)(font, polygons, tx2, ty2, tx3, ty3, 1, 1);
                (0, cd_ts_1.cdDrawCurve)(font, polygons, tx3, ty3, x3, y3, tx4, ty4, 1, 0);
            }
            else {
                (0, cd_ts_1.cdDrawLine)(font, polygons, tx2, ty2, x3, y3, 1, a3_100);
            }
            break;
        }
        case 6: {
            if (a3_100 === 4) {
                var _h = (x3 === x4)
                    ? [0, -font.kMage] // ?????
                    : (y3 === y4)
                        ? [-font.kMage, 0] // ?????
                        : (0, util_ts_1.normalize)([x3 - x4, y3 - y4], font.kMage), dx1 = _h[0], dy1 = _h[1];
                var tx1 = x4 + dx1;
                var ty1 = y4 + dy1;
                (0, cd_ts_1.cdDrawBezier)(font, polygons, x1, y1, x2, y2, x3, y3, tx1, ty1, a2_100, 1);
                (0, cd_ts_1.cdDrawCurve)(font, polygons, tx1, ty1, x4, y4, x4 - font.kMage * 2, y4 - font.kMage * 0.5, 1, 0);
            }
            else if (a3_100 === 5 && a3_opt === 0) {
                var tx1 = x4 - font.kMage;
                var ty1 = y4;
                var tx2 = x4 + font.kMage * 0.5;
                var ty2 = y4 - font.kMage * 2;
                /*
                cdDrawCurve(x1, y1, x2, y2, (x2 + x3) / 2, (y2 + y3) / 2, a2, 1);
                cdDrawCurve((x2 + x3) / 2, (y2 + y3) / 2, x3, y3, tx1, ty1, 1, 1);
                 */
                (0, cd_ts_1.cdDrawBezier)(font, polygons, x1, y1, x2, y2, x3, y3, tx1, ty1, a2_100, 1);
                (0, cd_ts_1.cdDrawCurve)(font, polygons, tx1, ty1, x4, y4, tx2, ty2, 1, 0);
            }
            else {
                /*
                cdDrawCurve(x1, y1, x2, y2, (x2 + x3) / 2, (y2 + y3) / 2, a2, 1);
                cdDrawCurve((x2 + x3) / 2, (y2 + y3) / 2, x3, y3, x4, y4, 1, a3);
                 */
                (0, cd_ts_1.cdDrawBezier)(font, polygons, x1, y1, x2, y2, x3, y3, x4, y4, a2_100, a3_100);
            }
            break;
        }
        case 7: {
            (0, cd_ts_1.cdDrawLine)(font, polygons, x1, y1, x2, y2, a2_100, 1);
            (0, cd_ts_1.cdDrawCurve)(font, polygons, x2, y2, x3, y3, x4, y4, 1, a3_100);
            break;
        }
        case 9: // may not be exist
            // kageCanvas[y1][x1] = 0;
            // kageCanvas[y2][x2] = 0;
            break;
        default:
            break;
    }
}
/** Gothic-style font (ゴシック体). */
var Gothic = /** @class */ (function (_super) {
    __extends(Gothic, _super);
    function Gothic() {
        var _this = _super !== null && _super.apply(this, arguments) || this;
        _this.shotai = shotai_ts_1.KShotai.kGothic;
        return _this;
    }
    /** @internal */
    Gothic.prototype.getDrawers = function (strokesArray) {
        var _this = this;
        return strokesArray.map(function (stroke) { return function (polygons) {
            dfDrawFont(_this, polygons, stroke);
        }; });
    };
    return Gothic;
}(index_ts_1.default));
exports.default = Gothic;
