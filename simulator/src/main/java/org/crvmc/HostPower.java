package org.crvmc;

/**
 * Power of one host as a function of CPU utilisation u in [0, 1]: linear interpolation of SPECpower_ssj2008
 * measurements (active idle and 10% .. 100% target load, in watts). The model is chosen with -Dcrvmc.power:
 *
 *  inspur (default) Inspur NF5180M6, 2 x Intel Xeon Platinum 8352Y, 64 cores; result 20210630-01113
 *                   (spec.org/power_ssj2008/results/res2021q3). Steep above 70% load: used for all results in the paper.
 *  epyc             Supermicro AS-1115SV-WTNRT, 1 x AMD EPYC 8534PN, 64 cores; result 20230829-01307
 *                   (spec.org/power_ssj2008/results/res2023q3). Flat above 70% load: power-model sensitivity study.
 */
public final class HostPower {
    static final double[] INSPUR = {156, 209, 234, 258, 284, 314, 351, 410, 514, 615, 680};
    static final double[] EPYC = {71.8, 103, 115, 126, 135, 144, 155, 185, 199, 211, 224};
    public static final String MODEL = System.getProperty("crvmc.power", "inspur").trim().toLowerCase();
    static final double[] W = switch (MODEL) {
        case "inspur" -> INSPUR;
        case "epyc" -> EPYC;
        default -> throw new IllegalArgumentException("unknown -Dcrvmc.power=" + MODEL + " (use inspur or epyc)");
    };

    public static double watts(double u) {
        if (u <= 0) return W[0];
        if (u >= 1) return W[10];
        double x = u * 10; int i = (int) x;
        return W[i] + (W[i + 1] - W[i]) * (x - i);
    }
}
