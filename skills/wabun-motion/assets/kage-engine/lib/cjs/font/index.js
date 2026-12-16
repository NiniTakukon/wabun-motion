"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.Gothic = exports.Mincho = exports.KShotai = void 0;
exports.select = select;
var index_ts_1 = require("./mincho/index.js");
var index_ts_2 = require("./gothic/index.js");
var shotai_ts_1 = require("./shotai.js");
var shotai_ts_2 = require("./shotai.js");
Object.defineProperty(exports, "KShotai", { enumerable: true, get: function () { return shotai_ts_2.KShotai; } });
var index_ts_3 = require("./mincho/index.js");
Object.defineProperty(exports, "Mincho", { enumerable: true, get: function () { return index_ts_3.default; } });
var index_ts_4 = require("./gothic/index.js");
Object.defineProperty(exports, "Gothic", { enumerable: true, get: function () { return index_ts_4.default; } });
function select(shotai) {
    switch (shotai) {
        case shotai_ts_1.KShotai.kMincho:
            return new index_ts_1.default();
        default:
            return new index_ts_2.default();
    }
}
