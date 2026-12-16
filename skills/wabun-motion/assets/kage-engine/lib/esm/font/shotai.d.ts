/** @enum Enum of the supported fonts. */
export declare const KShotai: {
    /**
     * Mincho-style font (明朝体).
     * @see {@link Mincho} for the corresponding font class.
     */
    readonly kMincho: 0;
    /**
     * Gothic-style font (ゴシック体).
     * @see {@link Gothic} for the corresponding font class.
     */
    readonly kGothic: 1;
};
export type KShotai = typeof KShotai[keyof typeof KShotai];
