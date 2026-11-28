"""Build clean Zenodo-ready CSVs from the raw HEATWISE OCP Excel/CSV files."""
import re, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")

SRC = "/tmp/claude-0/-home-claude/e7fdefe3-52c5-5530-a14c-554c006c4591/scratchpad/z/Data (CSV)/"
OUT = "/home/claude/zenodo_package/"
DICT = []  # (file, column, description, unit, confidence)


def to_num(v):
    """Parse '2,10 Pa', '200 mPa', '25 °C', '37 W' -> float in base unit (mPa->Pa)."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    m = re.match(r"\s*(-?\d+(?:[.,]\d+)?)\s*([A-Za-z°]*)", str(v))
    if not m:
        return np.nan
    x = float(m.group(1).replace(",", "."))
    return x / 1000 if m.group(2) == "mPa" else x


def rename_map(cols, kind):
    """Return {old: (new, description, unit, confidence)}."""
    m = {}
    for c in cols:
        s = str(c)
        r = None
        if s == "Time":
            r = ("time_local", "Timestamp, 5-minute resolution (time zone not stated in source files)", "ISO 8601", "high")
        elif s == "Total power (energy meter)":
            r = ("total_server_power_W", "Total electrical power of the 9 servers, energy meter", "W", "high")
        elif s == "Total power (CPUs)":
            r = ("total_cpu_power_W", "Sum of CPU power draw over all 18 CPUs (as reported by the servers)", "W", "high")
        elif (mm := re.fullmatch(r"Srv (\d) CPU (\d)", s)):
            r = (f"cpu_power_W__srv{mm[1]}_cpu{mm[2]}", f"Power draw of CPU {mm[2]} in server {mm[1]}", "W", "high")
        elif (mm := re.fullmatch(r"srv(\d)", s)) and kind != "throttle":
            r = (f"cpu_utilisation_pct__srv{mm[1]}", f"CPU utilisation of server {mm[1]} (stress-ng load; can exceed 100 in source)", "%", "medium")
        elif s == "Average utilisation (%)":
            r = ("cpu_utilisation_pct__mean", "Mean utilisation over servers (see note on missing server 1 in hybrid file)", "%", "medium")
        elif s == "Temp before fan":
            r = ("tunnel_temp_before_fan_C", "Wind-tunnel air temperature before the fan (WT3-SA4 side)", "degC", "medium")
        elif s == "Temp after cooler (controlled)":
            r = ("tunnel_temp_after_cooler_C", "Wind-tunnel air temperature after the liquid-to-air cooler (controlled)", "degC", "medium")
        elif s == "Temp before servers":
            r = ("server_inlet_air_temp_tunnel_C", "Air temperature before the servers, wind-tunnel sensor", "degC", "high")
        elif s == "Temp setpoint":
            r = ("inlet_temp_setpoint_C", "Server inlet air temperature setpoint (Table 2)", "degC", "high")
        elif s == "Temperature after servers":
            r = ("onewire_temp_after_servers__mean", "Mean of 1-wire probes behind the servers (hot aisle)", "degC", "medium")
        elif re.fullmatch(r"[1-8]", s):
            r = (f"onewire_temp_after_servers__probe{s}", f"1-wire probe {s} behind the servers (probe-to-server mapping not documented)", "degC", "medium")
        elif s == "Average CPU temperatures" or s == "Average CPU temp":
            r = ("cpu_temp_C__mean", "Mean CPU temperature over 18 CPUs (IPMI)", "degC", "high")
        elif (mm := re.fullmatch(r"srv(\d)cpu(\d)", s)):
            r = (f"cpu_temp_C__srv{mm[1]}_cpu{mm[2]}", f"CPU {mm[2]} temperature, server {mm[1]} (IPMI, +/-0.5 degC)", "degC", "high")
        elif s == "Average inlet temperatures":
            r = ("server_inlet_temp_C__mean", "Mean inlet temperature as reported by the servers", "degC", "high")
        elif (mm := re.fullmatch(r"(\d)_inlet", s)):
            r = (f"server_inlet_temp_C__srv{mm[1]}", f"Inlet temperature reported by server {mm[1]} (integer resolution)", "degC", "high")
        elif s == "Average outlet temperatures":
            r = ("server_outlet_temp_C__mean", "Mean outlet temperature as reported by the servers", "degC", "high")
        elif (mm := re.fullmatch(r"(\d)_outlet", s)):
            r = (f"server_outlet_temp_C__srv{mm[1]}", f"Outlet temperature reported by server {mm[1]} (integer resolution)", "degC", "high")
        elif s == "Average memory temperatures":
            r = ("dimm_temp_C__mean", "Mean over all DIMM sensors", "degC", "high")
        elif (mm := re.fullmatch(r"(\d)dimm([12])(\.1)?", s)):
            k = (int(mm[2]) - 1) * 2 + (2 if mm[3] else 1)
            r = (f"dimm_temp_C__srv{mm[1]}_sensor{k}", f"DIMM temperature sensor {k} (of 4) in server {mm[1]}; sensor-to-slot mapping per source column dimm{mm[2]}{mm[3] or ''}", "degC", "medium")
        elif s == "Average board temperatures":
            r = ("pch_temp_C__mean", "Mean platform controller hub (PCH) temperature", "degC", "high")
        elif (mm := re.fullmatch(r"(\d)pch", s)):
            r = (f"pch_temp_C__srv{mm[1]}", f"PCH temperature, server {mm[1]}", "degC", "high")
        elif s == "Average fan speeds":
            r = ("server_fan_speed_rpm__mean", "Mean server fan speed (fans fixed at lowest setting)", "rpm", "high")
        elif (mm := re.fullmatch(r"(\d)fan([12])", s)):
            r = (f"server_fan_speed_rpm__srv{mm[1]}_fan{mm[2]}", f"Fan {mm[2]} speed, server {mm[1]}", "rpm", "high")
        elif s == "WT3_SA3":
            r = ("tunnel_diff_pressure_WT3_SA3_Pa", "Differential pressure across the server section (the 'DP setpoint' of Table 2)", "Pa", "high")
        elif s == "WT3_SA7":
            r = ("tunnel_pressure_WT3_SA7_Pa", "Wind-tunnel pressure sensor SA7 (role to be confirmed by authors)", "Pa", "low")
        elif s == "WT3_SA8":
            r = ("tunnel_pressure_WT3_SA8_Pa", "Wind-tunnel pressure sensor SA8 (role to be confirmed by authors)", "Pa", "low")
        elif s == "Airflow [m3/h]":
            r = ("tunnel_airflow_m3_h", "Airflow measured by the venturi meter (WT3-SA2)", "m3/h", "high")
        elif s == "Relative humidity in windtunnel":
            r = ("tunnel_relative_humidity_fraction", "Relative humidity in the tunnel (stored as fraction 0-1)", "fraction", "medium")
        elif s == "Fan setpoint (%)":
            r = ("tunnel_fan_setpoint_fraction", "Wind-tunnel fan control signal (stored as fraction 0-1)", "fraction", "low")
        elif s == "Fan Power (W)":
            r = ("tunnel_fan_power_raw", "Wind-tunnel fan power; values 0.1-0.9 suggest kW or normalised, unit NOT verified (paper quotes ~40 W)", "unverified", "low")
        elif s == "Cooling power":
            r = ("hru_water_side_cooling_power_W", "Heat transferred to the facility water loop by the HRU (hybrid only)", "W", "medium")
        elif s == "Vapor Temperature":
            r = ("hru_vapor_temp_C", "Refrigerant vapor temperature after the cold plates (setpoint 45 degC)", "degC", "high")
        elif s == "Vapor Pressure":
            r = ("hru_vapor_pressure_mbar", "Refrigerant vapor pressure", "mbar", "high")
        elif s == "Refrigerant Temperature":
            r = ("hru_refrigerant_temp_C", "Subcooled liquid refrigerant temperature before the cold plates", "degC", "high")
        elif s == "Refrigerant Pressure":
            r = ("hru_refrigerant_pressure_bar", "Liquid refrigerant pressure", "bar", "high")
        elif s == "T_cold_HRUread":
            r = ("hru_T_cold_read_C", "HRU-reported cold-side water temperature (exact meaning to be confirmed)", "degC", "low")
        elif s == "Water Loop Flow":
            r = ("facility_water_flow_m3_h", "Facility water loop flow", "m3/h", "medium")
        elif s == "Bypass valve":
            r = ("dry_cooler_bypass_valve_pct", "Bypass valve position (meaning to be confirmed)", "%", "low")
        elif s == "T_water_hot":
            r = ("facility_water_T_hot_C", "Facility water temperature leaving the HRU (before dry cooler)", "degC", "medium")
        elif s == "T_water_cold_integrated":
            r = ("facility_water_T_cold_integrated_C", "Facility water return temperature, integrated/filtered value (to be confirmed)", "degC", "low")
        elif s == "T_water_cold":
            r = ("facility_water_T_cold_C", "Facility water temperature after the dry cooler", "degC", "medium")
        elif s == "HRU_inlet_pressure":
            r = ("hru_water_inlet_pressure_bar", "HRU water-side inlet pressure", "bar", "medium")
        elif s == "HRU_outlet_pressure":
            r = ("hru_water_outlet_pressure_bar", "HRU water-side outlet pressure", "bar", "medium")
        elif s == "T_fan_inlet":
            r = ("dry_cooler_air_inlet_temp_C", "Dry-cooler air inlet temperature (to be confirmed)", "degC", "low")
        elif s == "T_fan_outlet":
            r = ("dry_cooler_air_outlet_temp_C", "Dry-cooler air outlet temperature (to be confirmed)", "degC", "low")
        elif s == "DT":
            r = ("calc_deltaT_servers_K", "Derived: 'Temperature after servers' minus 'Temp before servers'", "K", "high")
        elif s.startswith("m˙"):
            r = ("calc_mdot_cp_W_per_K", "Derived: air mass flow x specific heat (W/K), used for air-side heat", "W/K", "medium")
        elif s == "Power (W)":
            r = ("calc_air_heat_server_side_W", "Derived: heat added to airflow, server side = DT x mdot*cp", "W", "high")
        elif s == "Temp before fan.1":
            r = ("calc_temp_before_fan_C", "Duplicate of tunnel_temp_before_fan_C used in the cooling-side calculation", "degC", "high")
        elif s == "Temp after cooler (controlled).1":
            r = ("calc_temp_after_cooler_C", "Duplicate of tunnel_temp_after_cooler_C used in the cooling-side calculation", "degC", "high")
        elif s == "Power (W).1":
            r = ("calc_air_heat_cooling_side_W", "Derived: heat removed from airflow, cooling side = (T before fan - T after cooler) x mdot*cp", "W", "high")
        elif s == "Difference":
            r = ("calc_air_heat_difference_W", "Derived: server-side minus cooling-side air heat", "W", "high")
        elif s == "Average CPU frequency":
            r = ("cpu_freq_Hz__mean", "Mean CPU core frequency over all CPUs", "Hz", "high")
        elif (mm := re.fullmatch(r"(\d)cpu([12])(\.\d)?", s)):
            stat = {None: "mean", ".1": "max", ".2": "min"}[mm[3]]
            r = (f"cpu_freq_Hz__srv{mm[1]}_cpu{mm[2]}_{stat}", f"{stat} core frequency of CPU {mm[2]} in server {mm[1]} (mean/max/min assignment INFERRED from magnitudes; to be confirmed)", "Hz", "medium")
        elif (mm := re.fullmatch(r"srv(\d)_cpu_(\d)_core(\d+)", s)):
            r = (f"core_freq_Hz__srv{mm[1]}_cpu{mm[2]}_core{mm[3]}", f"Frequency of core {mm[3]} of CPU index {mm[2]} (as named in source) in server {mm[1]}", "Hz", "medium")
        elif s == "Average utilisation":
            r = ("cpu_utilisation_pct__mean", "Mean utilisation over servers", "%", "medium")
        elif kind == "throttle" and (mm := re.fullmatch(r"srv(\d)", s)):
            r = (f"cpu_utilisation_pct__srv{mm[1]}", f"CPU utilisation of server {mm[1]}", "%", "medium")
        if r:
            m[c] = r
    return m


def natural_cols(cols):
    def key(n):
        return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", n)]
    return sorted(cols, key=key)


def clean(df, kind, fname):
    df = df.loc[:, [c for c in df.columns if not str(c).startswith("Unnamed")]].copy()
    mp = rename_map(df.columns, kind)
    dropped = [c for c in df.columns if c not in mp]
    df = df[[c for c in df.columns if c in mp]]
    df.columns = [mp[c][0] for c in df.columns]
    for c in df.columns:
        if c == "time_local":
            df[c] = pd.to_datetime(df[c]).dt.strftime("%Y-%m-%d %H:%M:%S")
        else:
            df[c] = df[c].map(to_num)
    empty = [c for c in df.columns if df[c].isna().all()]
    df = df.drop(columns=empty)
    for old, (new, d, u, conf) in mp.items():
        if new in df.columns:
            DICT.append((fname, new, d, u, conf, str(old)))
    return df, dropped, empty


def add_cases(df, case_ids):
    """Assign Table-2 case ids from stable (setpoint, DP) segments of >=20 samples."""
    sp = df["inlet_temp_setpoint_C"].round()
    dp = df["tunnel_diff_pressure_WT3_SA3_Pa"].round()
    seg = ((sp != sp.shift()) | (dp != dp.shift())).cumsum()
    sizes = seg.map(seg.value_counts())
    main = [s for s in seg[sizes >= 20].unique()]
    assert len(main) == len(case_ids), (len(main), case_ids)
    lab = pd.Series(np.nan, index=df.index, dtype="float")
    for s, cid in zip(main, case_ids):
        idx = df.index[seg == s]
        lab.loc[idx.min():idx.max()] = cid   # also covers short wobbles inside a case
    df.insert(1, "case_id", lab.astype("Int64"))
    return df


# ---------------- AIR ----------------
air_raw = pd.read_excel(SRC + "OCP_Air_processed.xlsx")
air, dr_a, em_a = clean(air_raw, "air", "ocp_air_cooling_5min.csv")
air = add_cases(air, [1, 2, 3, 4, 5])
air.to_csv(OUT + "data/ocp_air_cooling_5min.csv", index=False)

# ---------------- HYBRID ----------------
hy_raw = pd.read_excel(SRC + "OCP_hybrid_data_processing.xlsx")
hy, dr_h, em_h = clean(hy_raw, "hybrid", "ocp_hybrid_cooling_5min.csv")
hy = add_cases(hy, [6, 7, 8])
hy.to_csv(OUT + "data/ocp_hybrid_cooling_5min.csv", index=False)

# ------------- THROTTLING (use CSV: it also holds 'Average utilisation') -------------
th_raw = pd.read_csv(SRC + "Thermal throttling HEATWISE.csv", sep=";", encoding="utf-8-sig",
                     decimal=",", low_memory=False)
th, dr_t, em_t = clean(th_raw, "throttle", "ocp_hybrid_cpu_core_frequency_5min.csv")
th.insert(1, "case_id", hy["case_id"].values if len(hy) == len(th) and
          (hy["time_local"].values == th["time_local"].values).all() else pd.NA)
th.to_csv(OUT + "data/ocp_hybrid_cpu_core_frequency_5min.csv", index=False)

pd.DataFrame(DICT, columns=["file", "column", "description", "unit", "confidence", "source_column_name"]) \
  .drop_duplicates(["file", "column"]).to_csv(OUT + "DATA_DICTIONARY.csv", index=False)

print("air", air.shape, "dropped-unmapped", dr_a[:5], len(dr_a), "empty", em_a)
print("hyb", hy.shape, "dropped-unmapped", dr_h[:5], len(dr_h), "empty", em_h)
print("thr", th.shape, "dropped-unmapped", dr_t[:5], len(dr_t), "empty", em_t)
print(air.case_id.value_counts(dropna=False).sort_index().to_dict())
print(hy.case_id.value_counts(dropna=False).sort_index().to_dict())
