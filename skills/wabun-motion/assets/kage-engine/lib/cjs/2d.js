"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.isCross = isCross;
exports.isCrossBox = isCrossBox;
var util_ts_1 = require("./util.js");
// Reference : http://www.cam.hi-ho.ne.jp/strong_warriors/teacher/chapter0{4,5}.html
/** Cross product of two vectors */
function cross(x1, y1, x2, y2) {
    return x1 * y2 - x2 * y1;
}
// class Point {
// 	constructor(public x: number, public y: number) {
// 	}
// }
// function getCrossPoint(
// 	x11: number, y11: number, x12: number, y12: number,
// 	x21: number, y21: number, x22: number, y22: number) {
// 	const a1 = y12 - y11;
// 	const b1 = x11 - x12;
// 	const c1 = -1 * a1 * x11 - b1 * y11;
// 	const a2 = y22 - y21;
// 	const b2 = x21 - x22;
// 	const c2 = -1 * a2 * x21 - b2 * y21;
//
// 	const temp = b1 * a2 - b2 * a1;
// 	if (temp === 0) { // parallel
// 		return null;
// 	}
// 	return new Point((c1 * b2 - c2 * b1) / temp, (a1 * c2 - a2 * c1) / temp);
// }
/** @internal */
function isCross(x11, y11, x12, y12, x21, y21, x22, y22) {
    var cross_1112_2122 = cross(x12 - x11, y12 - y11, x22 - x21, y22 - y21);
    if (isNaN(cross_1112_2122)) {
        return true; // for backward compatibility...
    }
    if (cross_1112_2122 === 0) {
        // parallel
        return false; // XXX should check if segments overlap?
    }
    var cross_1112_1121 = cross(x12 - x11, y12 - y11, x21 - x11, y21 - y11);
    var cross_1112_1122 = cross(x12 - x11, y12 - y11, x22 - x11, y22 - y11);
    var cross_2122_2111 = cross(x22 - x21, y22 - y21, x11 - x21, y11 - y21);
    var cross_2122_2112 = cross(x22 - x21, y22 - y21, x12 - x21, y12 - y21);
    return (0, util_ts_1.round)(cross_1112_1121 * cross_1112_1122, 1E5) <= 0 && (0, util_ts_1.round)(cross_2122_2111 * cross_2122_2112, 1E5) <= 0;
}
/** @internal */
function isCrossBox(x1, y1, x2, y2, bx1, by1, bx2, by2) {
    if (isCross(x1, y1, x2, y2, bx1, by1, bx2, by1)) {
        return true;
    }
    if (isCross(x1, y1, x2, y2, bx2, by1, bx2, by2)) {
        return true;
    }
    if (isCross(x1, y1, x2, y2, bx1, by2, bx2, by2)) {
        return true;
    }
    if (isCross(x1, y1, x2, y2, bx1, by1, bx1, by2)) {
        return true;
    }
    return false;
}
