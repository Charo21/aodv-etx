import pandas as pd
import matplotlib.pyplot as plt

# === Step 1: Read data from file ===
df = pd.read_csv(
    '/Users/charo/Documents/School/On_campus/EE 597 Wireless Networks/final_lab/PyWiSim/examples/aodv_mobility_evaluation.log',
    sep=r"\s+"
)

# df = pd.read_csv("aodv_evaluation.log", sep=r"\s+", header=None)
# df.columns = ["node", "seed", "AODV", "ETX"]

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

# Extract node values
nodes = aodv_mean.index.tolist()

# === Step 3: Plot ===
plt.figure(figsize=(6,4))

# IEEE-style colors
color_aodv = "#0072BD"   # blue
color_etx  = "#D95319"   # orange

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
# Labels
plt.xlabel("Number of Nodes", fontsize=12)
plt.ylabel("Packet Delivery Ratio (%)", fontsize=12)

# Y range (0-100 since you use %)
plt.ylim(0, 100)

# Clean grid (IEEE style: light, not dominant)
plt.grid(True, linestyle='--', linewidth=0.5, alpha=0.6)

# Legend
plt.legend(frameon=True, fontsize=11)

# Remove top/right borders (cleaner look)
ax = plt.gca()
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

plt.tight_layout()

plt.savefig(
    "/Users/charo/Documents/School/On_campus/EE 597 Wireless Networks/final_lab/final/media/aodv_mob_eva.png",
    dpi=300
)

# plt.show()