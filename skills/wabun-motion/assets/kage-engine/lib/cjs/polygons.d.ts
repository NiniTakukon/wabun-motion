import type { Polygon } from "./polygon.ts";
/**
 * The winding direction of a polygon's vertex order. Used by
 * {@link Polygons.normalizeWinding} to choose the target orientation.
 *
 * - `"cw"` — clockwise (in a y-axis-down coordinate system, i.e. the system
 *    used internally by KAGE — `signedArea > 0`).
 * - `"ccw"` — counter-clockwise (`signedArea < 0`).
 */
export type WindingDirection = "cw" | "ccw";
/**
 * Represents a rendered glyph.
 *
 * A glyph is represented as a series of {@link Polygon} instances.
 * The contained {@link Polygon}'s can be accessed by the {@link array} property.
 */
export declare class Polygons {
    /**
     * Stores the rendered glyph as an array of {@link Polygon} instances.
     * @example
     * ```ts
     * const polygons = new Polygons();
     * kage.makeGlyph(polygons, someGlyphName);
     * for (const poly of polygons.array) {
     * 	let first = true;
     * 	for (const { x, y } of poly.array) {
     * 		if (first) ctx.moveTo(x, y);
     * 		else ctx.lineTo(x, y);
     * 		first = false;
     * 	}
     * 	ctx.closePath();
     * }
     * ```
     */
    array: Polygon[];
    constructor();
    /** Clears the content. */
    clear(): void;
    /**
     * Appends a new {@link Polygon} to the end of the array.
     * Does nothing if `polygon` is not a valid polygon.
     * @param polygon - A {@link Polygon} instance to be appended.
     */
    push(polygon: Polygon): void;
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
    normalizeWinding(direction?: WindingDirection): void;
    /**
     * Generates a string in SVG format that represents the rendered glyph.
     * @param curve - Set to true to use the `<path />` format, or set to false to
     * use the `<polygon />` format. Must be set to true if the glyph was rendered
     * with `kage.kFont.kUseCurve = true`. Defaults to false (the `<polygon />` format
     * is used).
     * @returns The string representation of the rendered glyph in SVG format.
     */
    generateSVG(curve?: boolean): string;
    /**
     * Generates a string in EPS format that represents the rendered glyph.
     * @returns The string representation of the rendered glyph in EPS format.
     */
    generateEPS(): string;
    /**
     * Iterates over its contours.
     * @returns An iterator of its {@link Polygon} elements.
     * @example
     * ```ts
     * for (const polygon of polygons) {
     * 	// ...
     * }
     * ```
     */
    [Symbol.iterator]: (this: this) => Iterator<Polygon>;
}
