import pandas as pd, glob, sys
# reads either one folder per batch of fleets (<dir>/*/cloudsim_replay.csv) or merged files (<dir>/cloudsim_replay*.csv)
files = sorted(set(glob.glob(sys.argv[1] + "/*/cloudsim_replay.csv") + glob.glob(sys.argv[1] + "/cloudsim_replay*.csv")))
d = pd.concat([pd.read_csv(f) for f in files]).drop_duplicates()
d = d.drop_duplicates(["run_id", "source"])
p = d.pivot_table(index=["method", "seed"], columns="source", values=["energy_kwh", "active_hosts_mean", "slatah", "migrations", "failed_migrations"])
p = p.dropna()
p.columns=["_".join(c) if c[1] else c[0] for c in p.columns]
p["de"] = 100 * (p["energy_kwh_cloudsim"] / p["energy_kwh_engine"] - 1)
p["dh"] = p["active_hosts_mean_cloudsim"] - p["active_hosts_mean_engine"]
p["dm"] = 100 * (p["migrations_cloudsim"] / p["migrations_engine"] - 1)
print("runs", len(p), "fleets", p.index.get_level_values(1).nunique())
g = p.groupby(level=0)
out = pd.DataFrame({"runs": g.size(), "de_mean": g["de"].mean(), "de_min": g["de"].min(), "de_max": g["de"].max(),
                    "dh_maxabs": g["dh"].apply(lambda x: x.abs().max()), "dm_mean": g["dm"].mean(),
                    "slatah_sim": g["slatah_engine"].mean() * 100, "slatah_cs": g["slatah_cloudsim"].mean() * 100,
                    "E_sim": g["energy_kwh_engine"].mean(), "E_cs": g["energy_kwh_cloudsim"].mean(),
                    "failed": g["failed_migrations_cloudsim"].sum()})
print(out.round(3).to_string())
print("overall de mean %.3f min %.3f max %.3f" % (p.de.mean(), p.de.min(), p.de.max()))
# ranking agreement per fleet
agree = 0
for s, q in p.groupby(level=1):
    a = q["energy_kwh_engine"].droplevel(1).sort_values().index.tolist()
    b = q["energy_kwh_cloudsim"].droplevel(1).sort_values().index.tolist()
    agree += a == b
print("fleets with identical energy ranking of methods:", agree)
if len(sys.argv) > 2:
    import json
    J = {"runs": int(len(p)), "fleets": int(p.index.get_level_values(1).nunique()), "de_mean": float(p.de.mean()),
         "de_min": float(p.de.min()), "de_max": float(p.de.max()), "rank_agree": int(agree),
         "methods": {m: {k: float(out.loc[m, k]) for k in ["de_mean", "de_min", "de_max", "slatah_sim", "slatah_cs", "E_sim", "E_cs"]} for m in out.index}}
    json.dump(J, open(sys.argv[2], "w"), indent=1)
