package org.crvmc;

import java.io.IOException;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Simulation campaign for Paper 2. Usage:
 *   java [-Dcrvmc.power=inspur|epyc] -cp ... org.crvmc.Campaign [plan[,plan...]] [dataDir] [outDir] [threads]
 * plans: smoke, pilot, main, eta, scale, ram, tune, cap5, second, power2 (default: main,eta,scale,ram)
 * Writes outDir/runs.csv (one line per finished run; restarting resumes), outDir/trajectories/*.csv,
 * outDir/progress.txt, outDir/errors.txt and outDir/DONE.txt.
 */
public final class Campaign {
    static final double[] ALPHAS = {0.005, 0.01, 0.02, 0.05};
    static final String[] KEYS = {"n_vms", "alloc_cores", "host_pool", "energy_kwh", "mig_energy_kwh", "active_hosts_mean", "overcommit_ratio",
            "window_overload_rate", "host_step_overload_rate", "slatah", "pdm", "slav_pct", "migrations", "migrations_per_hour", "host_switch_ons",
            "mean_q", "final_alpha_t", "warm_window_overload_rate", "decision_ms_mean", "decision_ms_p95", "decision_ms_max", "worst_day_window_overload",
            "day1_window_overload", "day2_window_overload", "day3_window_overload", "day4_window_overload", "day5_window_overload",
            "day6_window_overload", "day7_window_overload", "day8_window_overload", "day9_window_overload"};

    public static void main(String[] args) throws Exception {
        String plans = args.length > 0 ? args[0] : "main,eta,scale,ram";
        Path data = Paths.get(args.length > 1 ? args[1] : "../data/azure2019/sim");
        Path out = Paths.get(args.length > 2 ? args[2] : "../results/sim");
        int threads = args.length > 3 ? Integer.parseInt(args[3]) : Math.max(1, Runtime.getRuntime().availableProcessors() - 1);
        Files.createDirectories(out);
        // one power model per output folder: refuse to mix runs of different servers in one runs.csv
        Path pm = out.resolve("power_model.txt");
        if (Files.exists(pm) && !Files.readString(pm).trim().equals(HostPower.MODEL))
            throw new IllegalStateException(out + " holds runs with power model '" + Files.readString(pm).trim()
                    + "', not '" + HostPower.MODEL + "': use another output folder");
        Files.writeString(pm, HostPower.MODEL + System.lineSeparator());
        System.out.println("Host power model: " + HostPower.MODEL);
        System.out.println("Loading trace and forecasts from " + data.toAbsolutePath());
        Data D = new Data(data);
        System.out.printf(Locale.ROOT, "%d VMs, %d steps (%d calibration, %d test)%n", D.n, D.steps, D.calSteps, D.steps - D.calSteps);
        List<Spec> plan = new ArrayList<>();
        for (String p : plans.split(",")) plan.addAll(plan(p.trim(), D.n));
        Path csv = out.resolve("runs.csv");
        Set<String> done = new HashSet<>();
        if (Files.exists(csv)) for (String l : Files.readAllLines(csv)) if (!l.startsWith("run_id")) done.add(l.split(",")[0]);
        List<Spec> todo = new ArrayList<>();
        for (Spec s : plan) if (!done.contains(s.id())) todo.add(s);
        System.out.printf(Locale.ROOT, "%d runs planned, %d already done, %d to run on %d threads%n", plan.size(), plan.size() - todo.size(), todo.size(), threads);
        if (!Files.exists(csv)) Files.writeString(csv, "run_id,experiment,method,config,knob,eta,engine,host_ram_gb,seed," + String.join(",", KEYS) + ",wall_s" + System.lineSeparator());
        // an existing runs.csv keeps its own columns (files written by an earlier version stay readable)
        final List<String> cols = new ArrayList<>();
        List<String> head = Arrays.asList(Files.readAllLines(csv).get(0).split(","));
        for (String k : KEYS) if (head.contains(k)) cols.add(k);
        ExecutorService pool = Executors.newFixedThreadPool(threads);
        AtomicInteger fin = new AtomicInteger(), failed = new AtomicInteger();
        long t0 = System.currentTimeMillis();
        List<Future<?>> fs = new ArrayList<>();
        for (Spec s : todo) fs.add(pool.submit(() -> {
            long s0 = System.currentTimeMillis();
            try {
                Map<String, Double> r = new Sim(D, s).run(out.resolve("trajectories"));
                StringBuilder b = new StringBuilder();
                b.append(s.id()).append(',').append(s.experiment).append(',').append(s.method).append(',').append(s.config()).append(',')
                 .append(s.knob).append(',').append(s.eta).append(',').append(s.engine).append(',').append(s.hostRamGb).append(',').append(s.seed);
                for (String k : cols) { Double v = r.get(k); b.append(',').append(v == null || v.isNaN() ? "" : String.format(Locale.ROOT, "%.8g", v)); }
                b.append(',').append(String.format(Locale.ROOT, "%.1f", (System.currentTimeMillis() - s0) / 1000.0));
                synchronized (Campaign.class) { Files.writeString(csv, b + System.lineSeparator(), StandardOpenOption.APPEND); }
            } catch (Throwable e) {
                failed.incrementAndGet();
                synchronized (Campaign.class) {
                    try (PrintWriter pw = new PrintWriter(Files.newBufferedWriter(out.resolve("errors.txt"), StandardCharsets.UTF_8, StandardOpenOption.CREATE, StandardOpenOption.APPEND))) {
                        pw.println("=== " + s.id()); e.printStackTrace(pw);
                    } catch (IOException ignored) { }
                }
            }
            int k = fin.incrementAndGet();
            double el = (System.currentTimeMillis() - t0) / 1000.0, eta = el / k * (todo.size() - k);
            String msg = String.format(Locale.ROOT, "%d/%d runs finished (%d failed); elapsed %.1f min; about %.1f min left; last %s (%.0f s)",
                    k, todo.size(), failed.get(), el / 60, eta / 60, s.id(), (System.currentTimeMillis() - s0) / 1000.0);
            System.out.println(msg);
            synchronized (Campaign.class) { try { Files.writeString(out.resolve("progress.txt"), msg + System.lineSeparator()); } catch (IOException ignored) { } }
        }));
        for (Future<?> f : fs) f.get();
        pool.shutdown();
        Files.writeString(out.resolve("DONE.txt"), "Finished " + fin.get() + " runs, " + failed.get() + " failed." + System.lineSeparator());
        System.out.println("Campaign finished. Results in " + out.toAbsolutePath());
    }

    /** Method grid of the main comparison: every method with the values of its own risk knob. */
    static List<Spec> grid(String exp, int seed, int nVms) {
        List<Spec> L = new ArrayList<>();
        for (double a : ALPHAS)
            for (String m : new String[]{"hl_adaptive", "hl_rolling", "hl_static", "hl_groups_sub", "hl_groups_rand"})
                L.add(new Spec(exp, m, a, seed, nVms));
        // competitors: each knob range is wide enough for the energy-risk curve to span about 0.1-10% window overload
        for (double a : new double[]{0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5}) {
            L.add(new Spec(exp, "gauss", a, seed, nVms));
            L.add(new Spec(exp, "vm_conf", a, seed, nVms));
        }
        for (double th : new double[]{0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.5}) L.add(new Spec(exp, "point", th, seed, nVms));
        for (double gm : new double[]{1, 2, 4, 8, 16}) L.add(new Spec(exp, "gamma", gm, seed, nVms));
        for (double th : new double[]{0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9}) L.add(new Spec(exp, "thr", th, seed, nVms));
        for (double s : new double[]{1.0, 2.0, 3.0, 4.0, 6.0, 8.0}) L.add(new Spec(exp, "mad", s, seed, nVms));
        for (double s : new double[]{1.0, 1.2, 1.4, 1.6, 1.8, 2.0}) L.add(new Spec(exp, "lr", s, seed, nVms));
        L.add(new Spec(exp, "oracle", 1, seed, nVms));
        return L;
    }

    static List<Spec> plan(String name, int nAll) {
        List<Spec> L = new ArrayList<>();
        switch (name) {
            case "smoke":
                for (String m : new String[]{"hl_adaptive", "gauss", "thr", "oracle"}) L.add(new Spec("smoke", m, m.equals("thr") ? 0.8 : 0.01, 1, 1000));
                break;
            case "pilot":
                for (int s = 1; s <= 2; s++) L.addAll(grid("pilot", s, 3000));
                break;
            case "main":   // RQ1-RQ3: 30 paired seeds (VM subsets), 3,000 VMs
                for (int s = 1; s <= 30; s++) {
                    for (Spec sp : grid("main", s, 3000)) { sp.trajectory = s == 1 && sp.method.equals("hl_adaptive"); L.add(sp); }
                }
                break;
            case "eta":    // RQ4: step size of the adaptive update
                for (int s = 1; s <= 10; s++) for (double a : ALPHAS) for (double e : new double[]{0.001, 0.005}) {
                    Spec sp = new Spec("eta", "hl_adaptive", a, s, 3000); sp.eta = e; sp.trajectory = s == 1; L.add(sp);
                }
                break;
            case "scale":  // RQ5: decision time and results against fleet size
                for (int nv : new int[]{1000, 2000, 4000, nAll})
                    for (int s = 1; s <= (nv >= nAll ? 1 : 10); s++)
                        for (String m : new String[]{"hl_adaptive", "gauss", "vm_conf"}) L.add(new Spec("scale", m, 0.01, s, nv));
                break;
            case "ram":    // sensitivity: 512 GB hosts (memory binds more often)
                for (int s = 1; s <= 10; s++) for (String m : new String[]{"hl_adaptive", "hl_static", "gauss", "vm_conf"}) {
                    Spec sp = new Spec("ram", m, 0.01, s, 3000); sp.hostRamGb = 512; L.add(sp);
                }
                break;
            case "tune":   // tuning transfer: every competitor's knob grid with its calibration-day (warm-up) overload rate
                for (int s = 1; s <= 30; s++)
                    for (Spec sp : grid("tune", s, 3000)) if (!sp.method.startsWith("hl_")) L.add(sp);
                break;
            case "cap5":   // adaptive update with a looser cap a_bar = 5 alpha (main setting otherwise)
                for (int s = 1; s <= 30; s++) for (double a : ALPHAS) {
                    Spec sp = new Spec("cap5", "hl_adaptive", a, s, 3000); sp.capMult = 5; L.add(sp);
                }
                break;
            case "second":  // second trace (Alibaba 2018): same grid, 30 paired fleets of 2,000 containers
                for (int s = 1; s <= 30; s++) L.addAll(grid("second", s, 2000));
                break;
            case "power2":  // power-model sensitivity (run with -Dcrvmc.power=epyc): main grid without the calibration-source
                            // and rolling variants, 30 paired fleets of 3,000 VMs; seeds run in order, so a partial run is usable
                if (!HostPower.MODEL.equals("epyc"))
                    throw new IllegalArgumentException("plan power2 needs -Dcrvmc.power=epyc");
                for (int s = 1; s <= 30; s++)
                    for (Spec sp : grid("power2", s, 3000))
                        if (!sp.method.equals("hl_rolling") && !sp.method.startsWith("hl_groups")) L.add(sp);
                break;
            default: throw new IllegalArgumentException("unknown plan " + name);
        }
        return L;
    }
}
