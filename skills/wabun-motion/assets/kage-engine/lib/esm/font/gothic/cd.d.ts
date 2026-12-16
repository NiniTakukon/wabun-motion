import type { Polygons } from "../../polygons.ts";
import type Gothic from "./index.ts";
export declare function cdDrawBezier(font: Gothic, polygons: Polygons, x1: number, y1: number, x2: number, y2: number, x3: number, y3: number, x4: number, y4: number, a1: number, a2: number): void;
export declare function cdDrawCurve(font: Gothic, polygons: Polygons, x1: number, y1: number, x2: number, y2: number, x3: number, y3: number, a1: number, a2: number): void;
export declare function cdDrawLine(font: Gothic, polygons: Polygons, tx1: number, ty1: number, tx2: number, ty2: number, ta1: number, ta2: number): void;
