import type { Stroke } from "../../stroke.ts";
import type { FontInterface, StrokeDrawer } from "../index.ts";
import { KShotai } from "../shotai.ts";
import Mincho from "../mincho/index.ts";
/** Gothic-style font (ゴシック体). */
declare class Gothic extends Mincho implements FontInterface {
    readonly shotai: KShotai;
    /** @internal */
    getDrawers(strokesArray: Stroke[]): StrokeDrawer[];
}
export default Gothic;
