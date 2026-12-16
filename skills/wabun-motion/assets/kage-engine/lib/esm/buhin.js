/**
 * A key-value store that maps a glyph name to a string of KAGE data.
 */
export class Buhin {
    constructor() {
        // initialize
        // no operation
        this.hash = {};
        this.onMissing = null;
    }
    // method
    /**
     * Adds or updates an element with the given glyph name and KAGE data.
     * @param name - The name of the glyph.
     * @param data - The KAGE data.
     */
    set(name, data) {
        this.hash[name] = data;
    }
    /**
     * Searches the store for the given glyph name and returns the corresponding
     * KAGE data.
     *
     * If the name is not registered and {@link onMissing} is set, the callback
     * is invoked with the name. If the callback returns a string, that value is
     * used as the lookup result; otherwise the default value `""` is returned.
     *
     * @param name - The name of the glyph to be looked up.
     * @returns The KAGE data if found, the value returned by {@link onMissing}
     * if it is a string, otherwise an empty string.
     */
    search(name) {
        if (Object.prototype.hasOwnProperty.call(this.hash, name)) {
            return this.hash[name];
        }
        if (this.onMissing) {
            const replacement = this.onMissing(name);
            if (typeof replacement === "string") {
                return replacement;
            }
        }
        return ""; // no data
    }
    /**
     * Adds or updates an element with the given glyph name and KAGE data.
     * It is an alias for the {@link set} method.
     * @param name - The name of the glyph.
     * @param data - The KAGE data.
     */
    push(name, data) {
        this.set(name, data);
    }
}
