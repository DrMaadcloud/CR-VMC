package org.crvmc;

import java.io.IOException;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;

/**
 * Trace-driven consolidation simulator for Paper 2 (Section 5). One run = one method with one risk knob on one VM
 * subset. Every 300 s the controller runs the same loop for every method:
 *   1. overload detection - a host that fails the method's feasibility test gives up VMs, smallest memory first
 *      (minimum migration time), until it passes;
 *   2. placement - the released VMs, largest first, go to the active host with the smallest increase in power that
 *      passes the test after the move (power-aware best-fit decreasing); a new host is switched on if none does;
 *   3. underload - active hosts are tried in increasing order of load; a host is emptied and switched off when all of
 *      its VMs pass the test elsewhere and the forecast power of the hosts involved falls (power-aware evacuation:
 *      with the convex power curve of a modern server, packing beyond about 70% utilisation raises power).
 * Only the feasibility test differs between methods, so differences in the results come from the overload rule.
 * Physical accounting follows Beloglazov and Buyya: energy from the host power curve, SLATAH, PDM (10% degradation
 * during live migration) and SLAV = SLATAH x PDM. The window overload rate is the event bounded by Theorems 1-2:
 * the share of active hosts whose decided VM set exceeds u_max x C at some reading of the next W readings.
 *
 * Phases: (0) host-sized random groups on the calibration days give the initial conformal scores; (1) the controller
 * runs over the calibration days (warm-up) and collects on-policy scores of the hosts it deploys; (2) the test days,
 * on which all metrics are measured.
 */
public final class Sim {
    static final int H = 12;                       // utilisation history (readings) of the reactive detectors
    static final double PDM_DEGRADATION = 0.10, P_NET_W = 10.0;

    final Data D; final Spec sp; final Method M;
    final int n, m, K, S;
    final int[] g;                                 // local VM -> global VM id
    final double[] cores, mem;
    final int[] subL;
    final double C, cap, ramCap;
    // placement and host state
    final int[] at;
    final IntList[] on;
    final boolean[] active;
    final double[] Yh, V, U, last, ram, alloc;
    final double[][] hist, fut, topG;
    final int[] topCnt;
    final double[] topSum;
    int gammaK;
    // per-VM forecasts and readings at the current cycle
    final double[] yh, sg, uv, lastv;
    int t;
    // calibration state
    double q = 0, qVm = 0, alphaT, z;
    final ArrayDeque<double[]> buffer = new ArrayDeque<>();      // entries: [decisionCycle, s1, s2, ...]
    final ArrayDeque<double[]> pending = new ArrayDeque<>();     // entries: [availableAt, decisionCycle, err, s1, ...]
    final ArrayList<Double> errHist = new ArrayList<>();         // window overload rate per test cycle (by decision)
    int bufferCount = 0;
    double[] work = new double[1024];
    Random algo;
    /** Optional observer of the test cycles (used by the CloudSim Plus replay). */
    public interface CycleHook { void afterDecision(Sim s, int cycle); }
    CycleHook hook;
    int lastCycle = Integer.MAX_VALUE;

    enum Method { HL_STATIC, HL_ROLLING, HL_ADAPTIVE, HL_GROUPS_SUB, HL_GROUPS_RAND, VM_CONF, GAUSS, POINT, GAMMA, THR, MAD, LR, ORACLE }

    public Sim(Data d, Spec sp) {
        this.D = d; this.sp = sp; this.M = Method.valueOf(sp.method.toUpperCase(Locale.ROOT));
        K = d.K; S = d.steps; C = sp.hostCores; cap = sp.uMax * C; ramCap = sp.hostRamGb;
        g = pickVms(d, sp.nVms, sp.seed);
        n = g.length;
        cores = new double[n]; mem = new double[n]; subL = new int[n];
        double ac = 0, ar = 0;
        for (int i = 0; i < n; i++) { cores[i] = d.cores[g[i]]; mem[i] = d.memGb[g[i]]; subL[i] = d.sub[g[i]]; ac += cores[i]; ar += mem[i]; }
        m = (int) Math.ceil(Math.max(ac / C, ar / ramCap) * 1.15) + 5;
        at = new int[n]; on = new IntList[m]; active = new boolean[m];
        for (int h = 0; h < m; h++) on[h] = new IntList();
        Yh = new double[m]; V = new double[m]; U = new double[m]; last = new double[m]; ram = new double[m]; alloc = new double[m];
        hist = new double[m][H]; fut = new double[m][K];
        gammaK = M == Method.GAMMA ? (int) Math.round(sp.knob) : 0;
        topG = new double[m][Math.max(1, gammaK)]; topCnt = new int[m]; topSum = new double[m];
        yh = new double[n]; sg = new double[n]; uv = new double[n]; lastv = new double[n];
    }

    /** VMs of whole subscriptions in a seed-dependent random order until nVms are reached (co-tenants stay together). */
    static int[] pickVms(Data d, int nVms, int seed) {
        if (nVms >= d.n) { int[] a = new int[d.n]; for (int i = 0; i < d.n; i++) a[i] = i; return a; }
        Map<Integer, List<Integer>> bySub = new TreeMap<>();
        for (int v = 0; v < d.n; v++) bySub.computeIfAbsent(d.sub[v], k -> new ArrayList<>()).add(v);
        List<Integer> subs = new ArrayList<>(bySub.keySet());
        Collections.shuffle(subs, new Random(mix(seed * 1_000_003L + 17)));
        int[] a = new int[nVms]; int k = 0;
        for (int s : subs) for (int v : bySub.get(s)) { if (k == nVms) break; a[k++] = v; }
        return a;
    }

    // ------------------------------------------------------------------------------------------------- run
    public Map<String, Double> run(Path trajDir) throws IOException {
        Random rng = new Random(mix(sp.seed * 7919L + sp.method.hashCode()));
        algo = new Random(mix(sp.seed * 104729L + sp.id().hashCode()));
        int calS = D.calSteps, end = Math.min(S - K, lastCycle);   // last cycle whose window is fully observed
        z = invNorm(1 - sp.knob);
        alphaT = sp.knob;
        initialPlacement();
        calibrateFromGroups(rng, calS);
        if (M == Method.VM_CONF) qVm = perVmQuantile(calS, sp.knob);

        // metrics (test phase only)
        double energyWs = 0, migEnergyJ = 0, activeSum = 0, overSteps = 0, actSteps = 0;
        long migrations = 0, hostOn = 0;
        double[] actT = new double[m], overT = new double[m];
        double[] reqCs = new double[n], degCs = new double[n];
        int testCycles = end - calS + 1;
        double[] optMs = new double[testCycles];
        double[] daySum = new double[(testCycles + 287) / 288], dayCnt = new double[daySum.length];
        double qSum = 0; int qCnt = 0;
        double warmErr = 0; int warmCnt = 0;
        PrintWriter traj = null;
        if (sp.trajectory && trajDir != null) {
            Files.createDirectories(trajDir);
            traj = new PrintWriter(Files.newBufferedWriter(trajDir.resolve(sp.id() + ".csv"), StandardCharsets.UTF_8));
            traj.println("cycle,test_day,alpha_t,q_hat,active_hosts,window_overload");
        }
        int[] before = new int[n];
        for (t = 0; t <= end; t++) {
            boolean test = t >= calS;
            if (t == calS) startTest();
            if (test) updateQuantile();
            System.arraycopy(at, 0, before, 0, n);
            int onBefore = countActive();
            long t0 = System.nanoTime();
            int switched = decide();
            if (test) optMs[t - calS] = (System.nanoTime() - t0) / 1e6;
            if (test && hook != null) hook.afterDecision(this, t);
            // migrations of this cycle
            for (int i = 0; i < n; i++) {
                if (at[i] == before[i]) continue;
                if (!test) continue;
                migrations++;
                double tm = mem[i] * 8.0 / sp.migBwGbps;
                degCs[i] += PDM_DEGRADATION * D.demand(g[i], t) * Math.min(tm, D.stepS);
                migEnergyJ += P_NET_W * tm;
            }
            if (test) hostOn += switched;
            // physical step t and the window opened at t
            int act = 0, over = 0;
            double[] scores = new double[m]; int ns = 0;
            for (int h = 0; h < m; h++) {
                if (!active[h]) continue;
                act++;
                double load = 0, ymax = 0;
                double[] w = new double[K];
                IntList L = on[h];
                for (int a = 0; a < L.size; a++) {
                    int i = L.a[a], v = g[i];
                    load += D.demand(v, t);
                    for (int k = 0; k < K; k++) w[k] += D.demand(v, t + k);
                }
                for (int k = 0; k < K; k++) ymax = Math.max(ymax, w[k]);
                if (ymax > cap + 1e-9) over++;
                if (V[h] > 0) scores[ns++] = (ymax - Yh[h]) / Math.sqrt(V[h]);
                if (test) {
                    double u = load / C;
                    energyWs += HostPower.watts(u) * D.stepS;
                    actT[h] += D.stepS; actSteps++;
                    if (u > 1.0 + 1e-9) { overT[h] += D.stepS; overSteps++; }
                }
            }
            double err = act == 0 ? 0 : (double) over / act;
            if (!test && t >= 288) { warmErr += err; warmCnt++; }   // calibration days 2-7: what an operator would tune on
            double[] entry = new double[3 + ns];
            entry[0] = t + K; entry[1] = t; entry[2] = err;
            System.arraycopy(scores, 0, entry, 3, ns);
            pending.add(entry);
            if (test) {
                for (int i = 0; i < n; i++) reqCs[i] += D.demand(g[i], t) * D.stepS;
                activeSum += act;
                int day = (t - calS) / 288;
                daySum[day] += err; dayCnt[day]++;
                errHist.add(err);
                if (isHl()) { qSum += Double.isInfinite(q) ? 0 : q; qCnt++; }
                if (traj != null) traj.printf(Locale.ROOT, "%d,%d,%.6g,%.6g,%d,%.6g%n", t - calS, day, alphaT, q, act, err);
                if (M == Method.HL_ADAPTIVE) adaptAlpha();
            }
        }
        if (traj != null) traj.close();

        double slatah = 0; int hostsUsed = 0;
        for (int h = 0; h < m; h++) if (actT[h] > 0) { slatah += overT[h] / actT[h]; hostsUsed++; }
        slatah /= Math.max(1, hostsUsed);
        double pdm = 0; for (int i = 0; i < n; i++) pdm += reqCs[i] > 0 ? degCs[i] / reqCs[i] : 0; pdm /= n;
        double[] ot = optMs.clone(); Arrays.sort(ot);
        double allocCores = 0; for (double c : cores) allocCores += c;
        double meanActive = activeSum / testCycles;
        double errMean = 0; for (double e : errHist) errMean += e; errMean /= Math.max(1, errHist.size());
        Map<String, Double> r = new LinkedHashMap<>();
        r.put("n_vms", (double) n); r.put("alloc_cores", allocCores); r.put("host_pool", (double) m);
        r.put("energy_kwh", energyWs / 3.6e6); r.put("mig_energy_kwh", migEnergyJ / 3.6e6);
        r.put("active_hosts_mean", meanActive); r.put("overcommit_ratio", allocCores / (meanActive * C));
        r.put("window_overload_rate", errMean);
        r.put("warm_window_overload_rate", warmCnt > 0 ? warmErr / warmCnt : Double.NaN);
        r.put("host_step_overload_rate", actSteps > 0 ? overSteps / actSteps : 0);
        r.put("slatah", slatah); r.put("pdm", pdm); r.put("slav_pct", 100 * slatah * pdm);
        r.put("migrations", (double) migrations); r.put("migrations_per_hour", migrations / (testCycles * D.stepS / 3600.0));
        r.put("host_switch_ons", (double) hostOn);
        r.put("mean_q", qCnt > 0 ? qSum / qCnt : Double.NaN); r.put("final_alpha_t", alphaT);
        r.put("decision_ms_mean", Arrays.stream(optMs).average().orElse(0));
        r.put("decision_ms_p95", ot[(int) (0.95 * (ot.length - 1))]); r.put("decision_ms_max", ot[ot.length - 1]);
        r.put("worst_day_window_overload", maxDay(daySum, dayCnt));
        for (int d = 0; d < daySum.length; d++) r.put("day" + (d + 1) + "_window_overload", dayCnt[d] > 0 ? daySum[d] / dayCnt[d] : Double.NaN);
        return r;
    }

    static double maxDay(double[] s, double[] c) { double x = 0; for (int i = 0; i < s.length; i++) if (c[i] > 0) x = Math.max(x, s[i] / c[i]); return x; }
    boolean isHl() { return M.name().startsWith("HL_"); }
    int countActive() { int c = 0; for (boolean b : active) if (b) c++; return c; }

    // --------------------------------------------------------------------------------------- calibration
    /** Phase 0: host-sized random groups at non-overlapping windows of the calibration days (3 groupings each). */
    void calibrateFromGroups(Random rng, int calS) {
        if (!isHl()) return;
        boolean keepSubs = M != Method.HL_GROUPS_RAND;
        ArrayList<Double> sc = new ArrayList<>();
        Integer[] order = new Integer[n];
        for (int s0 = 0; s0 + K <= calS; s0 += K) {
            for (int rep = 0; rep < 3; rep++) {
                for (int i = 0; i < n; i++) order[i] = i;
                if (keepSubs) {
                    HashMap<Integer, Integer> r = new HashMap<>();
                    for (int i = 0; i < n; i++) r.computeIfAbsent(subL[i], k -> rng.nextInt(Integer.MAX_VALUE));
                    double[] tie = new double[n]; for (int i = 0; i < n; i++) tie[i] = rng.nextDouble();
                    Arrays.sort(order, (a, b) -> { int c = Integer.compare(r.get(subL[a]), r.get(subL[b])); return c != 0 ? c : Double.compare(tie[a], tie[b]); });
                } else Collections.shuffle(Arrays.asList(order), rng);
                double gy = 0, gv = 0; double[] w = new double[K]; int cnt = 0;
                for (int idx = 0; idx < n; idx++) {
                    int i = order[idx], v = g[i];
                    gy += D.yhat(v, s0); double s = D.sigma(v, s0); gv += s * s; cnt++;
                    for (int k = 0; k < K; k++) w[k] += D.demand(v, s0 + k);
                    if (gy >= sp.groupFill * cap || idx == n - 1) {
                        double ymax = 0; for (double x : w) ymax = Math.max(ymax, x);
                        if (cnt > 0 && gv > 0) sc.add((ymax - gy) / Math.sqrt(gv));
                        gy = 0; gv = 0; Arrays.fill(w, 0); cnt = 0;
                    }
                }
            }
        }
        double[] a = new double[sc.size()]; for (int i = 0; i < a.length; i++) a[i] = sc.get(i);
        q = conformal(a, a.length, sp.knob);
    }

    /** Per-VM conformal quantile of (y - y_hat) / sigma over non-overlapping windows of the calibration days. */
    double perVmQuantile(int calS, double alpha) {
        int cnt = 0; double[] a = new double[n * (calS / K + 1)];
        for (int i = 0; i < n; i++) {
            int v = g[i];
            for (int s0 = 0; s0 + K <= calS; s0 += K) {
                double y = 0; for (int k = 0; k < K; k++) y = Math.max(y, D.demand(v, s0 + k));
                a[cnt++] = (y - D.yhat(v, s0)) / D.sigma(v, s0);
            }
        }
        return conformal(a, cnt, alpha);
    }

    /** Start of the test period: the static variant fixes q_hat on the warm-up (on-policy) scores. */
    void startTest() {
        releasePending(t);
        if (M == Method.HL_STATIC || M == Method.HL_ROLLING || M == Method.HL_ADAPTIVE) {
            int c = flatten(buffer);
            if (c > 0) q = conformal(work, c, sp.knob);
        }
    }

    void updateQuantile() {
        releasePending(t);
        if (M == Method.HL_ROLLING || M == Method.HL_ADAPTIVE) {
            double horizon = sp.rollingDays * 288;
            while (!buffer.isEmpty() && buffer.peekFirst()[0] < t - horizon) bufferCount -= buffer.pollFirst().length - 1;
            int c = flatten(buffer);
            if (c > 0) q = conformal(work, c, M == Method.HL_ADAPTIVE ? alphaT : sp.knob);
        }
    }

    /** Moves windows whose readings are complete at cycle `now` into the calibration buffer. */
    void releasePending(int now) {
        while (!pending.isEmpty() && pending.peekFirst()[0] <= now) {
            double[] e = pending.pollFirst();
            double[] b = new double[e.length - 2];
            b[0] = e[1];
            System.arraycopy(e, 3, b, 1, e.length - 3);
            buffer.add(b); bufferCount += b.length - 1;
        }
    }

    int flatten(ArrayDeque<double[]> buf) {
        int c = 0;
        if (work.length < bufferCount) work = new double[bufferCount + 1024];
        for (double[] b : buf) { System.arraycopy(b, 1, work, c, b.length - 1); c += b.length - 1; }
        return c;
    }

    /** Eq. (9) with delay d = K - 1: alpha_{t+1} = min(a_bar, alpha_t + eta (alpha - err_{t-d})), err := alpha before the test. */
    void adaptAlpha() {
        int d = K - 1, idx = errHist.size() - 1 - d;
        double e = idx >= 0 ? errHist.get(idx) : sp.knob;
        alphaT = Math.min(Math.min(0.5, sp.capMult * sp.knob), alphaT + sp.eta * (sp.knob - e));
    }

    /** Split-conformal quantile: the ceil((n+1)(1-a))-th smallest of a[0..c); +inf when the rank exceeds c. */
    static double conformal(double[] a, int c, double alpha) {
        if (alpha <= 0 || c == 0) return Double.POSITIVE_INFINITY;
        int r = (int) Math.ceil((c + 1) * (1 - alpha));
        if (r > c) return Double.POSITIVE_INFINITY;
        if (r < 1) return Double.NEGATIVE_INFINITY;
        return select(a, c, r - 1);
    }

    static double select(double[] a, int c, int k) {
        double[] x = Arrays.copyOf(a, c);
        int lo = 0, hi = c - 1;
        Random r = new Random(c * 31L + k);
        while (lo < hi) {
            double p = x[lo + r.nextInt(hi - lo + 1)];
            int i = lo, j = hi;
            while (i <= j) {
                while (x[i] < p) i++;
                while (x[j] > p) j--;
                if (i <= j) { double tmp = x[i]; x[i] = x[j]; x[j] = tmp; i++; j--; }
            }
            if (k <= j) hi = j; else if (k >= i) lo = i; else return x[k];
        }
        return x[k];
    }

    // ----------------------------------------------------------------------------------------- controller
    void initialPlacement() {
        int h = 0;
        for (int i = 0; i < n; i++) {
            while (alloc[h] + cores[i] > C + 1e-9 || ram[h] + mem[i] > ramCap + 1e-9) h++;
            at[i] = h; on[h].add(i); active[h] = true; alloc[h] += cores[i]; ram[h] += mem[i];
        }
    }

    /** One consolidation cycle at t. Returns the number of hosts switched on. */
    int decide() {
        loadVmQuantities();
        for (int h = 0; h < m; h++) recompute(h);
        boolean[] noDest = new boolean[m], noEvac = new boolean[m];
        int switched = overloadAndPlace(noDest, noEvac);
        underload(noDest, noEvac);
        for (int h = 0; h < m; h++) if (active[h] && on[h].size == 0) active[h] = false;
        return switched;
    }

    /** Steps 1-2: overload detection, VM selection and best-fit placement. Returns the number of hosts switched on. */
    int overloadAndPlace(boolean[] noDest, boolean[] noEvac) {
        IntList toPlace = new IntList();
        // 1. overload detection and VM selection (minimum migration time = smallest memory first)
        for (int h = 0; h < m; h++) {
            if (!active[h] || feasible(h, -1)) continue;
            noDest[h] = true; noEvac[h] = true;
            while (on[h].size > 0 && !feasible(h, -1)) {
                int best = -1;
                for (int a = 0; a < on[h].size; a++) { int i = on[h].a[a]; if (best < 0 || mem[i] < mem[best]) best = i; }
                remove(best, h); toPlace.add(best);
            }
        }
        // 2. placement of the released VMs (power-aware best-fit decreasing)
        int switched = 0;
        Integer[] ord = toPlace.boxed();
        Arrays.sort(ord, (a, b) -> Double.compare(size(b), size(a)));
        for (int i : ord) {
            int h = bestHost(i, noDest, -1);
            if (h < 0) { h = switchOn(); switched++; noEvac[h] = true; }
            add(i, h); noEvac[h] = true;
        }
        return switched;
    }

    /** Step 3: underload - try to empty active hosts in increasing order of load. */
    void underload(boolean[] noDest, boolean[] noEvac) {
        ArrayList<Integer> cand = new ArrayList<>();
        for (int h = 0; h < m; h++) if (active[h] && !noEvac[h] && on[h].size > 0) cand.add(h);
        cand.sort(Comparator.comparingDouble(this::loadEst));
        for (int src : cand) {
            if (!active[src] || noEvac[src]) continue;
            Integer[] vs = on[src].boxed();
            Arrays.sort(vs, (a, b) -> Double.compare(size(b), size(a)));
            int[] dest = new int[vs.length]; boolean ok = true; int k = 0;
            boolean[] ex = noDest.clone(); ex[src] = true;
            for (int h = 0; h < m; h++) if (!active[h]) ex[h] = true;      // do not wake idle hosts
            double before = HostPower.watts(loadEst(src) / C), after = 0;
            HashSet<Integer> touched = new HashSet<>();
            for (int i : vs) {
                int h = bestHost(i, ex, src);
                if (h < 0) { ok = false; break; }
                if (touched.add(h)) before += HostPower.watts(loadEst(h) / C);
                remove(i, src); add(i, h); dest[k++] = h;
            }
            if (ok) { for (int h : touched) after += HostPower.watts(loadEst(h) / C); ok = after < before - 1e-6; }
            if (!ok) {   // roll back: no feasible destination, or the move would not lower the forecast power
                for (int j = k - 1; j >= 0; j--) { int i = vs[j]; remove(i, dest[j]); add(i, src); }
                noEvac[src] = true;
                continue;
            }
            active[src] = false; noDest[src] = true;
            for (int j = 0; j < k; j++) noEvac[dest[j]] = true;
        }
    }

    int switchOn() {
        for (int h = 0; h < m; h++) if (!active[h] && on[h].size == 0) { active[h] = true; recompute(h); return h; }
        // pool exhausted: least-loaded active host (counted as a forced placement through its overload)
        int b = 0; for (int h = 1; h < m; h++) if (loadEst(h) < loadEst(b)) b = h;
        return b;
    }

    /** Active host with the smallest power increase that passes the feasibility test with VM i added. */
    int bestHost(int i, boolean[] excluded, int skip) {
        int best = -1; double bd = Double.MAX_VALUE;
        double si = load1(i);
        for (int h = 0; h < m; h++) {
            if (!active[h] || excluded[h] || h == skip) continue;
            if (!feasible(h, i)) continue;
            double l = loadEst(h);
            double d = HostPower.watts((l + si) / C) - HostPower.watts(l / C);
            if (d < bd) { bd = d; best = h; }
        }
        return best;
    }

    // ------------------------------------------------------------------------------ feasibility tests
    boolean feasible(int h, int i) {
        double ad = i >= 0 ? cores[i] : 0;
        if (ram[h] + (i >= 0 ? mem[i] : 0) > ramCap + 1e-9) return false;
        if (alloc[h] + ad <= cap + 1e-9) return true;                 // allocation fits: demand cannot exceed it (A2)
        double y = Yh[h] + (i >= 0 ? yh[i] : 0), v = V[h] + (i >= 0 ? sg[i] * sg[i] : 0);
        switch (M) {
            case HL_STATIC: case HL_ROLLING: case HL_ADAPTIVE: case HL_GROUPS_SUB: case HL_GROUPS_RAND:
                if (Double.isInfinite(q) && q > 0) return false;
                return y + q * Math.sqrt(v) <= cap + 1e-9;
            case VM_CONF: return U[h] + (i >= 0 ? uv[i] : 0) <= cap + 1e-9;
            case GAUSS: return y + z * Math.sqrt(v) / 1.2816 <= cap + 1e-9;
            case POINT: return y <= sp.knob * C + 1e-9;
            case GAMMA: return y + topGammaWith(h, i) <= cap + 1e-9;
            case THR: return last[h] + (i >= 0 ? lastv[i] : 0) <= sp.knob * C + 1e-9;
            case MAD: return !madOverloaded(h, i);
            case LR: return !lrOverloaded(h, i);
            case ORACLE: {
                for (int k = 0; k < K; k++) if (fut[h][k] + (i >= 0 ? D.demand(g[i], t + k) : 0) > cap + 1e-9) return false;
                return true;
            }
        }
        return false;
    }

    double[] uh = new double[H];
    double[] hostU(int h, int i) {
        for (int j = 0; j < H; j++) uh[j] = (hist[h][j] + (i >= 0 ? histOf(g[i], j) : 0)) / C;
        return uh;
    }
    /** Beloglazov-Buyya MAD detector: overloaded if the latest utilisation exceeds 1 - s * MAD of the last H readings. */
    boolean madOverloaded(int h, int i) {
        double[] u = hostU(h, i);
        double[] s = u.clone(); Arrays.sort(s);
        double med = (s[H / 2 - 1] + s[H / 2]) / 2;
        double[] dev = new double[H]; for (int j = 0; j < H; j++) dev[j] = Math.abs(u[j] - med);
        Arrays.sort(dev);
        double mad = (dev[H / 2 - 1] + dev[H / 2]) / 2;
        return u[H - 1] > 1 - sp.knob * mad;
    }
    /** Local regression detector: tricube-weighted linear fit of the last H readings; overloaded if s x forecast >= 1. */
    boolean lrOverloaded(int h, int i) {
        double[] u = hostU(h, i);
        double sw = 0, sx = 0, sy = 0, sxx = 0, sxy = 0;
        for (int j = 0; j < H; j++) {
            double w = TRICUBE[j];
            sw += w; sx += w * j; sy += w * u[j]; sxx += w * j * j; sxy += w * j * u[j];
        }
        double den = sw * sxx - sx * sx;
        double b = den > 0 ? (sw * sxy - sx * sy) / den : 0, a = (sy - b * sx) / sw;
        double pred = a + b * H;
        return sp.knob * pred >= 1.0;
    }
    static final double[] TRICUBE = new double[H];
    static { for (int j = 0; j < H; j++) { double d = (double) (H - 1 - j) / H; TRICUBE[j] = Math.pow(1 - d * d * d, 3); } }
    double histOf(int v, int j) { int s = t - H + j; return D.demand(v, Math.max(0, s)); }

    /** Sum of the Gamma largest deviations (sigma) among the host's VMs, with VM i added if i >= 0. */
    double topGammaWith(int h, int i) {
        if (gammaK <= 0) return 0;
        if (i < 0) return topSum[h];
        double d = sg[i];
        if (topCnt[h] < gammaK) return topSum[h] + d;
        double min = topG[h][topCnt[h] - 1];
        return d > min ? topSum[h] - min + d : topSum[h];
    }

    // ------------------------------------------------------------------------------- host bookkeeping
    void loadVmQuantities() {
        for (int i = 0; i < n; i++) {
            int v = g[i];
            yh[i] = D.yhat(v, t); sg[i] = D.sigma(v, t);
            uv[i] = yh[i] + qVm * sg[i];
            lastv[i] = D.demand(v, Math.max(0, t - 1));
        }
    }
    /** Sort key of released VMs: the quantity the method's rule is about (forecast peak, or latest reading). */
    double size(int i) { return reactive() ? lastv[i] : yh[i]; }
    /** Power is estimated from the latest readings for every method; the overload rule uses the method's own quantity. */
    double load1(int i) { return lastv[i]; }
    double loadEst(int h) { return last[h]; }
    boolean reactive() { return M == Method.THR || M == Method.MAD || M == Method.LR; }

    void recompute(int h) {
        Yh[h] = 0; V[h] = 0; U[h] = 0; last[h] = 0; ram[h] = 0; alloc[h] = 0;
        Arrays.fill(hist[h], 0); Arrays.fill(fut[h], 0); topCnt[h] = 0; topSum[h] = 0;
        IntList L = on[h];
        for (int a = 0; a < L.size; a++) addAgg(L.a[a], h);
    }
    void add(int i, int h) { at[i] = h; on[h].add(i); active[h] = true; addAgg(i, h); }
    void remove(int i, int h) {
        on[h].removeValue(i);
        Yh[h] -= yh[i]; V[h] -= sg[i] * sg[i]; U[h] -= uv[i]; last[h] -= lastv[i]; ram[h] -= mem[i]; alloc[h] -= cores[i];
        if (M == Method.MAD || M == Method.LR) for (int j = 0; j < H; j++) hist[h][j] -= histOf(g[i], j);
        if (M == Method.ORACLE) for (int k = 0; k < K; k++) fut[h][k] -= D.demand(g[i], t + k);
        if (M == Method.GAMMA) { topCnt[h] = 0; topSum[h] = 0; IntList L = on[h]; for (int a = 0; a < L.size; a++) insertTop(h, sg[L.a[a]]); }
        if (V[h] < 0) V[h] = 0;
    }
    void addAgg(int i, int h) {
        Yh[h] += yh[i]; V[h] += sg[i] * sg[i]; U[h] += uv[i]; last[h] += lastv[i]; ram[h] += mem[i]; alloc[h] += cores[i];
        if (M == Method.MAD || M == Method.LR) for (int j = 0; j < H; j++) hist[h][j] += histOf(g[i], j);
        if (M == Method.ORACLE) for (int k = 0; k < K; k++) fut[h][k] += D.demand(g[i], t + k);
        if (M == Method.GAMMA) insertTop(h, sg[i]);
    }
    void insertTop(int h, double d) {
        if (gammaK <= 0) return;
        double[] a = topG[h]; int c = topCnt[h];
        if (c == gammaK) { if (d <= a[c - 1]) return; topSum[h] -= a[c - 1]; c--; }
        int p = c; while (p > 0 && a[p - 1] < d) { a[p] = a[p - 1]; p--; }
        a[p] = d; topCnt[h] = c + 1; topSum[h] += d;
    }

    // ---------------------------------------------------------------------------------------- utilities
    static long mix(long z) {
        z += 0x9E3779B97F4A7C15L;
        z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
        z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
        return z ^ (z >>> 31);
    }

    /** Inverse standard normal CDF (Acklam's rational approximation, relative error below 1.2e-9). */
    static double invNorm(double p) {
        if (p <= 0 || p >= 1) return p >= 1 ? Double.POSITIVE_INFINITY : Double.NEGATIVE_INFINITY;
        double[] a = {-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00};
        double[] b = {-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01};
        double[] c = {-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00};
        double[] d = {7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00};
        double pl = 0.02425, q, r;
        if (p < pl) { q = Math.sqrt(-2 * Math.log(p)); return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
        if (p > 1 - pl) { q = Math.sqrt(-2 * Math.log(1 - p)); return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
        q = p - 0.5; r = q * q;
        return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
    }

    /** Minimal growable int list. */
    static final class IntList {
        int[] a = new int[8]; int size;
        void add(int x) { if (size == a.length) a = Arrays.copyOf(a, size * 2); a[size++] = x; }
        void removeValue(int x) { for (int k = 0; k < size; k++) if (a[k] == x) { a[k] = a[--size]; return; } }
        Integer[] boxed() { Integer[] b = new Integer[size]; for (int k = 0; k < size; k++) b[k] = a[k]; return b; }
    }
}
