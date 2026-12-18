package org.crvmc;

import java.util.Locale;

/** One simulation run: method, its risk knob, seed (VM subset and random streams) and the scenario settings. */
public final class Spec {
    public final String experiment, method;
    public final double knob;
    public final int seed, nVms;
    public String engine = "BFD";           // placement engine: risk-aware power-aware best-fit decreasing (kept as a column in runs.csv)
    public double eta = 0.002;              // step size of the adaptive update, Eq. (9)
    public double capMult = 2;              // a_bar = min(0.5, capMult * alpha)
    public double uMax = 1.0;               // usable fraction of host CPU
    public double hostCores = 64, hostRamGb = Double.parseDouble(System.getProperty("crvmc.hostRamGb", "1024"));   // -Dcrvmc.hostRamGb=... for a whole campaign
    public double rollingDays = 7;          // calibration window of the rolling and adaptive variants
    public double migBwGbps = 5;            // bandwidth available to one live migration
    public double groupFill = 0.75;         // warm-up calibration groups are filled to this share of capacity (forecast)
    public boolean trajectory = false;      // write the per-cycle trajectory of alpha_t and q_hat

    public Spec(String experiment, String method, double knob, int seed, int nVms) {
        this.experiment = experiment; this.method = method; this.knob = knob; this.seed = seed; this.nVms = nVms;
    }
    public String config() {
        StringBuilder b = new StringBuilder(String.format(Locale.ROOT, "k%s", fmt(knob)));
        if (method.equals("hl_adaptive")) b.append("_eta").append(fmt(eta));
        if (method.equals("hl_adaptive") && capMult != 2) b.append("_cap").append(fmt(capMult));
        if (!engine.equals("BFD")) b.append('_').append(engine);
        if (hostRamGb != 1024) b.append("_ram").append(fmt(hostRamGb));
        return b.toString();
    }
    public String id() {
        return String.format(Locale.ROOT, "%s__%s__%s__n%d__s%02d", experiment, method, config(), nVms, seed);
    }
    static String fmt(double x) {
        if (x == Math.rint(x)) return String.valueOf((long) x);
        return String.format(Locale.ROOT, "%s", x).replaceAll("0+$", "");
    }
}
