import Mincho from "./mincho/index.js";
import Gothic from "./gothic/index.js";
import { KShotai } from "./shotai.js";
export { KShotai } from "./shotai.js";
export { default as Mincho } from "./mincho/index.js";
export { default as Gothic } from "./gothic/index.js";
export function select(shotai) {
    switch (shotai) {
        case KShotai.kMincho:
            return new Mincho();
        default:
            return new Gothic();
    }
}
