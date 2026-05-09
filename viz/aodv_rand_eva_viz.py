import pandas as pd
import matplotlib.pyplot as plt

# === Step 1: Read data from file ===
df = pd.read_csv(
    '/Users/charo/Documents/School/On_campus/EE 597 Wireless Networks/final_lab/PyWiSim/examples/aodv_random_evaluation.log',
    sep=r"\s+"
)

# Ensure correct data types
df["node"] = df["node"].astype(int)

# Sort data by node number
df = df.sort_values("node")

# === Step 2: Group by node and compute statistics ===
grouped = df.groupby("node")

aodv_mean = grouped["AODV"].mean()
aodv_std  = grouped["AODV"].std()

etx_mean = grouped["ETX"].mean()
etx_std  = grouped["ETX"].std()

# === Convert to percentage ===
aodv_mean *= 100
aodv_std  *= 100
etx_mean  *= 100
etx_std   *= 100

nodes = aodv_mean.index.tolist()

# === Step 3: Plot ===
plt.figure(figsize=(6,4))

# IEEE-style colors (same as previous figure)
color_aodv = "#0072BD"
color_etx  = "#D95319"

plt.errorbar(
    nodes,
    aodv_mean,
    yerr=aodv_std,
    marker='o',
    markersize=7,
    linewidth=2,
    capsize=5,
    elinewidth=1.5,
    color=color_aodv,
    markerfacecolor='white',
    label='AODV'
)

plt.errorbar(
    nodes,
    etx_mean,
    yerr=etx_std,
    marker='s',
    markersize=7,
    linewidth=2,
    capsize=5,
    elinewidth=1.5,
    color=color_etx,
    markerfacecolor='white',
    label='AODV-ETX'
)

# === Step 4: Customize ===
plt.xlabel("Number of Nodes", fontsize=12)
plt.ylabel("Packet Delivery Ratio (%)", fontsize=12)
plt.ylim(0, 100)

# Light grid (IEEE style)
plt.grid(True, linestyle='--', linewidth=0.5, alpha=0.6)

# Legend
plt.legend(frameon=True, fontsize=11)

# Remove top/right borders
ax = plt.gca()
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

plt.tight_layout()

# Save figure
plt.savefig(
    "/Users/charo/Documents/School/On_campus/EE 597 Wireless Networks/final_lab/final/media/aodv_rand_eva.png",
    dpi=300
)